#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""inject_repair.py —— 给所有已生成页面挂上「🔧 高级 · 诊断与一键修复」(docs/repair.js)。

做一件事（幂等）：
  * 版本号自动取自 docs/repair.js 里的 `REPAIR_VERSION = '...'`，
    保证 `<script src="repair.js?v=<版本>">` 与文件内容永远同步；
  * 页面里已有的 repair.js 标签会被替换成新版本（不会重复插入）。

为什么需要它：页面是脚本生成的，重跑生成器会把手工加的标签冲掉。

用法：
  python3 scripts/inject_repair.py            # 就地注入全部页面
  python3 scripts/inject_repair.py --check    # 只报告，不改文件
"""
from __future__ import annotations

import argparse
import re
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
REPAIR = DOCS / "repair.js"
PAGES = ["index.html", "final.html", "lessons.html", "kaochang.html", "grammar.html", "yakuchu.html"]

TAG_RE = re.compile(r"\s*<script[^>]*src=\"repair\.js[^\"]*\"[^>]*>\s*</script>")


def version() -> str:
    m = re.search(r"REPAIR_VERSION\s*=\s*'([^']+)'", REPAIR.read_text(encoding="utf-8"))
    if not m:
        sys.exit("✗ docs/repair.js 里找不到 REPAIR_VERSION")
    return m.group(1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只报告，不写文件")
    a = ap.parse_args()

    v = version()
    tag = f'<script src="repair.js?v={v}" defer></script>'
    print(f"repair.js 版本 {v}")
    changed = 0
    for name in PAGES:
        p = DOCS / name
        if not p.exists():
            print(f"  {name:14s} ‍ 不存在，跳过")
            continue
        html = p.read_text(encoding="utf-8")
        had = bool(TAG_RE.search(html))
        new = TAG_RE.sub("", html)
        if "</body>" not in new:
            print(f"  {name:14s} ⚠ 没有 </body>，跳过")
            continue
        new = new.replace("</body>", f"{tag}\n</body>", 1)
        if new == html:
            print(f"  {name:14s} = 已是最新")
            continue
        changed += 1
        if a.check:
            print(f"  {name:14s} 会更新（{'替换旧标签' if had else '新增标签'}）")
        else:
            p.write_text(new, encoding="utf-8")
            print(f"  {name:14s} ✅ {'替换旧标签' if had else '新增标签'} · {len(html)}→{len(new)} B")
    if a.check:
        print(f"（--check：{changed} 个页面需要更新）")
    else:
        print(f"完成：{changed} 个页面已注入 repair.js?v={v}")


if __name__ == "__main__":
    main()
