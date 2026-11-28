# 真实 CDN 厂商特征识别速查表

> 配合 `README.md` 第四节使用。识别顺序：**调度域名 → 响应头专属字段 → IP/ASN/反解 → 证书 SAN**，至少两项一致再下结论。

## 一、海外 CDN

| 厂商 | 调度 / 反解域名 | 专属响应头 | 代表 ASN / 网段 |
|---|---|---|---|
| Cloudflare | `*.cloudflare.com`、`*.cf-ip.net`、`*.cdn.cloudflare.net` | `CF-Ray`、`CF-Cache-Status`、`Server: cloudflare`、`CF-Visitor` | AS13335；`104.16.0.0/13`、`172.64.0.0/13` |
| Akamai | `*.edgekey.net`、`*.akamaiedge.net`、`*.akamai.net` | `Server: AkamaiGHost`、`X-Akamai-*` | AS20940 |
| Amazon CloudFront | `*.cloudfront.net` | `Server: CloudFront`、`X-Amz-Cf-Id`、`X-Cache: Error from cloudfront` | AS16509 |
| Fastly | `*.fastly.net`、`*.global.ssl.fastly.net` | `X-Served-By`、`X-Cache`、`Via: cache`；ETag 常以 `F` 开头 | AS54113 |
| StackPath / Highwinds | `*.stackpathcdn.com`、`*.highwinds.com` | `X-HW-*`、`Server: StackPath` | AS204988 等 |
| Imperva (Incapsula) | `*.incapsula.com`、`*.insnw.net` | `X-CDN: Incapsula`、`X-Iinfo`、`Server: Incapsula` | AS19551 |
| Bunny / KeyCDN | `*.bunnycdn.com`、`*.kxcdn.com` | 各自 `X-Cache` / `Via` | 对应厂商 ASN |

## 二、国内 CDN / 云加速

| 厂商 | 调度 / 反解域名 | 专属响应头 | 代表 ASN / 网段 |
|---|---|---|---|
| 阿里云 CDN/DCDN（淘宝 tbcache） | `*.alibabadns.com`、`*.gds.alibabadns.com`、`*.tbcache.com`、`*.cdngslb.com` | `Server: Tengine`、`X-Swift-*`、`Ali-Swift-*`、`Via: ens-cache*`、`EagleId` | AS37963、AS24429；`140.205.x`、`163.181.x`、`47.246.x`、`43.109.x` |
| 腾讯云 EdgeOne / 云加速 | `*.tencentcdn.com`、`*.cdn.dnsv1.com`、`*.edgeone.ns.io` | `X-NWS-LOG-UUID`、`Server: edgeone` | AS45090、AS133494 |
| 百度云加速 / 百度 CDN | `*.yunjiasu.com`、`*.bdydns.com` | `X-BD-*`、`Server: yunjiasu` | AS38366 |
| 华为云 CDN | `*.myhuaweicloud.com`、`*.cdn.huaweicloud.com` | `X-Cache`、`Via` 华为缓存标识 | AS136907 等 |
| 网宿 CDN | `*.wscdn.cn`、`*.wsdvs.com`、`*.chinanetcenter.com` | `X-WS-*`、`Server: ws` | AS4808 |
| 金山云 CDN | `*.ksyun.com`、`*.ks-cdn.com` | `X-KS-*` | AS166231 |
| 又拍云 UPYUN | `*.upai.com`、`*.upyun.com` | `X-Upyun-*`、`Server: upyun` | AS58466 |

## 三、头字段 → 厂商 快速反查

| 看到的字段 | 厂商 |
|---|---|
| `CF-Ray` / `CF-Cache-Status` | Cloudflare |
| `AkamaiGHost` / `X-Akamai-` | Akamai |
| `X-Amz-Cf-Id` / `Server: CloudFront` | Amazon CloudFront |
| `X-Served-By`（fastly） | Fastly |
| `Tengine` + `X-Swift-*` + `EagleId` | 阿里系（含淘宝 tbcache） |
| `X-NWS-LOG-UUID` / `edgeone` | 腾讯云 |
| `X-Upyun-*` | 又拍云 |
| `X-WS-*` | 网宿 |

## 四、注意事项

- `Server: nginx/Tengine` 本身**不是** CDN 证据，源站也可能使用；需配合缓存头、调度域名、ASN。
- 同一大厂有多套域名（阿里 `alibabadns/tbcache/cdngslb`，腾讯新旧体系），别只认一个。
- 自研边缘网络的大厂，Whois 不一定标注 CDN，以响应头、反解域名和全球节点分布为准。
- 识别厂商只是资产测绘一步；**找到源站仍要走历史解析、子域名、证书 SAN、邮件头等旁路**，且仅限授权环境。
