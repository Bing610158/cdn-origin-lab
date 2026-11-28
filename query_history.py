# -*- coding: utf-8 -*-
"""
历史 DNS 查询小工具（模拟 SecurityTrails / ViewDNS 等第三方留存库）
用法：
    python query_history.py                # 列出全部历史记录
    python query_history.py lab.example    # 按域名过滤
它只读取本地 data/dns_history.py，用来练习“翻旧记录找源站 IP”。
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from data.dns_history import records  # noqa: E402


def main():
    keyword = sys.argv[1].lower() if len(sys.argv) > 1 else None
    header = ["date", "domain", "type", "value", "note"]
    rows = [r for r in records if not keyword or keyword in r[1].lower()]

    print("{:<12}{:<20}{:<7}{:<18}{}".format(*header))
    print("-" * 75)
    for r in rows:
        print("{:<12}{:<20}{:<7}{:<18}{}".format(*r))

    print("\n提示：对比“当前解析（CDN 地址）”和“历史旧记录”，旧记录里的 A 记录即源站 IP。")


if __name__ == "__main__":
    main()
