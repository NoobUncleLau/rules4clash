"""Check public templates only. python scripts/check_rules.py [--cache DIR]"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import ipaddress
import json
import re
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
COUNTS = json.loads((ROOT / 'scripts/baseline.json').read_text(encoding='utf8'))
TESTS = {
    'Gemini': 'gemini.google.com accounts.google.com oauth2.googleapis.com antigravity.google cloudcode-pa.googleapis.com play.google.com youtube.com i.ytimg.com rr1.googlevideo.com youtubei.googleapis.com',
    'OpenAI': 'chatgpt.com api.openai.com auth.openai.com cdn.oaistatic.com',
    'Claude': 'claude.ai api.anthropic.com claude.com claudeusercontent.com',
    '其他 AI': 'copilot.microsoft.com api.githubcopilot.com copilot-proxy.githubusercontent.com grok.x.com grok.com perplexity.ai cursor.com midjourney.com',
    'Steam': 'steamcommunity.com store.steampowered.com cdn.steamusercontent.com',
    'SteamCN': 'steamchina.com',
    '国内游戏下载': 'assets1.xboxlive.cn st.dl.eccdnx.com alibaba.cdn.steampipe.steamcontent.com dl.steam.clngaa.com epicgames-download1-1251447533.file.myqcloud.com',
    '国外游戏下载': 'cache1-tyo1.steamcontent.com assets1.xboxlive.com download.epicgames.com',
    'Xbox': 'xbox.com login.xboxlive.com gamepass.com forza.net minecraft.net',
    '游戏平台': 'store.epicgames.com galaxy-promos.gog.com',
    'Sony': 'playstation.com', 'Nintendo': 'nintendo.com',
    '微软服务': 'login.live.com bing.com cn.bing.com',
    '微软云盘': 'onedrive.live.com foo.sharepoint.com',
    '苹果服务': 'tv.apple.com apple.com',
    'GitHub': 'github.com registry-1.docker.io ghcr.io registry.npmjs.org pypi.org brew.sh',
    '国外媒体': 'netflix.com disneyplus.com spotify.com primevideo.com tiktok.com bbc.com reuters.com',
    '国外社交': 't.me telegram.org x.com reddit.com discord.com line.me whatsapp.com instagram.com',
    '直连': 'nas.lan example.ts.net quickconnect.to tracker.opentrackr.org officecdn.microsoft.com windowsupdate.microsoft.com download.visualstudio.microsoft.com swcdn.apple.com apple.com.cn icloud.com.cn npmmirror.com deepseek.com qwen.ai kimi.ai qq.com',
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def key(url):
    return url.split('/')[-1].replace('%40', '@').removesuffix('.yaml') + ('-ip' if '/geoip/' in url else '')


def fetch(url, cache):
    name = key(url)
    need(url.startswith(('https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/',
                         'https://raw.githubusercontent.com/217heidai/adblockfilters/dist/')), url)
    if cache:
        data = (cache / name).read_bytes()
    else:
        for attempt in range(4):
            try:
                with urllib.request.urlopen(url, timeout=30) as res:
                    data = res.read(32_000_000)
                break
            except OSError:
                if attempt == 3:
                    raise
                time.sleep(2 ** attempt)
    lines = data.decode('utf-8-sig').splitlines()
    if name.endswith('.conf'):
        values = [s for s in lines if s.lower().startswith('host-suffix,') and s.lower().endswith(',reject')]
    else:
        need(lines[0].strip() == 'payload:', name + ' format changed')
        values = [s.strip()[2:].strip("'\"").lower() for s in lines if s.strip().startswith('- ')]
    need(len(values) >= max(1, COUNTS[name] * 0.75), f'{name} count dropped to {len(values)}')
    if name.endswith('-ip'):
        for net in values:
            ipaddress.ip_network(net)
    print(name, len(values))
    return values


def parse(text):
    groups, rules = {}, []
    for line in text.splitlines():
        if line.startswith('custom_proxy_group='):
            g, kind, *args = line.split('=', 1)[1].split(chr(96))
            need(g not in groups, g + ' duplicate')
            if kind in ('fallback', 'url-test'):
                need(args[-1].split(',')[0] == '300', g)
                args = args[:-2]
            groups[g] = args
        elif line.startswith('ruleset='):
            rules.append(line[8:].split(',', 1))
    need(rules[-2:] == [['🎯 直连', '[]GEOIP,CN'], ['🐟 漏网之鱼', '[]FINAL']], 'invalid tail')
    need(sum(v == '[]FINAL' for _, v in rules) == 1, 'early FINAL')
    seen = {}

    def visit(g, stack):
        if g.upper() in ('DIRECT', 'REJECT'):
            return {g.upper()}
        need(g in groups and g not in stack, 'missing or circular: ' + g)
        if g in seen:
            return seen[g]
        targets = set()
        for a in groups[g]:
            if a.startswith('[]'):
                targets.update(visit(a[2:], stack + [g]))
            else:
                re.compile(a)
                targets.add('node')
        need(targets, g + ' empty')
        if 'node' in targets and any(not v.startswith('[]') for v in groups[g]):
            need(groups[g][-1].upper() == '[]REJECT', g + ' missing guard')
        seen[g] = targets
        return targets

    for g in groups:
        visit(g, [])
    for g in ('💬 Gemini', '💬 OpenAI', '💬 Claude', '🤖 其他 AI', '韩国自动', '韩国稳定', '🎮 Steam'):
        need('DIRECT' not in seen[g], g + ' can go direct')
    for g, _ in rules:
        need(g in groups, g)
    for g in ('🛡️ AI 稳定','🛡️ Google 优选','♻️ 四区优选','🌐 全球自动','韩国稳定'):
        patterns = [re.compile(p) for p in groups[g] if not p.startswith('[]')]
        def accepts(s):
            return any(p.search(s) for p in patterns)
        need(not any(accepts(s) for s in ('懒人 01','过期 US','回国 日本','游戏专线 香港','直连')), g)
        need(accepts('港美 01') == (g == '🛡️ Google 优选'), g)
        need(accepts('美国 01 | 2x') == (g not in ('♻️ 四区优选','韩国稳定')), g)
    return rules


def check(rules, data):
    exact, suffix, active, expected = {}, {}, set(), set()

    def lookup(d):
        a = d.split('.')
        return min([exact.get(d, (10**9, 'unmatched'))] +
                   [suffix['.'.join(a[i:])] for i in range(len(a)) if '.'.join(a[i:]) in suffix])[1]

    for i, (g, spec) in enumerate(rules):
        if spec.startswith('[]DOMAIN'):
            k, d = spec[2:].split(',')
            domains = [('+.' if k == 'DOMAIN-SUFFIX' else '') + d]
        elif spec.startswith('clash-domain:'):
            domains = data[spec.split(':', 1)[1].split(',')[0]]
        else:
            continue
        expected.add(g)
        for entry in domains:
            d = entry.removeprefix('+.')
            broad = entry.startswith('+.')
            if g not in active and lookup('test.' + d if broad else d) == 'unmatched':
                active.add(g)
            (suffix if broad else exact).setdefault(d, (i, g))
    need(active == expected, f'fully shadowed groups: {expected-active}')
    errors = []
    for label, tests in TESTS.items():
        for d in tests.split():
            if not lookup(d).endswith(' ' + label):
                errors.append(f'{d}: {lookup(d)} expected {label}')
    need(not errors, '\n'.join(errors))
    print('PASS', sum(len(ds.split()) for ds in TESTS.values()), 'domain tests,', len(active), 'active domain groups')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--cache', type=Path, help='offline fixtures directory')
    cache = p.parse_args().cache
    a, b = [parse((ROOT / f'rules4{t}.ini').read_text(encoding='utf8')) for t in ('clash', 'quanx')]
    need(a == [row for row in b if row[0] != '🛡️ AdBlock'] and len(b) == len(a) + 1, 'platform divergence')
    urls = sorted({s.split(':', 1)[1].split(',')[0] for _, s in b if not s.startswith('[]')})
    need({key(u) for u in urls} == set(COUNTS), 'source list changed')
    with ThreadPoolExecutor(6) as ex:
        data = dict(zip(urls, ex.map(lambda u: fetch(u, cache), urls)))
    check(a, data)
    check(b, data)


if __name__ == '__main__':
    main()
