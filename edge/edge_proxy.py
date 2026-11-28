# -*- coding: utf-8 -*-
"""
CDN 边缘节点（Edge / Reverse Proxy）模拟
================================================
角色：面向用户的 CDN 边缘网关。用户只知道网关地址，不接触源站。
行为模拟真实 CDN：
  1. 反向代理到源站 127.0.0.1:8000；
  2. 对外只暴露 CDN 身份（Server、X-Cache、Via、EagleId 类追踪头）；
  3. 剥离源站原生指纹头（Server / X-Powered-By / X-Origin-Host / X-Internal-IP）；
  4. 只转发主站域名；未接入 CDN 的子域名由源站直接应答。

监听：127.0.0.1:8080
"""

from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib import request as urlrequest
import uuid
import datetime

EDGE_ADDR = "127.0.0.1"
EDGE_PORT = 8080
ORIGIN_URL = "http://127.0.0.1:8000"

# CDN 对外使用的伪装身份
EDGE_SERVER = "EdgeCache/1.0 (Alibaba-Swift)"
# 被边缘节点剥离、不允许泄露给用户的源站指纹头
STRIP_RESPONSE_HEADERS = {
    "server", "x-powered-by", "x-origin-host", "x-internal-ip",
}

# 允许经过 CDN 的主站域名；其余 Host 视为直连（本服务不处理）
CDN_DOMAINS = {"lab.example", "www.lab.example"}


class EdgeHandler(BaseHTTPRequestHandler):
    # 清掉 BaseHTTP 默认追加的 "BaseHTTP/0.6 Python/..." Server 前缀
    server_version = EDGE_SERVER
    sys_version = ""

    def log_message(self, fmt, *args):
        print("[edge] %s - %s" % (self.address_string(), fmt % args))

    def _is_cdn_host(self):
        host = self.headers.get("Host", "").split(":")[0]
        return host in CDN_DOMAINS

    def do_GET(self):
        if not self._is_cdn_host():
            # 非主站域名：模拟“该子域名未接入 CDN”，网关不代理
            self.send_response(403)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"403: this virtual host is not served by the CDN edge.")
            return

        # 1) 回源取内容
        upstream = ORIGIN_URL + self.path
        try:
            req = urlrequest.Request(upstream, headers={
                "Host": self.headers.get("Host"),
                "X-Forwarded-For": self.client_address[0],
            })
            with urlrequest.urlopen(req, timeout=10) as resp:
                body = resp.read()
                status = resp.status
                upstream_headers = resp.headers
        except Exception as e:
            self.send_response(502)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(("502 Bad Gateway: %s" % e).encode("utf-8"))
            return

        # 2) 重建响应：剥离源站指纹，加 CDN 身份与缓存/追踪头
        self.send_response(status)
        self.send_header("Server", EDGE_SERVER)
        self.send_header("X-Cache", "HIT TCP_HIT dirn:1:123456")
        self.send_header("Via", "ens-cache1.lab-edge[200-0,H], ens-cache2.lab-edge")
        self.send_header("X-Swift-SaveTime",
                          datetime.datetime.utcnow().strftime("%a, %d %b %Y %H:%M:%S GMT"))
        self.send_header("EagleId", uuid.uuid4().hex[:24])
        self.send_header("Content-Type",
                         upstream_headers.get("Content-Type", "text/html; charset=utf-8"))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    server = HTTPServer((EDGE_ADDR, EDGE_PORT), EdgeHandler)
    print("CDN 边缘网关已启动: http://%s:%d" % (EDGE_ADDR, EDGE_PORT))
    print("代理回源:", ORIGIN_URL)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
