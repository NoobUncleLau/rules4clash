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
LIST_PREFIX = 'https://raw.githubusercontent.com/NoobUncleLau/rules4clash/main/lists/'
IP_LIST_MAP = {
    'private-ip.list': 'private-ip',
    'telegram-ip.list': 'telegram-ip',
}
MCX_BASE = 'https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/'
ADBLOCK_URL = 'https://raw.githubusercontent.com/217heidai/adblockfilters/dist/adblockqxlite.conf'

TESTS = {
    'Gemini': 'gemini.google.com accounts.google.com oauth2.googleapis.com antigravity.google cloudcode-pa.googleapis.com play.google.com youtube.com i.ytimg.com rr1.googlevideo.com youtubei.googleapis.com',
    'OpenAI': 'chatgpt.com api.openai.com auth.openai.com cdn.oaistatic.com',
    'Claude': 'claude.ai api.anthropic.com claude.com claudeusercontent.com',
    '其他 AI': 'copilot.microsoft.com api.githubcopilot.com copilot-proxy.githubusercontent.com grok.x.com grok.com perplexity.ai cursor.com midjourney.com together.ai fireworks.ai replicate.com',
    'Steam': 'steamcommunity.com store.steampowered.com cdn.steamusercontent.com',
    'SteamCN': 'steamchina.com',
    '国内游戏下载': 'assets1.xboxlive.cn st.dl.eccdnx.com alibaba.cdn.steampipe.steamcontent.com dl.steam.clngaa.com epicgames-download1-1251447533.file.myqcloud.com',
    '国外游戏下载': 'cache1-tyo1.steamcontent.com assets1.xboxlive.com download.epicgames.com',
    'Xbox': 'xbox.com login.xboxlive.com gamepass.com forza.net minecraft.net',
    '游戏平台': 'store.epicgames.com galaxy-promos.gog.com',
    'Sony': 'playstation.com',
    'Nintendo': 'nintendo.com',
    '微软服务': 'login.live.com bing.com',
    '微软云盘': 'onedrive.live.com foo.sharepoint.com',
    '苹果服务': 'apple.com',
    'GitHub': 'github.com registry-1.docker.io ghcr.io registry.npmjs.org pypi.org brew.sh crates.io registry.yarnpkg.com k8s.io quay.io',
    '国外媒体': 'netflix.com disneyplus.com spotify.com primevideo.com tiktok.com bbc.com reuters.com tv.apple.com',
    '国外社交': 't.me telegram.org x.com reddit.com discord.com line.me whatsapp.com instagram.com',
    '直连': 'nas.lan example.ts.net quickconnect.to tracker.opentrackr.org officecdn.microsoft.com windowsupdate.microsoft.com download.visualstudio.microsoft.com swcdn.apple.com apple.com.cn icloud.com.cn npmmirror.com deepseek.com qwen.ai kimi.ai cn.bing.com',
}
CLASH_ONLY_DIRECT = ('qq.com',)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def key(url):
    return url.split('/')[-1].replace('%40', '@').removesuffix('.yaml') + ('-ip' if '/geoip/' in url else '')


def mcx_url(kind, tag):
    if kind == 'geosite':
        return f"{MCX_BASE}geosite/{tag.replace('@', '%40')}.yaml"
    return f"{MCX_BASE}geoip/{tag}.yaml"


def fetch(url, cache):
    name = key(url)
    need(url.startswith((MCX_BASE, 'https://raw.githubusercontent.com/217heidai/adblockfilters/dist/')), url)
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


def load_local_list(name):
    path = ROOT / 'lists' / name
    need(path.is_file(), f'missing local list: {path}')
    lines = [l.strip() for l in path.read_text(encoding='utf8').splitlines() if l.strip() and not l.strip().startswith('#')]
    need(lines, f'empty local list: {name}')
    if name in IP_LIST_MAP:
        for item in lines:
            m = re.fullmatch(r'(IP-CIDR6?),([^,]+),no-resolve', item)
            need(m, f'bad IP rule in {name}: {item}')
            net = ipaddress.ip_network(m.group(2))
            need((m.group(1) == 'IP-CIDR6') == (net.version == 6), f'IP version mismatch in {name}: {item}')
    else:
        for item in lines:
            need(re.fullmatch(r'DOMAIN(?:-SUFFIX)?,[a-z0-9.-]+', item), f'bad domain rule in {name}: {item}')
    return lines


def parse(text, platform):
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
    need(len(rules) <= 64, f'{platform}: {len(rules)} ruleset lines exceed converter limit 64')
    print(platform, 'ruleset budget', len(rules), '/ 64')

    for g in ('台湾自动', '台湾稳定', '♻️ 四区优选'):
        need('🇨🇳' not in ' '.join(groups[g]), g + ' must not match CN flag')

    expanded = []
    logical = []
    for g, v in rules:
        need(not v.startswith('surge:data:'), f'{platform}: forbidden surge:data URI')
        if v.startswith(LIST_PREFIX):
            need(v.endswith(',86400'), f'{platform}: bad list ending: {v}')
            name = v[len(LIST_PREFIX):].removesuffix(',86400')
            items = load_local_list(name)
            if name in IP_LIST_MAP:
                logical.append((g, 'geoip', name.removesuffix('-ip.list')))
            else:
                logical.append((g, 'list', name))
            for item in items:
                expanded.append([g, '[]' + item])
        elif v.startswith('[]GEOSITE,'):
            tag = v.split(',', 1)[1]
            logical.append((g, 'geosite', tag))
            expanded.append([g, 'clash-domain:' + mcx_url('geosite', tag)])
        elif v.startswith('clash-domain:'):
            u = v.split(':', 1)[1].split(',')[0]
            logical.append((g, 'geosite', key(u)))
            expanded.append([g, v])
        elif v.startswith('clash-ipcidr:'):
            u = v.split(':', 1)[1].split(',')[0]
            logical.append((g, 'geoip', key(u).removesuffix('-ip')))
            expanded.append([g, v])
        elif v.startswith('quanx:'):
            u = v.split(':', 1)[1].split(',')[0]
            logical.append((g, 'quanx', key(u)))
            expanded.append([g, v])
        else:
            logical.append((g, 'inline', v))
            expanded.append([g, v])

    if platform == 'clash':
        raw_vals = [v for _, v in rules]
        need(not any(v.startswith(('clash-domain:', 'clash-ipcidr:')) for v in raw_vals), 'clash must use native GEOSITE and local lists')
        need(any('lists/private-ip.list' in v for v in raw_vals), 'clash missing lists/private-ip.list')
        need(any('lists/telegram-ip.list' in v for v in raw_vals), 'clash missing lists/telegram-ip.list')
    elif platform == 'quanx':
        raw_vals = [v for _, v in rules]
        need(any('adblockqxlite.conf' in v for v in raw_vals), 'quanx missing adblockqxlite.conf')
        need(not any('adblockqx.conf' in v for v in raw_vals), 'quanx must not use full adblockqx.conf')
        need(not any('geosite/cn.yaml' in v for v in raw_vals), 'quanx must omit geosite/cn.yaml')

    need(rules[-2:] == [['🎯 直连', '[]GEOIP,CN'], ['🐟 漏网之鱼', '[]FINAL']], f'{platform}: invalid tail')
    need(sum(v == '[]FINAL' for _, v in rules) == 1, f'{platform}: early FINAL')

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
    for g in ('🛡️ AI 稳定', '🛡️ Google 优选', '♻️ 四区优选', '🌐 全球自动', '韩国稳定'):
        patterns = [re.compile(p) for p in groups[g] if not p.startswith('[]')]
        def accepts(s):
            return any(p.search(s) for p in patterns)
        need(not any(accepts(s) for s in ('懒人 01', '过期 US', '回国 日本', '游戏专线 香港', '直连')), g)
        need(accepts('港美 01') == (g == '🛡️ Google 优选'), g)
        need(accepts('美国 01 | 2x') == (g not in ('♻️ 四区优选', '韩国稳定')), g)
    return expanded, logical


def check(rules, data, platform):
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
    need(active == expected, f'{platform}: fully shadowed groups: {expected - active}')
    errors = []
    for label, tests in TESTS.items():
        for d in tests.split():
            if not lookup(d).endswith(' ' + label):
                errors.append(f'{platform}: {d}: {lookup(d)} expected {label}')
    for d in CLASH_ONLY_DIRECT:
        res = lookup(d)
        if platform == 'clash':
            if not res.endswith(' 直连'):
                errors.append(f'clash: {d}: {res} expected 直连')
        else:
            if res != 'unmatched':
                errors.append(f'quanx: {d}: {res} expected unmatched (fallback to GEOIP,CN)')
    need(not errors, '\n'.join(errors))
    print(platform, 'PASS', sum(len(ds.split()) for ds in TESTS.values()) + len(CLASH_ONLY_DIRECT), 'domain tests,', len(active), 'active domain groups')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--cache', type=Path, help='offline fixtures directory')
    cache = p.parse_args().cache
    a, la = parse((ROOT / 'rules4clash.ini').read_text(encoding='utf8'), 'clash')
    b, lb = parse((ROOT / 'rules4quanx.ini').read_text(encoding='utf8'), 'quanx')
    need([row for row in la if row != ('🎯 直连', 'geosite', 'cn')] ==
         [row for row in lb if row != ('🛡️ AdBlock', 'quanx', 'adblockqxlite.conf')],
         'platform logical divergence')

    urls = sorted({
        *(s.split(':', 1)[1].split(',')[0] for _, s in a if s.startswith('clash-domain:')),
        *(s.split(':', 1)[1].split(',')[0] for _, s in b if s.startswith(('clash-domain:', 'clash-ipcidr:', 'quanx:'))),
    })
    need({key(u) for u in urls} == set(COUNTS), f'source list changed: diff={set(COUNTS) ^ {key(u) for u in urls}}')
    with ThreadPoolExecutor(6) as ex:
        data = dict(zip(urls, ex.map(lambda u: fetch(u, cache), urls)))

    for local_name, upstream_key in IP_LIST_MAP.items():
        local_cidrs = {line.split(',')[1] for line in load_local_list(local_name)}
        upstream_url = mcx_url('geoip', upstream_key.removesuffix('-ip'))
        upstream_cidrs = set(data[upstream_url])
        need(local_cidrs == upstream_cidrs, f'{local_name} drifted from upstream {upstream_key}')

    check(a, data, 'clash')
    check(b, data, 'quanx')


if __name__ == '__main__':
    main()
