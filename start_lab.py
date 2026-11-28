# -*- coding: utf-8 -*-
"""
一键启动实验：源站(8000) + CDN 边缘网关(8080)
用法：在本目录执行  python start_lab.py
停止：直接关闭两个窗口，或运行 stop_lab.py
"""
import subprocess
import sys
import os

BASE = os.path.dirname(os.path.abspath(__file__))

services = [
    ("源站 Origin", os.path.join(BASE, "origin", "origin_server.py")),
    ("CDN 边缘 Edge", os.path.join(BASE, "edge", "edge_proxy.py")),
]

procs = []
for name, script in services:
    print("启动 %s -> %s" % (name, script))
    p = subprocess.Popen(
        [sys.executable, script],
        cwd=BASE,
        creationflags=subprocess.CREATE_NEW_CONSOLE,
    )
    procs.append(p)

print("\n两个服务已在独立窗口启动：")
print("  源站:   http://127.0.0.1:8000")
print("  CDN网关: http://127.0.0.1:8080")
print("\n保持本窗口不要关闭；关闭本窗口不会自动停掉后端，可用 stop_lab.py 清理。")
try:
    for p in procs:
        p.wait()
except KeyboardInterrupt:
    for p in procs:
        p.terminate()
