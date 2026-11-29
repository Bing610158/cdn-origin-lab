# CDN 掩护下的源站定位 · 本地实验环境

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-lightgrey.svg)](#快速开始)
[![Topics](https://img.shields.io/badge/topics-cdn%20%C2%B7%20dns%20%C2%B7%20reconnaissance%20%C2%B7%20security--lab-ff69b4.svg)](https://github.com/Bing610158/cdn-origin-lab)

> 一个**授权自建、本机闭环**的网络安全教学实验：用双服务模拟"CDN 边缘网关 + 源站 Web"，
> 演示 CDN 在网络侧掩盖源站的方式，并在历史 DNS、子域名、响应头/错误页、邮件头四条旁路渠道上复现源站痕迹识别。
> 所有域名、IP、邮件均为虚构模拟数据，不包含任何攻击载荷，请勿用于未授权目标。

## 快速开始

```powershell
# 要求：Python 3.10+，无需第三方依赖
python start_lab.py     # 启动源站(8000) + CDN 网关(8080)
python self_check.py    # 自动核对 9 项场景痕迹
python query_history.py # 查看模拟的历史 DNS 记录
python stop_lab.py      # 停止并释放端口
```

## 目录

- [`README.md`](./README.md) — 完整实验手册（拓扑、步骤、判断对照表、自检清单）
- [`新手通关手册.md`](./新手通关手册.md) — 网安小白向使用说明与分关通关指南（概念铺垫 + 四关实操 + 答案速查）
- [`CDN厂商特征速查表.md`](./CDN厂商特征速查表.md) — 主流 CDN 厂商域名 / 响应头 / ASN 对照
- `origin/` — 模拟源站（故意保留指纹、子域名、邮件头泄露）
- `edge/` — 模拟 CDN 边缘网关（反向代理、剥离指纹、加缓存头）
- `data/` — 模拟历史解析记录数据

## 合规声明

本项目仅用于课堂实验与自有资产练习。子域名枚举、端口探测、绕过 CDN 回源等动作必须在获得书面授权的靶场或自有环境中进行。详见手册"合规与安全边界"一节。

---

> 适用场景：网络安全课程实验 / 靶场练习。整套环境在本机闭环运行，不访问任何未授权目标；所有"域名、IP、邮件"均为虚构模拟数据。
> 目标：理解 CDN 在网络侧暴露的特征，并在**授权的自建环境**中演练四种反查源站的旁路渠道。

---

## 一、场景拓扑

```
                        用户（本机浏览器 / curl）
                              │
              ┌───────────────┴───────────────┐
              │  hosts 模拟 DNS 调度           │
              │  lab.example / www → 127.0.0.1 │
              └───────────────┬───────────────┘
                              │ HTTP :8080
                   ┌──────────▼───────────┐
                   │  CDN 边缘网关（模拟）  │  edge_proxy.py
                   │  - 反向代理回源        │  Server: EdgeCache/1.0
                   │  - 剥离源站指纹头      │  X-Cache / Via / EagleId
                   │  - 加缓存与追踪头     │
                   └──────────┬───────────┘
                              │ 回源 :8000
                   ┌──────────▼───────────┐
                   │  源站 Web（模拟）      │  origin_server.py
                   │  origin-internal-01  │  内网 IP 10.0.8.17
                   │  故意保留泄露痕迹      │
                   └──────────────────────┘

未接入 CDN 的子域名（旁路，直接到源站）：
  admin.lab.example   test.lab.example
```

| 角色 | 程序 | 监听 | 对外身份 |
|---|---|---|---|
| CDN 边缘网关 | `edge/edge_proxy.py` | 127.0.0.1:8080 | `EdgeCache/1.0 (Alibaba-Swift)`，带 `X-Cache`、`Via`、`EagleId` |
| 源站 | `origin/origin_server.py` | 127.0.0.1:8000 | `Apache/2.4.57 (Ubuntu)`、`PHP/8.1.2`、内网主机名 `origin-internal-01`、内网 IP `10.0.8.17` |

> 说明：实验里源站和网关都在本机，用端口区分；真实公网中它们位于不同网络，源站 IP 不会出现在主站公开解析里。

---

## 二、环境准备（已在本机完成的检查）

- 操作系统：Windows；Python 3.13 可用；Docker 未安装（本方案不依赖 Docker）。
- 端口 8000 / 8080 空闲；无需管理员端口，改 hosts 时才需要管理员权限。

### 2.1 启动服务

在 `cdn-lab` 目录下执行：

```powershell
python start_lab.py
```

会弹出两个独立窗口，分别跑源站和网关。停止：

```powershell
python stop_lab.py
```

### 2.2 配置 hosts（模拟 DNS）

**推荐**：右键 `add_hosts.bat` → **以管理员身份运行**，自动备份、去重并写入 4 条解析；撤销运行 `add_hosts.bat /remove`。

也可手动用管理员编辑器打开 `C:\Windows\System32\drivers\etc\hosts`，把 `hosts.sample` 内容追加进去：

```hosts
127.0.0.1   lab.example
127.0.0.1   www.lab.example
127.0.0.1   admin.lab.example
127.0.0.1   test.lab.example
```

> 不改 hosts 也能练：用 curl/Invoke-WebRequest 手动带 `Host` 头即可（见下文字段标注）。

### 2.3 验证链路

```powershell
# 走 CDN 网关（Host: www.lab.example）
Invoke-WebRequest http://127.0.0.1:8080/ -Headers @{Host="www.lab.example"}

# 直连源站
Invoke-WebRequest http://127.0.0.1:8000/ -Headers @{Host="www.lab.example"}
```

预期：网关响应头是 CDN 身份；源站响应头带原始指纹（对照第四节判断表）。

---

## 三、实验任务：四条旁路渠道反查源站

### 手法一：历史 DNS 记录对比

**原理**：站点上 CDN 之前解析过源站 IP，第三方 DNS 数据库（SecurityTrails、ViewDNS、VirusTotal、微步等）会留存历史 A 记录。当前解析是 CDN 地址，翻旧记录才能看到源站。

**实操**：

```powershell
# 列出全部历史记录
python query_history.py

# 按域名过滤
python query_history.py lab.example
python query_history.py admin.lab.example
```

**观察要点**：

- 最新一条 `www.lab.example → 127.0.0.1`（CDN 网关）；
- 早期记录 `lab.example / www.lab.example → 10.0.8.17`，这个旧 A 记录就是上 CDN 前的源站 IP；
- 子域名记录至今仍指向 `10.0.8.17`。

**真实环境对应工具**：SecurityTrails、ViewDNS History DNS、DNSDumpster、VirusTotal 域名解析历史、微步在线 X 视图。

---

### 手法二：子域名直连泄露

**原理**：后台、测试站、API、图片站常被运维漏掉 CDN 接入，DNS 直接解析到源站。枚举子域名 + 证书 SAN（`crt.sh`）可发现这些"漏网"主机。

**实操**：

```powershell
# 直接请求未接 CDN 的子域名（走源站 8000）
Invoke-WebRequest http://127.0.0.1:8000/ -Headers @{Host="admin.lab.example"}
Invoke-WebRequest http://127.0.0.1:8000/ -Headers @{Host="test.lab.example"}
```

**观察要点**：

- 页面直接回显"未接入 CDN"，并写出源站 `10.0.8.17 / origin-internal-01`；
- 若经网关 8080 访问这些子域名，会被边缘拒绝（403，未配置该虚拟主机）。

**真实环境对应动作**：

- 子域名枚举：`amass enum`、`subfinder`、字典爆破；
- 证书反查：`crt.sh/?q=lab.example`，看 SAN 字段里挂着哪些主机名；
- 对发现的子域名逐个解析，未走 CDN 的即为源站入口。

---

### 手法三：HTTP 响应头与错误页指纹

**原理**：CDN 通常会替换/剥离源站 `Server`、`X-Powered-By` 等头；而源站自身的错误页、调试信息、内网主机名、路径仍可能泄露。对比边缘节点与可疑直连目标的指纹，可识别源站。

**实操（直连源站观察泄露）**：

```powershell
# 正常页响应头：源站指纹
Invoke-WebRequest http://127.0.0.1:8000/ -Headers @{Host="www.lab.example"}

# 404 错误页：回显后端路径、主机名、内网 IP
Invoke-WebRequest http://127.0.0.1:8000/foo -Headers @{Host="www.lab.example"} -SkipHttpErrorCheck

# 500 错误页：回显堆栈路径与内网信息
Invoke-WebRequest http://127.0.0.1:8000/status/500 -Headers @{Host="www.lab.example"} -SkipHttpErrorCheck
```

**观察要点**：

- 源站直连可见 `Server: Apache/2.4.57 (Ubuntu)`、`X-Powered-By: PHP/8.1.2`、`X-Origin-Host`、`X-Internal-IP`；
- 错误页正文直接打印 `origin-internal-01 / 10.0.8.17` 和文件路径；
- 经网关访问时，这些头被剥离，只剩 CDN 身份。

**真实环境对应动作**：F12 → Network → Response Headers；对比 `Server`、`Via`、`X-Cache`、厂商专属头；留意 404/500 页面与默认错误页。

---

### 手法四：邮件头回显源站 IP

**原理**：站点发出的注册/通知/找回密码邮件，其原始邮件头 `Received` 字段会按投递链路逐级记录服务器主机名与 IP；最贴近源站的一跳，常暴露后端真实地址。

**实操**：

```powershell
# 获取一封模拟邮件源码（源站发出，头里带源站主机名与 IP）
Invoke-WebRequest http://127.0.0.1:8000/send-mail -Headers @{Host="www.lab.example"}
```

**观察要点**：邮件源码首行：

```
Received: from origin-internal-01 (10.0.8.17)
        by origin-internal-01.local with SMTP; ...
```

`Received` 中最内侧（最靠近发件人）的主机名/IP 即源站。

**真实环境对应动作**：邮箱里"查看原始邮件/显示完整邮件头"，从下往上读 `Received` 链；注意 CDN/WAF 一般只代理 Web 流量，不代理 SMTP，所以邮件头常成为突破口。

---

## 四、真实 CDN 厂商特征识别对照

判定"套了 CDN"之后，下一步是认厂。厂商特征主要看四处：**CNAME/调度域名、响应头专属字段、证书/反解域名、IP 段与 ASN**。下表按主流厂商整理，可对照 check-host 的 DNS / Ping / HTTP 报告逐项核对。

### 4.1 海外主流 CDN

| 厂商 | 调度/反解域名特征 | 专属响应头 | 证书/备注 | IP 段与 ASN |
|---|---|---|---|---|
| **Cloudflare** | `*.cloudflare.com`、`*.cf-ip.net`；反解多为 `*.cdn.cloudflare.net` | `CF-Ray`、`CF-Cache-Status`、`Server: cloudflare`、`CF-Visitor` | 证书常由 Cloudflare 签发；免费版站点套橙云 | AS13335 Cloudflare，段如 `104.16.0.0/13`、`172.64.0.0/13` |
| **Akamai** | `*.edgekey.net`、`*.akamaiedge.net`、`*.akamai.net` | `Server: AkamaiGHost`、`X-Akamai-*`、`X-Akamai-Transformed` | 证书 SAN 常含 `edgekey.net`；老站多见 | AS20940 Akamai，全球大量 Anycast 段 |
| **Amazon CloudFront** | `*.cloudfront.net` | `Server: CloudFront`、`X-Amz-Cf-Id`、`X-Cache: Error from cloudfront` | 证书为 Amazon 颁发；常配 S3 源站 | AS16509 Amazon，段分散在全球 |
| **Fastly** | `*.fastly.net`、`*.global.ssl.fastly.net` | `Via` 含 `cache`；`X-Served-By`、`X-Cache`；`Server: fastly` | ETag 常以 `F` 开头；头里见 `fastly` | AS54113 Fastly |
| **StackPath / Highwinds** | `*.stackpathcdn.com`、`*.highwinds.com` | `X-HW-*`、`Server: StackPath` | 中小企业站较多 | AS204988 等 |
| **Imperva (Incapsula)** | `*.incapsula.com`、`*.insnw.net` | `X-CDN: Incapsula`、`X-Iinfo`、`Server: Incapsula` | WAF + CDN 一体；常带拦截页 | AS19551 Imperva |
| **KeyCDN / Bunny CDN / 其他** | `*.kxcdn.com`、`*.bunnycdn.com` | 各自 `X-Cache`/`Via` 字段 | 看反解域名最直接 | 对应厂商 ASN |

### 4.2 国内主流 CDN / 云加速

| 厂商 | 调度/反解域名特征 | 专属响应头 | 证书/备注 | IP 段与 ASN |
|---|---|---|---|---|
| **阿里云 CDN / DCDN（含淘宝 tbcache）** | `*.alibabadns.com`、`*.gds.alibabadns.com`、`*.tbcache.com`、`*.cdngslb.com`、`*.aliyun.com` | `Server: Tengine`、`X-Swift-*`、`Ali-Swift-*`、`X-Cache`、`Via: ens-cache*`、`EagleId` | 1688/淘宝/阿里系站点多见；`Tengine` 为阿里系 Web 服务器 | AS37963 ALIBABA-CN-NET、AS24429 浙江淘宝网络；段如 `140.205.x`、`163.181.x`、`47.246.x`、`43.109.x` |
| **腾讯云 EdgeOne / 云加速** | `*.tencentcdn.com`、`*.cdn.dnsv1.com`、`*.edgeone.ns.io` | `X-NWS-LOG-UUID`、`Server: edgeone`、`X-Cache` | 新旧体系并存，先看域名再看头 | AS45090 Tencent Cloud、AS133494 等 |
| **百度云加速 / 百度 CDN** | `*.yunjiasu.com`、`*.bdydns.com`、`*.baiducdn.com` | `X-BD-*`、`Server: yunjiasu` | 中小站套云加速多见 | AS38366 百度 |
| **华为云 CDN** | `*.myhuaweicloud.com`、`*.cdn.huaweicloud.com` | `X-Cache`、`Via` 含华为缓存标识 | 政企站较多 | AS136907 等 |
| **网宿 CDN** | `*.wscdn.cn`、`*.wsdvs.com`、`*.chinanetcenter.com` | `X-WS-*`、`Server: ws` | 老牌中立 CDN，大量第三方站点接入 | AS4808 网宿 |
| **金山云 CDN** | `*.ksyun.com`、`*.ks-cdn.com` | `X-KS-*` | 视频/下载站多见 | AS166231 金山云 |
| **又拍云 UPYUN** | `*.upai.com`、`*.upyun.com` | `X-Upyun-*`、`Server: upyun` | 静态资源/图床常见 | AS58466 又拍云 |

### 4.3 识别步骤（对着报告走）

1. **看 DNS / CNAME**：主站最终 CNAME 到哪家调度域名，基本先锁定厂商（如云宝 `tbcache.com`、Cloudflare `cloudflare.com`）。
2. **看响应头专属字段**：`CF-Ray`→Cloudflare；`AkamaiGHost`→Akamai；`Tengine + X-Swift`→阿里；`X-Amz-Cf-Id`→CloudFront。
3. **看 IP 段与 ASN**：把报告里的 IP 贴到 `bgp.he.net`、`ipinfo.io`、Shodan，核对 ASN 与反解主机名；反解域名带厂商字样是强证据。
4. **看证书**：`crt.sh` 或浏览器证书详情，SAN/签发方能辅助区分（如 Akamai 的 `edgekey.net`、Cloudflare 证书）。
5. **交叉印证**：单一信号（如 Tengine）可能是自建服务，需域名 + 响应头 + ASN 至少两项一致才下结论。

### 4.4 易混点提醒

- **`Server: nginx` / `Tengine` 不等于 CDN**：源站也可能用 nginx/Tengine；必须结合缓存头、调度域名、ASN 判断。
- **同一大厂多套体系**：阿里系有 `alibabadns`/`tbcache`/`cdngslb`，腾讯新旧云加速并存，别只认一个域名。
- **自建 CDN / 大站自研调度**：如部分互联网大厂自有边缘网络，公开 Whois 不一定写"CDN"，此时以响应头、反解和节点分布为准。
- **识别厂商 ≠ 找到源站**：认厂只是资产测绘的一步，源站仍需走历史解析、子域名、证书 SAN、邮件头等旁路渠道。

---

## 五、CDN 节点 vs 源站 · 判断对照表

| 维度 | CDN 边缘节点（网关表现） | 源站（origin 表现） |
|---|---|---|
| 解析位置 | 主站 CNAME 到调度域名，多地多网段 | 历史记录/子域名直接 A 记录到固定 IP |
| `Server` 头 | `EdgeCache/1.0 (Alibaba-Swift)` 类网关名 | `Apache/2.4.57 (Ubuntu)` 等原始 Web 服务器 |
| 缓存/追踪头 | 有 `X-Cache`、`Via`、`X-Swift-*`、`EagleId` | 无此类缓存头 |
| 指纹头 | 剥离 `X-Powered-By`、`X-Origin-Host`、`X-Internal-IP` | 原样返回内网主机名、内网 IP |
| 错误页 | 自定义/通用，不含后端路径 | 回显堆栈、文件路径、内网 IP/主机名 |
| 子域名 | 仅配置主站虚拟主机，未接入子域返回 403 | 子域名直接应答并回显源站信息 |
| 邮件头 | 不经过 CDN（SMTP 不走边缘） | `Received` 记录源站主机名/IP |
| 延迟分布 | 多地就近低延迟；同国按 PoP 覆盖分化 | 固定机房，延迟随地理距离平滑变化 |

---

## 六、复现与重置

```powershell
# 启动
python start_lab.py

# 停止并释放端口
python stop_lab.py

# 查看历史 DNS
python query_history.py [域名]
```

目录结构：

```
cdn-lab/
├── start_lab.py            # 一键启动（源站 + 网关）
├── stop_lab.py             # 停止并清理端口
├── query_history.py        # 历史 DNS 查询（模拟第三方留存库）
├── self_check.py           # 自动自查脚本
├── hosts.sample            # hosts 配置样例
├── add_hosts.bat           # Windows 一键配置 hosts（右键以管理员身份运行，/remove 回滚）
├── 新手通关手册.md           # 小白向使用说明与分关通关指南
├── CDN厂商特征速查表.md      # 主流 CDN 厂商域名/响应头/ASN 对照
├── origin/
│   └── origin_server.py    # 源站（故意泄露指纹/子域/邮件头）
├── edge/
│   └── edge_proxy.py       # CDN 边缘网关（反代 + 剥离指纹 + 缓存头）
└── data/
    └── dns_history.py      # 模拟历史解析记录数据
```

---

## 七、合规与安全边界

1. 本实验所有域名、IP、邮件均为虚构，仅在本机闭环；**不要把这些手法用于未授权的公网目标**。
2. 真实环境中的子域名枚举、端口扫描、绕过 CDN 回源等动作，必须在获得书面授权的靶场或自有资产上进行。
3. 实验重点是理解"CDN 如何掩盖源站、又在哪些旁路渠道留下痕迹"，不提供任何攻击载荷或免杀手段。

---

## 八、自检清单（做完逐项打勾）

- [ ] 能用 `start_lab.py` 起两个服务，并确认 8000/8080 在监听。
- [ ] 能说出网关与源站各自的监听端口、对外 `Server` 身份。
- [ ] 走网关访问主站，响应头里**看不到** `X-Origin-Host / X-Internal-IP / X-Powered-By`。
- [ ] 直连源站，能在响应头和错误页里指出源站主机名 `origin-internal-01` 与内网 IP `10.0.8.17`。
- [ ] 用历史记录工具找出上 CDN 前的旧 A 记录，并说明它为何能指向源站。
- [ ] 能列出两个未接入 CDN 的子域名，并复现其直连响应。
- [ ] 能从模拟邮件 `Received` 头中读出最内侧发件服务器标识。
- [ ] 能对照第四节表格，区分一条观测结果属于 CDN 节点还是源站。
- [ ] 看到 `CF-Ray`、`AkamaiGHost`、`Tengine/X-Swift`、`X-Amz-Cf-Id` 能分别说出对应厂商。
- [ ] 知道识别厂商要"调度域名 + 响应头 + ASN/反解"至少两项交叉印证，不能只看 Server 头。
- [ ] 清楚本实验为授权自建环境，未对任何外部目标实施探测。
