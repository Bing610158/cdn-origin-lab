# 模拟第三方 DNS 历史记录数据库（SecurityTrails / ViewDNS 类工具留存）
# 场景时间线：
#   阶段一（上 CDN 之前）：lab.example 直接解析到源站内网/公网 IP 10.0.8.17
#   阶段二（套上 CDN 之后）：主站解析到边缘网关 127.0.0.1；
#                            子域名 admin/test.lab.example 仍指向源站 10.0.8.17
#
# 练习用法：只看“当前解析”会得到 CDN 地址；翻历史记录才能看到旧的源站 IP。

records = [
    # date        domain              type  value          note
    ["2025-11-02", "lab.example",      "A",   "10.0.8.17",  "上 CDN 前：源站直连"],
    ["2025-12-20", "www.lab.example",  "A",   "10.0.8.17",  "上 CDN 前：源站直连"],
    ["2026-01-15", "admin.lab.example","A",   "10.0.8.17",  "后台子域名，至今未接 CDN"],
    ["2026-03-08", "test.lab.example", "A",   "10.0.8.17",  "测试子域名，至今未接 CDN"],
    ["2026-11-20", "lab.example",      "CNAME","edge.lab-cdn.net", "切换到 CDN 调度域名"],
    ["2026-11-20", "www.lab.example",  "A",   "127.0.0.1",  "当前：CDN 边缘网关地址"],
]
