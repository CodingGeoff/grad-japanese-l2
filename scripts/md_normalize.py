#!/usr/bin/env python3
"""Markdown 排版规范化：给表格/列表/引用/标题补空行，避免 python-markdown 把
紧贴段落的表格或列表当成普通文字（渲染成 "| a | b |" 或 "- xxx" 的裸文本）。
"""
import re

ITEM = re.compile(r"^\s*(?:[-*+]\s|\d+\.\s)")


def kind(line: str) -> str:
    s = line.strip()
    if not s:
        return "blank"
    if s.startswith("|"):
        return "table"
    if ITEM.match(line):
        return "list"
    if s.startswith(">"):
        return "quote"
    if s.startswith("#"):
        return "head"
    return "para"


def normalize(text: str) -> str:
    out = []
    prev = "blank"
    for line in text.split("\n"):
        k = kind(line)
        if k in ("table", "list", "quote", "head") and prev not in ("blank", k):
            # 列表项紧跟列表项、表格行紧跟表格行、引用行紧跟引用行 → 不插空行
            if not (k == "list" and prev == "list"):
                out.append("")
        out.append(line)
        prev = k
    # 合并多余空行
    res = re.sub(r"\n{3,}", "\n\n", "\n".join(out))
    return res


if __name__ == "__main__":
    import sys, pathlib
    for arg in sys.argv[1:]:
        p = pathlib.Path(arg)
        p.write_text(normalize(p.read_text(encoding="utf-8")), encoding="utf-8")
        print("normalized", p)
