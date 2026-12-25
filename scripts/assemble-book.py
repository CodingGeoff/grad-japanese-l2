#!/usr/bin/env python3
"""组装《期末日语满分全书》：front + 第一部（语法精讲）+ 第二部（日译中全句心路）"""
import pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from md_normalize import normalize

ROOT = pathlib.Path(__file__).resolve().parent.parent
EX = ROOT / "考试"
Y = EX / "_yaku"

front = (Y / "_front.md").read_text(encoding="utf-8")

g = (EX / "语法考点深度精讲_20000字.md").read_text(encoding="utf-8")
# 把第一篇的 H1 换成"第一部"封面标题，其引言块保留
g = re.sub(r"^# .*\n", "# 第一部 · 语法考点深度精讲\n", g, count=1)
# 第一部内部的章号前加"第一部"锚定说明
g = g.replace("## 目录", "## 第一部目录", 1)

y = (EX / "第二部_日译中全句心路.md").read_text(encoding="utf-8")

book = normalize(front + "\n" + g + "\n\n---\n\n" + y)
out = EX / "期末日语满分全书_语法+日译中.md"
out.write_text(book, encoding="utf-8")
han = len(re.findall(r"[\u4e00-\u9fff]", book))
cjk = len(re.findall(r"[\u4e00-\u9fff\u3040-\u30ff]", book))
print(f"-> {out}\n   汉字 {han} / 汉字+假名 {cjk} / 总字符 {len(book)} / 行 {book.count(chr(10))}")
