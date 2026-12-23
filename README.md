# rules4clash

两份 subconverter 外部模板。沿用原订阅转换地址，在转换器中选对应目标，不要把 INI 当作客户端配置导入。

| 客户端 | 外部配置 | 目标 |
| --- | --- | --- |
| OpenClash / Mihomo | [rules4clash.ini](https://raw.githubusercontent.com/NoobUncleLau/rules4clash/main/rules4clash.ini) | clash，使用新版字段 |
| Quantumult X | [rules4quanx.ini](https://raw.githubusercontent.com/NoobUncleLau/rules4clash/main/rules4quanx.ini) | quanx |

## 第一次更新

先备份客户端配置。已有客户端可能保留同名策略组上一次的选择。请检查 Gemini 指向 Google 优选，其他三组 AI 指向 AI 稳定，国内游戏下载仅有 DIRECT。刷新订阅后再检查实际生成文件的最后一条规则。

- 默认代理使用香港、台湾、日本、新加坡四区优选。Clash 在四区不可用时尝试全球自动。Quantumult X 默认四区优选，全球自动和全球故障转移可手选。
- 六个地区各有自动测速和按顺序回退两组。测速间隔 300 秒，自动选择容差 50 毫秒。手动选择固定具体节点。倍率不限制。维护及提示信息过滤，特殊专线与普通节点分开。
- Google、YouTube、Gemini、Antigravity 共用 Gemini。Google 优选依次尝试港美、港日、港新，再尝试普通美国、日本、新加坡。特殊线路也可单独选。OpenAI、Claude、其他 AI 默认按美国、日本、新加坡回退。两个 Copilot 属于其他 AI，普通 Bing 属于微软服务。
- AI 组不引用直连或可切换直连的默认代理组。回退顺序通过同一组内按地区依次展开实现。每个动态组末尾都有拒绝候选，避免空组被转换器填成直连。空组与全体离线不同，后者可能仍显示第一个离线节点，连接失败。测速判断连通性，无法验证账号或出口地区资格。
- Steam 商店、社区使用代理。国内下载强制直连，国外下载可选节点。国内下载优先于通用下载，Xbox 优先于微软。下载地域依据列表判断，新 CDN 可能需要补充。
- 微软服务、微软云盘、苹果服务默认直连，已知国内及更新地址优先直连。GitHub、容器和开发资源合并，国内镜像直连。国外社交和国外媒体各自独立，Apple TV+ 归苹果服务。
- 家庭域名请保留在本地。私网域名、群晖、Tailscale 和公共 Tracker 直连。国内域名和 GEOIP,CN 兜底直连，其余交给漏网之鱼。请保留本地网络和 UDP 设置。

## 两端差异与边界

| 项目 | Clash | Quantumult X |
| --- | --- | --- |
| 测速、回退 | url-test、fallback | url-latency-benchmark、available，空闲时不保证定时检查 |
| 默认代理回退 | 四区优先组再尝试全球自动 | 避免在 available 中嵌套测速组，四区全失效时手选全球自动 |
| 空候选 | 仅 REJECT | 转换器可能生成单选 static + reject，需在设备上检查 |
| 广告 | 无 | 217heidai 全量 adblockqx.conf 作为远程过滤器，AdBlock 默认拒绝。切换 direct 会放行并直连 |
| 健康检查 | 组内 HTTPS 204 | 由客户端基础模板的 server_check_url 决定 |

订阅转换器版本、客户端历史策略、规则覆写和未接管的连接都可能影响结果。请用最终配置核查 AI 没有通往 DIRECT 的选项。纯规则不能控制绕过代理内核的流量，也不能按其他设备上的进程识别下载。

OpenClash 的 BT/PT 覆写可能把最终策略改为仅 80、443 端口进入漏网之鱼，其余未命中连接直连。公共 Tracker 列表无法覆盖所有动态对等连接。在下载流量能单独识别之前，保留原有保护，避免产生额外代理流量。

## 检查与回退

每周一北京时间 10:17 计划运行检查，另支持手动触发和相关文件推送检查。结果见 [Actions](https://github.com/NoobUncleLau/rules4clash/actions)。检查只读取公开规则，不上传订阅，不自动修改文件。失败通知取决于 GitHub 个人设置。

本地用 Python 3.10+ 执行 `python scripts/check_rules.py`。脚本检查链接、相对基线下降超过 25% 的条目数、引用循环、动态组的拒绝候选、完全被抢先匹配的域名组和关键域名归属。广告作为独立远程资源检查格式和数量。检查不模拟客户端 DNS、真实节点连通性或订阅服务限制。更新规则源时请复核 scripts/baseline.json。

需要回退时，把外部配置链接中的 main 替换为先前提交 SHA，再转换订阅。也可以在 GitHub 还原对应提交。

规则来自 [MetaCubeX](https://github.com/MetaCubeX/meta-rules-dat)、[217heidai](https://github.com/217heidai/adblockfilters) 和少量参考 [ACL4SSR](https://github.com/ACL4SSR/ACL4SSR) 的域名例外。
