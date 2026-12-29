# OpenClash 与 Quantumult X 分流

## Quantumult X

备份当前配置，导入 [QuantumultX.conf](https://raw.githubusercontent.com/NoobUncleLau/rules4clash/main/QuantumultX.conf)，在节点资源中添加自己的订阅，更新节点和分流资源后再启用。公开版不含节点、私人规则或证书。使用原生订阅，无需订阅转换服务。

- 远程规则每 48 小时请求更新。配置引用 [KOP-XIAO 资源解析器](https://github.com/KOP-XIAO/QuantumultX)，在客户端读取 MetaCubeX YAML 和仓库的 classical 列表。原生广告表直接加载。
- AdBlock 仅含 reject 和 direct，默认拒绝。国内专项与 GEOIP,CN 直连，未加载全量 cn 域名表。
- 更新节点或规则资源不会替换策略组定义。更换配置前请保留个人订阅与本地设置。

## OpenClash

使用 [rules4clash.ini](https://raw.githubusercontent.com/NoobUncleLau/rules4clash/main/rules4clash.ini) 作为 subconverter 外部模板，目标选 clash。路由器使用 Mihomo，开启 GeoSite 更新。广告由 AdGuard Home 处理。私网和 Telegram IP 使用仓库里的 no-resolve 列表。开启 BT/PT 覆写会改变未命中流量的去向。

## 策略

OpenClash 12 个业务组，QuanX 13 个。两端各有 10 个节点组。

- 默认代理使用港台日新自动测速。香港、台湾、日本、新加坡、美国各自独立测速。三组 AI 专线按订阅顺序在各组内回退。手动选择包含有效专线。
- Gemini（含 Google、YouTube、Antigravity）默认 AI-港新。OpenAI、Claude 和其他 AI 默认 AI-港美。四组均无直连和默认代理选项。请确认订阅有对应线路，没有时改选其他地区。
- 游戏平台、国外社交、微软服务和苹果服务隐藏三个专线组，仍可经默认代理或手动选择使用专线。除 AdBlock 外，其余业务组提供全部节点组。
- Steam、Xbox、Sony、Nintendo 和国外游戏下载归游戏平台。国内下载优先直连。GitHub 和 Docker 归开发服务，OneDrive 归微软服务。微软、苹果默认直连。

## 检查与回退

使用 Python 3.10+ 执行 `python scripts/check_rules.py`。检查分组、远程资源、域名归属和 IP 列表。每周一北京时间 10:17 及规则变更时运行 [Actions](https://github.com/NoobUncleLau/rules4clash/actions)。需要回退时恢复备份，或使用对应版本的配置及列表。

规则来源包括 [MetaCubeX](https://github.com/MetaCubeX/meta-rules-dat)、[217heidai](https://github.com/217heidai/adblockfilters) 和 [ACL4SSR](https://github.com/ACL4SSR/ACL4SSR)。
