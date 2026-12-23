# rules4clash

两份 subconverter 外部模板。沿用原订阅转换地址，在转换器中选对应目标，不要把 INI 当作客户端配置导入。

| 客户端 | 外部配置 | 目标 |
| --- | --- | --- |
| OpenClash / Mihomo | [rules4clash.ini](https://raw.githubusercontent.com/NoobUncleLau/rules4clash/main/rules4clash.ini) | clash，使用 Mihomo 原生 `GEOSITE` + 仓库 `lists/` |
| Quantumult X | [rules4quanx.ini](https://raw.githubusercontent.com/NoobUncleLau/rules4clash/main/rules4quanx.ini) | quanx，精简广告表并省略全量 `cn.yaml` |

## 转换兼容性与架构

- **64 条 `ruleset` 上限**：两份模板各自保持在 64 条以内（当前均为 **60 / 64**），内联规则、`GEOIP`、`FINAL` 均计入。超过上限时部分转换器会返回 HTTP 200 和内置默认模板，不能只看下载成功。
- **自定义规则集中托管于 `lists/`**：所有额外域名与 `no-resolve` IP 表均以标准 classical 格式放在本仓库 [lists/](lists/) 目录（`direct-extra.list`、`ai-extra.list`、`steam-core.list`、`game-download-cn.list`、`game-platform-extra.list`、`direct-updates.list`、`dev-extra.list`、`private-ip.list`、`telegram-ip.list`），不再使用易失效的 `surge:data:` 内联 URI。
- **OpenClash / Mihomo 端（轻量化）**：全部 MetaCubeX 域名规则直接使用 `[]GEOSITE,<tag>`，依赖路由器 OpenClash 已开启 GeoSite 自动更新；`private` 与 `telegram` IP 显式使用 `lists/private-ip.list`、`lists/telegram-ip.list`（全部带 `,no-resolve`），既避免 Fake-IP 下被提前解析，也兼容 `enable_geoip_dat=0` 的精简 `Country.mmdb` 环境。
- **Quantumult X 端（防 iOS 50MB OOM）**：广告过滤改用轻量化 `217heidai/adblockfilters/dist/adblockqxlite.conf`（约 6,000+ 条），并省略约 11 万条的 `geosite/cn.yaml`（国内流量由专项直连 + `GEOIP,CN` 兜底），总规则压至约 2 万条以内。转换时请使用 **`expand=true`**，避免生成指向转换器自身 `127.0.0.1` 的回环过滤器链接。

## 策略与更新说明

先备份客户端配置。已有客户端可能保留同名策略组上一次的选择。请检查 Gemini 指向 Google 优选，其他三组 AI 指向 AI 稳定，国内游戏下载仅有 DIRECT。刷新订阅后再检查实际生成文件的最后一条规则。

- 默认代理使用香港、台湾、日本、新加坡四区优选。Clash 在四区不可用时尝试全球自动。Quantumult X 默认四区优选，全球自动和全球故障转移可手选。
- 六个地区各有自动测速和按顺序回退两组。测速间隔 300 秒，自动选择容差 50 毫秒。手动选择固定具体节点。倍率不限制。维护及提示信息过滤，特殊专线与普通节点分开。**台湾正则已移除 `🇨🇳` 旗帜匹配**，避免误抓带国旗的其他线路。
- Google、YouTube、Gemini、Antigravity 共用 Gemini。Google 优选依次尝试港美、港日、港新，再尝试普通美国、日本、新加坡。特殊线路也可单独选。OpenAI、Claude、其他 AI 默认按美国、日本、新加坡回退；两个 Copilot 属于其他 AI；`lists/ai-extra.list` 补齐 `together.ai`、`fireworks.ai`、`replicate.com`。
- AI 组不引用直连或可切换直连的默认代理组。回退顺序通过同一组内按地区依次展开实现。每个动态组末尾都有拒绝候选，避免空组被转换器填成直连。
- Steam 商店、社区使用代理。国内下载强制直连，国外下载可选节点。国内下载优先于通用下载，Xbox 优先于微软。
- **`microsoft@cn` 移至 `bing` 之前**：确保 `cn.bing.com`、`bing.com.cn` 等国内必应域名优先直连，其余 Bing 和微软服务归 `Ⓜ️ 微软服务`（默认直连）。
- **`Apple TV+`（`apple-tvplus`）归 `🎬 国外媒体`**（走代理），其余苹果服务保留在默认直连的 `🍎 苹果服务`。
- GitHub、容器和开发资源合并，国内镜像直连；新增 `lists/dev-extra.list`（`crates.io`、`registry.yarnpkg.com`、`k8s.io`、`quay.io`）。
- 家庭域名请保留在本地。私网域名、群晖、Tailscale 和公共 Tracker 直连。Clash 端由 `geosite/cn` + `GEOIP,CN` 兜底直连，QuanX 端由国内专项 + `GEOIP,CN` 兜底直连，其余交给漏网之鱼。

## 两端差异与边界

| 项目 | Clash | Quantumult X |
| --- | --- | --- |
| 规则加载 | 原生 `GEOSITE` + `lists/`（< 25 KB） | 远程展开 + `lists/`（`expand=true`），省略 `cn.yaml` |
| IP `no-resolve` | `private`/`telegram` 全部带 `,no-resolve` | QuanX 语法不支持，自动省略 |
| 测速、回退 | `url-test`、`fallback` | `url-latency-benchmark`、`available`，空闲时不保证定时检查 |
| 默认代理回退 | 四区优先组再尝试全球自动 | 避免在 `available` 中嵌套测速组，四区全失效时手选全球自动 |
| 广告 | 无 | `217heidai` 精简版 `adblockqxlite.conf`，`AdBlock` 默认拒绝 |

OpenClash 的 BT/PT 覆写（`enable_rule_proxy=1`）会把最终策略改为仅 80、443 端口进入漏网之鱼，其余未命中连接直连。公共 Tracker 列表无法覆盖所有动态对等连接，在下载流量能单独识别之前保留原有保护。

## 检查与回退

每周一北京时间 10:17 计划运行检查，另支持手动触发和 `rules4*.ini`、`lists/**`、`scripts/**` 推送检查。结果见 [Actions](https://github.com/NoobUncleLau/rules4clash/actions)。

本地用 Python 3.10+ 执行 `python scripts/check_rules.py`。脚本检查 `64` 条预算、`lists/` 格式合法性、上游基线数量与 `private`/`telegram` IP 一致性、引用循环、动态组拒绝候选、台湾正则不含 `🇨🇳`、两端逻辑等价性及关键域名归属。

需要回退时，把外部配置链接中的 `main` 替换为先前提交 SHA（例如 `bfb5c32d2799aab7e80add85ba3b07f755acdf92` 或 `47ae69e47c2a8f6a4ff5eb105048c1e3713d71f0`），再转换订阅。也可以在 GitHub 还原对应提交。

规则来自 [MetaCubeX](https://github.com/MetaCubeX/meta-rules-dat)、[217heidai](https://github.com/217heidai/adblockfilters) 和少量参考 [ACL4SSR](https://github.com/ACL4SSR/ACL4SSR) 的域名例外。
