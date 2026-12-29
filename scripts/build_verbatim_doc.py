#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 06 音频时间轴，生成「对应老师逐字稿（校正版）」MD ＋ A4 PDF。

数据源：
  - scripts/_verbatim.json：从 12 份课堂转写＋复习音频转写抽取的老师逐字引文
    （由 scripts/extract_verbatim.py 生成，仅修正明显 ASR 口误）。
  - scripts/build_paced_pack.SEGMENTS：73 段考点分级清单（06 的段表）。
  - scripts/build_sprint_pack.SPEED：06 的等级→速度映射（A 1.50 / B 1.60 / C 1.80）。

每段按 06 音频中的起始时间 HH:MM:SS 排好，逐条收录原课时间码落在该段内的老师原话，
保留老师口吻与讲解顺序；不是考点摘要，也不是答案表。

用法:
  python3 scripts/extract_verbatim.py
  python3 scripts/build_verbatim_doc.py
"""
from __future__ import annotations
import json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_paced_pack as paced
import build_sprint_pack as sprint
import build_final_doc as finaldoc

ROOT = pathlib.Path(__file__).resolve().parent.parent
PACK = ROOT / "考试" / "考前36小时_听觉复习包"
CN = {1: '一', 2: '二', 3: '三', 4: '四', 5: '五', 6: '六', 7: '七', 8: '八', 9: '九', 10: '十', 11: '十一', 12: '十二'}


def hms(sec: float) -> str:
    s = int(round(sec))
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}"


def mm(sec: float) -> str:
    s = int(sec)
    return f"{s // 60}:{s % 60:02d}"


def lesson_name(key) -> str:
    return '复习课' if key == 'R' else f'第{CN[key]}次课'


def main():
    data = json.loads((ROOT / 'scripts' / '_verbatim.json').read_text(encoding='utf-8'))

    def quotes_for(key, part, s, e):
        if key == 'R':
            arr = data['R']
        else:
            v = data[str(key)]
            arr = v['1'] if isinstance(v, dict) else v
        # 稳定排序：按原课时间码，同时间内保持文档顺序
        picked = [(sec, txt) for sec, pp, txt in arr if pp == (part or 1) and s <= sec < e]
        picked.sort(key=lambda x: x[0])
        return picked

    # 1) 计算每段在 06 中的起始时间，并按课次分组
    groups = {}   # key -> list of dicts
    cum = 0.0
    for i, (key, part, s, e, lv, label) in enumerate(paced.SEGMENTS, 1):
        spd = sprint.SPEED[lv]
        start06 = cum
        cum += (e - s) / spd
        groups.setdefault(key, []).append(dict(
            idx=i, key=key, part=part, s=s, e=e, lv=lv, spd=spd,
            label=label, start06=start06, end06=cum,
            quotes=quotes_for(key, part, s, e),
        ))

    # 2) 组装 Markdown
    total_q = sum(len(seg['quotes']) for segs in groups.values() for seg in segs)
    md = []
    md.append("# 06 考点全速冲刺 · 对应老师逐字稿（校正版）")
    md.append("")
    md.append("> 对应音频：`06_考点全速冲刺_重点1.5x_次重点1.6x_基础1.8x.mp3`（"
              f"{hms(cum)}，A 重点 1.50× / B 次重点 1.60× / C 基础 1.80×，共 {len(paced.SEGMENTS)} 段）。")
    md.append("> 按 **06 音频时间轴顺序** 收录老师原话：每段标题给出 06 起始时间、课次、原课时间段、等级/速度与考点；"
              "正文逐条为老师讲解的逐字引文，`〔原课 MM:SS〕` 为该句在原课录音中的大致时间码，便于回查原声。")
    md.append("> 仅修正明显的 ASR 识别口误，保留老师口吻、举例与讲解顺序；**不是考点摘要或答案表**。"
              "由 `scripts/extract_verbatim.py` ＋ `scripts/build_verbatim_doc.py` 生成。")
    md.append("")
    md.append("## 课次导览")
    md.append("")
    md.append("| 课次 | 06 时间段 | 段数 | 逐字引文 |")
    md.append("|---|---|---:|---:|")
    for key in ['R'] + list(range(1, 13)):
        segs = groups.get(key, [])
        if not segs:
            continue
        nq = sum(len(seg['quotes']) for seg in segs)
        md.append(f"| {lesson_name(key)} | {hms(segs[0]['start06'])}–{hms(segs[-1]['end06'])} | {len(segs)} | {nq} |")
    md.append(f"| **合计** | 00:00:00–{hms(cum)} | {len(paced.SEGMENTS)} | {total_q} |")
    md.append("")

    for key in ['R'] + list(range(1, 13)):
        segs = groups.get(key, [])
        if not segs:
            continue
        md.append(f"## {lesson_name(key)}（06 {hms(segs[0]['start06'])}–{hms(segs[-1]['end06'])}）")
        md.append("")
        for seg in segs:
            name = lesson_name(key) + (f"-P{seg['part']}" if seg['part'] else '')
            lvtxt = f"{seg['lv']} {seg['spd']:.2f}×"
            md.append(f"### 〔06 {hms(seg['start06'])}〕{name} · 原课 {mm(seg['s'])}–{mm(seg['e'])} · {lvtxt}｜{seg['label']}")
            md.append("")
            for sec, txt in seg['quotes']:
                md.append(f"> 〔原课 {mm(sec)}〕{txt}")
                md.append("")
    md_path = PACK / '06_对应老师逐字稿_校正版.md'
    md_path.write_text("\n".join(md).rstrip() + "\n", encoding='utf-8')
    print("MD  ->", md_path, md_path.stat().st_size, "bytes,", total_q, "条逐字引文")

    # 3) 复用 build_final_doc 的 Markdown→HTML 与 A4 PDF 渲染
    body, toc = finaldoc.process(md_path)
    print("headings:", len(toc))
    # 逐字稿以长引文为主：让标题不与正文分离，但允许长引文自然跨页，
    # 避免 Chromium 因 blockquote 整块不可分页而把 h3 拉满整页。
    finaldoc.PRINT_CSS += """
h1, h2, h3 { break-inside: avoid; page-break-inside: avoid; }
h3 { break-after: avoid; page-break-after: avoid; }
blockquote { break-inside: auto; page-break-inside: auto; orphans: 2; widows: 2; }
p, blockquote { overflow-wrap: anywhere; }
"""
    pdf_path = PACK / '06_对应老师逐字稿_校正版.pdf'
    finaldoc.build_pdf(body, pdf_path, "06 考点全速冲刺 · 对应老师逐字稿（校正版）",
                       "06 考点全速冲刺 · 对应老师逐字稿（校正版）")


if __name__ == '__main__':
    main()
