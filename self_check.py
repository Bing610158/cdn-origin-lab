# -*- coding: utf-8 -*-
"""
实验自查脚本：自动探测网关/源站行为，核对四种泄露痕迹是否就位。
用法：python self_check.py
前置：先运行 start_lab.py 起好两个服务。
"""
import urllib.request
import urllib.error

ORIGIN = "http://127.0.0.1:8000"
EDGE = "http://127.0.0.1:8080"
HOST = "www.lab.example"


def get(url, host):
    req = urllib.request.Request(url, headers={"Host": host})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, dict(r.headers), r.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode("utf-8", "ignore")
    except Exception as e:
        return None, {}, str(e)


def check(name, ok, detail):
    print(("[PASS] " if ok else "[FAIL] ") + name + "  -> " + detail)
    return ok


def main():
    results = []

    # 1. 网关是否剥离源站指纹、带 CDN 头
    es, eh, eb = get(EDGE + "/", HOST)
    results.append(check("网关返回 CDN 身份",
                         es == 200 and "EdgeCache" in eh.get("Server", ""),
                         "Server=" + eh.get("Server", "?")))
    results.append(check("网关剥离源站指纹头",
                         "X-Origin-Host" not in eh and "X-Internal-IP" not in eh,
                         "残留: " + ",".join(k for k in eh if k.lower().startswith("x-origin") or k.lower().startswith("x-internal")) or "无"))
    results.append(check("网关带缓存/追踪头",
                         "X-Cache" in eh and "Via" in eh,
                         "X-Cache=" + eh.get("X-Cache", "?")))

    # 2. 源站直连保留指纹
    os_, oh, ob = get(ORIGIN + "/", HOST)
    results.append(check("源站直连暴露内网主机名",
                         "origin-internal-01" in oh.get("X-Origin-Host", ""),
                         "X-Origin-Host=" + oh.get("X-Origin-Host", "?")))
    results.append(check("源站直连暴露内网 IP",
                         "10.0.8.17" in oh.get("X-Internal-IP", ""),
                         "X-Internal-IP=" + oh.get("X-Internal-IP", "?")))

    # 3. 错误页泄露
    _, _, ob404 = get(ORIGIN + "/foo", HOST)
    results.append(check("404 错误页回显源站信息",
                         "10.0.8.17" in ob404 and "origin-internal-01" in ob404,
                         "含内网 IP/主机名" if "10.0.8.17" in ob404 else "未回显"))

    # 4. 子域名直连
    _, _, adm = get(ORIGIN + "/", "admin.lab.example")
    results.append(check("未接 CDN 子域名直连源站",
                         "10.0.8.17" in adm, "admin.lab.example 页面含源站 IP"))

    # 5. 邮件头
    _, _, mail = get(ORIGIN + "/send-mail", HOST)
    results.append(check("邮件 Received 头回显源站",
                         "Received: from origin-internal-01 (10.0.8.17)" in mail,
                         "首行 Received 记录源站"))

    # 6. 网关拒绝未接入子域名
    gs, _, _ = get(EDGE + "/", "admin.lab.example")
    results.append(check("网关不代理未接入子域名",
                         gs in (403, 404), "状态码=%s" % gs))

    print("\n合计 %d/%d 通过。" % (sum(results), len(results)))
    if not all(results):
        print("有未通过项：请先确认 start_lab.py 已启动，再按 README 排查。")


if __name__ == "__main__":
    main()
