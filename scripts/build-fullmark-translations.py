#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build-fullmark-translations.py —— 把《标准满分日译中译文》的 195 句逐句译文
导出成网页可直接用的数据文件 docs/fullmark-translations.js

来源：考试/标准满分日译中译文_纯中文.md 的「## 二、8 篇课文＋课外段 逐句满分译文（195 句）」
产出：docs/fullmark-translations.js
      window.PLAN.fullmark = {
        "1-1": ["…24 句…"], "1-2": […], … "3-2": […],
        "EXTRA": ["…课外段 4 句…"],
        "_meta": {"generated": "...", "source": "...", "total": 195}
      }

键用课文编号（1-1 … 3-2），与「考点标注」「课文全文」两栏目的 lesson.lesson 字段一致；
句子下标从 0 开始，对应 LESSONS[k].sents[i]。

校验（不过就报错退出，宁可不生成也不生成错位的译文）：
  * 每一篇的句数与 docs/lessons.js 里 LESSONS 的 count 必须一致；
  * 每篇内部编号必须从 1 连续到 N。

用法：python3 scripts/build-fullmark-translations.py [--check]
"""
from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "考试" / "标准满分日译中译文_纯中文.md"
OUT = ROOT / "docs" / "fullmark-translations.js"
LESSONS_JS = ROOT / "docs" / "lessons.js"

LABEL_TO_ID = {
    "1-1": "L01-R1", "1-2": "L01-R2", "1-3": "L01-R3",
    "2-1": "L02-R1", "2-2": "L02-R2", "2-3": "L02-R3",
    "3-1": "L03-R1", "3-2": "L03-R2",
}


def lesson_counts() -> dict[str, int]:
    s = LESSONS_JS.read_text(encoding="utf-8")
    return {m.group(1): int(m.group(2)) for m in re.finditer(r'"id": "(L0\d-R\d)"[^}]*?"count": (\d+)', s)}


def parse() -> dict[str, list[str]]:
    md = SRC.read_text(encoding="utf-8")
    if "## 二、" not in md:
        sys.exit("✗ 找不到「## 二、…逐句满分译文」小节")
    sec = md.split("## 二、", 1)[1]
    data: dict[str, list[str]] = {}
    cur = None
    for raw in sec.splitlines():
        line = raw.strip()
        m = re.match(r"###\s*([0-9]-[0-9]|课外段)\b", line)
        if m:
            cur = "EXTRA" if m.group(1) == "课外段" else m.group(1)
            data[cur] = []
            continue
        if line.startswith("## "):      # 下一节，停
            break
        m2 = re.match(r"^(\d+)\.\s*(.+)$", line)
        if m2 and cur:
            n, txt = int(m2.group(1)), m2.group(2).strip()
            if n != len(data[cur]) + 1:
                sys.exit(f"✗ {cur} 第 {n} 句编号不连续（应为 {len(data[cur]) + 1}）")
            data[cur].append(txt)
    return data


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只校验，不写文件")
    a = ap.parse_args()

    data = parse()
    counts = lesson_counts()

    problems = []
    for label, lid in LABEL_TO_ID.items():
        got = len(data.get(label, []))
        want = counts.get(lid)
        if want is None:
            problems.append(f"{label}({lid}) 在 lessons.js 里找不到 count")
        elif got != want:
            problems.append(f"{label}({lid}) 译文 {got} 句 ≠ 课文 {want} 行")
    total = sum(len(v) for v in data.values())
    if total != 195:
        problems.append(f"总句数 {total} ≠ 195")
    if problems:
        print("✗ 校验不通过：\n  " + "\n  ".join(problems))
        sys.exit(1)

    payload = {label: data[label] for label in LABEL_TO_ID}
    payload["EXTRA"] = data.get("EXTRA", [])
    payload["_meta"] = {
        "generated": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "source": "考试/标准满分日译中译文_纯中文.md",
        "total": total,
        "note": "标准满分日译中译文（书面满分标准，非老师口语译文）；按课文编号 + 句序索引，下标从 0 开始。",
    }

    js = ("/* 自动生成：scripts/build-fullmark-translations.py —— 请勿手改 */\n"
          "window.PLAN = window.PLAN || {};\n"
          "window.PLAN.fullmark = "
          + json.dumps(payload, ensure_ascii=False, indent=1)
          + ";\n")
    if a.check:
        print(f"✓ 校验通过：8 篇 + 课外段，共 {total} 句（{', '.join(f'{k}:{len(v)}' for k, v in payload.items() if k != '_meta')}）")
        return
    OUT.write_text(js, encoding="utf-8")
    print(f"-> {OUT} {len(js)} B；8 篇 + 课外段共 {total} 句")


if __name__ == "__main__":
    main()
