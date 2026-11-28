# -*- coding: utf-8 -*-
"""
源站 Web 服务（Origin Server）
================================================
角色：被 CDN 保护的真实后端服务器。
故意保留了几处“泄露源站”的痕迹，供安全实验练习定位：
  1. 响应头带原始服务器指纹（Server、X-Powered-By、内网主机名）；
  2. 独立子域名 admin.lab.example 直接落在源站，没经过 CDN；
  3. 500/404 错误页回显后端路径与内网 IP；
  4. 提供一个 /send-mail 接口，发信邮件头 Received 回显源站 IP。

监听：127.0.0.1:8000  （实验中可把 127.0.0.1 理解为“源站内网地址”）
"""

from http.server import BaseHTTPRequestHandler, HTTPServer
import socket
import datetime

# ---- 场景常量（练习时对照手册使用）----
ORIGIN_HOST = "origin-internal-01"          # 源站内网主机名（会泄露到响应头/页面）
ORIGIN_PRIVATE_IP = "10.0.8.17"            # 模拟源站内网 IP（错误页/邮件头泄露）
LISTEN_ADDR = "127.0.0.1"
LISTEN_PORT = 8000

# 独立子域名：未接入 CDN，直接解析到源站（手法二：子域名直连）
BARE_SUBDOMAINS = {"admin.lab.example", "test.lab.example"}

MAIN_PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><title>Lab Example</title></head>
<body>
<h1>lab.example 主站</h1>
<p>这是经过 CDN 边缘节点返回的页面。后端源站信息被刻意隐藏在响应头和旁路渠道里。</p>
</body></html>"""

ADMIN_PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><title>Admin Panel</title></head>
<body>
<h1>后台管理（未接入 CDN）</h1>
<p>该子域名直接暴露在源站 {ip}（{host}）上。</p>
</body></html>""".format(ip=ORIGIN_PRIVATE_IP, host=ORIGIN_HOST)


class OriginHandler(BaseHTTPRequestHandler):
    # 清掉 BaseHTTP 默认追加的 "BaseHTTP/0.6 Python/..." Server 前缀
    server_version = "Apache/2.4.57 (Ubuntu)"
    sys_version = ""

    def log_message(self, fmt, *args):
        print("[origin] %s - %s" % (self.address_string(), fmt % args))

    def _common_origin_headers(self):
        # 手法三：源站原生指纹（CDN 通常会剥离/替换这些头）
        self.send_header("Server", "Apache/2.4.57 (Ubuntu)")
        self.send_header("X-Powered-By", "PHP/8.1.2")
        self.send_header("X-Origin-Host", ORIGIN_HOST)
        self.send_header("X-Internal-IP", ORIGIN_PRIVATE_IP)

    def _send_html(self, code, body, extra_headers=None):
        self.send_response(code)
        self._common_origin_headers()
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body.encode("utf-8"))))
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body.encode("utf-8"))

    def do_GET(self):
        host = self.headers.get("Host", "").split(":")[0]

        # 手法二：未走 CDN 的子域名，直接由源站应答
        if host in BARE_SUBDOMAINS:
            self._send_html(200, ADMIN_PAGE)
            return

        if self.path in ("/", "/index.html"):
            self._send_html(200, MAIN_PAGE)
            return

        if self.path.startswith("/send-mail"):
            self._fake_send_mail()
            return

        # 手法三：错误页回显后端路径、内网 IP、主机名
        if self.path.startswith("/status/500"):
            body = ("<h1>500 Internal Server Error</h1>"
                    "<p>Backtrace: /var/www/html/index.php on line 88</p>"
                    "<p>Host: {host} &nbsp; Internal IP: {ip}</p>"
                    ).format(host=ORIGIN_HOST, ip=ORIGIN_PRIVATE_IP)
            self._send_html(500, body)
            return

        body = ("<h1>404 Not Found</h1><p>Requested: {path}</p>"
                "<p>Server: {host} / {ip}</p>").format(
                    path=self.path, host=ORIGIN_HOST, ip=ORIGIN_PRIVATE_IP)
        self._send_html(404, body)

    def _fake_send_mail(self):
        """手法四：模拟一封带 Received 头的邮件源码，回显源站 IP。"""
        now = datetime.datetime.utcnow().strftime("%a, %d %b %Y %H:%M:%S +0000")
        mail = (
            "Received: from {host} ({ip})\n"
            "        by {host}.local with SMTP; {now}\n"
            "From: noreply@lab.example\n"
            "To: you@example.com\n"
            "Subject: Lab notification\n\n"
            "This is a simulated notification message.\n"
        ).format(host=ORIGIN_HOST, ip=ORIGIN_PRIVATE_IP, now=now)

        self.send_response(200)
        self._common_origin_headers()
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(mail.encode("utf-8"))))
        self.end_headers()
        self.wfile.write(mail.encode("utf-8"))


def main():
    server = HTTPServer((LISTEN_ADDR, LISTEN_PORT), OriginHandler)
    print("源站已启动: http://%s:%d  (主机名 %s / 内网IP %s)"
          % (LISTEN_ADDR, LISTEN_PORT, ORIGIN_HOST, ORIGIN_PRIVATE_IP))
    print("未接入 CDN 的子域名:", ", ".join(BARE_SUBDOMAINS))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
