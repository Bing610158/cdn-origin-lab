# -*- coding: utf-8 -*-
"""停止实验：结束监听 8000 / 8080 的 Python 进程。"""
import subprocess
import re

def listeners(port):
    out = subprocess.run(
        ["netstat", "-ano"], capture_output=True, text=True).stdout
    pids = set()
    for line in out.splitlines():
        if "LISTENING" in line and (":" + str(port)) in line:
            parts = line.split()
            pids.add(parts[-1])
    return pids

for port in (8000, 8080):
    for pid in listeners(port):
        print("结束端口 %s 上的进程 PID %s" % (port, pid))
        subprocess.run(["taskkill", "/PID", pid, "/F"],
                       capture_output=True)
print("清理完成。")
