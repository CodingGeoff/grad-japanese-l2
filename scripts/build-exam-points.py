#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build-exam-points.py — 生成 docs/exam-points.js
把 prep 四图圈点勾画（A/B/C/D/E/F/G/H/J 全部标注）与押题卷题目映射成
可在课文阅读页里点击查看详情的标注数据。

数据源：
  1) 考试/期末押题卷_划线标注全覆盖版.md   —— prep 标注全量转录（原句/标注/考点）
  2) 期末押题卷/答案与考点详解.html        —— 覆盖对照表（去向）+ 补充题库 + 五段译文采分点
  3) 期末押题卷/正卷.html                 —— 正卷题干/选项/答案
  4) docs/lessons.js                      —— 8 篇课文（含注音与变位标注）
  5) docs/lessons.js examHanzi            —— 174 词考点（读音/陷阱/等级）

输出：docs/exam-points.js  (window.PLAN.examPts)
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "exam-points.js"

MAP = {"L01-R1": "1-1", "L01-R2": "1-2", "L01-R3": "1-3",
       "L02-R1": "2-1", "L02-R2": "2-2", "L02-R3": "2-3",
       "L03-R1": "3-1", "L03-R2": "3-2"}
LESSONS_ORDER = ["1-1", "1-2", "1-3", "2-1", "2-2", "2-3", "3-1", "3-2"]
GROUP_LESSONS = {"B": ["1-1"], "C": ["1-2"], "D": ["1-2", "1-3"],
                 "E": ["2-1"], "F": ["2-2", "2-3"], "G": ["3-1", "3-2"]}
GROUP_IMG = {"B": 1, "C": 1, "D": 2, "E": 2, "F": 3, "G": 3}

# ---------------------------------------------------------------- helpers
def strip_vf(h: str) -> str:
    h = re.sub(r'<i class="vf-chip">.*?</i>', "", h, flags=re.S)
    h = re.sub(r'<span class="vf-full">.*?</span>', "", h, flags=re.S)
    h = re.sub(r"<rt>.*?</rt>", "", h, flags=re.S)
    h = re.sub(r"<rp>.*?</rp>", "", h, flags=re.S)
    return re.sub(r"<[^>]+>", "", h)

def md_strip(t: str) -> str:
    return (t or "").replace("**", "").replace("`", "").strip()

def tags(t: str) -> str:
    return re.sub(r"<[^>]+>", "", t)

# ---------------------------------------------------------------- 1. lessons
lj = (ROOT / "docs" / "lessons.js").read_text(encoding="utf-8")
i = lj.find("window.PLAN.lessons = ")
LESSONS = json.loads(lj[i + 22: lj.find(";\n", i)])
TXT = {}
for l in LESSONS:
    TXT[MAP[l["id"]]] = [strip_vf(s) for s in l["sents"]]

i = lj.find("examHanzi = ")
HANZI = json.loads(lj[i + 12: lj.find("];", i) + 1])
HANZI_BY_KANJI = {}
for e in HANZI:
    HANZI_BY_KANJI.setdefault(e.get("kanji", ""), e)

# ---------------------------------------------------------------- 2. md 标注转录
md = (ROOT / "考试" / "期末押题卷_划线标注全覆盖版.md").read_text(encoding="utf-8")
MD = {}

def parse_md_tables():
    for m in re.finditer(r"^### ([A-J])\. .*?$", md, re.M):
        grp = m.group(1)
        block = md[m.end():]
        ends = [x for x in [block.find("\n### "), block.find("\n## ")] if x >= 0]
        if ends:
            block = block[: min(ends)]
        for line in block.splitlines():
            line = line.strip()
            if not line.startswith("|") or re.match(r"^\|[\s:|-]+\|$", line):
                continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            if not re.fullmatch(r"[A-J]\d+", cells[0] or ""):
                continue
            MD[cells[0]] = {"cells": cells}

parse_md_tables()

# ---------------------------------------------------------------- 3. 答案卷
ans_html = (ROOT.parent / "期末押题卷" / "答案与考点详解.html").read_text(encoding="utf-8")

COV = {}
for m in re.finditer(
    r'<tr><td class="c">([A-J]\d+)</td><td>(.*?)</td><td>(.*?)</td></tr>',
    ans_html, re.S):
    COV[m.group(1)] = {"content": tags(m.group(2)).strip(),
                       "dest": tags(m.group(3)).strip()}

SUP = {}
for sec, key in [("补充一", "Q1"), ("补充二", "Q2"), ("补充三", "Q3"), ("补充四", "Q4")]:
    j = ans_html.find(sec)
    if j < 0:
        continue
    blk = ans_html[j: j + 12000]
    for n, li in enumerate(re.findall(r"<li>(.*?)</li>", blk, re.S), 1):
        if "→" not in li:
            continue
        stem, _, a = li.rpartition("→")
        SUP[f"{key}-{n}"] = {"stem": tags(stem).strip(), "ans": tags(a).strip()}

SEG_ANS = {}
for m in re.finditer(
    r'<h4>第 (\d) 段（(.*?)）</h4>\s*<p class="jp"[^>]*>(.*?)</p>\s*'
    r'<p><b>参考译文：</b>(.*?)</p>(.*?)</table>', ans_html, re.S):
    n = int(m.group(1))
    pts = [tags(a).strip() + "＝" + tags(b).strip()
           for a, b in re.findall(
               r'<tr><td class="c">(.*?)</td><td>(.*?)</td></tr>', m.group(5), re.S)]
    SEG_ANS[n] = {"src": tags(m.group(2)).strip(), "jp": tags(m.group(3)).strip(),
                  "cn": tags(m.group(4)).strip(), "pts": pts}

# ---------------------------------------------------------------- 4. 正卷
zheng = (ROOT.parent / "期末押题卷" / "正卷.html").read_text(encoding="utf-8")

def parse_ol(idx):
    ols = re.findall(r'<ol class="items">(.*?)</ol>', zheng, re.S)
    items = []
    for li in re.findall(r"<li>(.*?)</li>", ols[idx], re.S):
        m = re.search(r'<span class="opts">((?:<span>.*?</span>)+)</span>', li, re.S)
        opts = [tags(o).strip() for o in re.findall(r"<span>(.*?)</span>", m.group(1))] if m else []
        stem = re.sub(r'<span class="opts">.*$', "", li, flags=re.S)
        items.append({"stem": tags(stem).strip(), "opts": opts})
    return items

Q1, Q2, Q3, Q4, Q6 = (parse_ol(k) for k in range(5))
KEY = {"1": ["B", "D", "A", "D", "C"], "2": ["A", "B", "C", "D", "A"],
       "3": ["A", "A", "B", "B", "A", "B", "C", "D", "C", "C",
             "B", "A", "D", "A", "D", "D", "D", "B", "C", "C"],
       "6": ["A", "B", "C", "B", "C"]}
JA4 = ["昨日、人民大会堂において盛大な歓迎パーティーが開かれた。",
       "この計画には検討すべきところがある。",
       "停電したのは、設備が故障したためです。",
       "肺炎は風邪から来ることが多い。",
       "手続きは簡単なので、10分間待てばすむ。",
       "あまり時間がないから、急いでほしい。"]

Q = {}
for n, it in enumerate(Q1, 1):
    Q[f"一-{n}"] = {"stem": it["stem"], "opts": it["opts"], "ans": KEY["1"][n - 1]}
for n, it in enumerate(Q2, 1):
    Q[f"二-{n}"] = {"stem": it["stem"], "opts": it["opts"], "ans": KEY["2"][n - 1]}
for n, it in enumerate(Q3, 1):
    Q[f"三-{n}"] = {"stem": it["stem"], "opts": it["opts"], "ans": KEY["3"][n - 1]}
for n, it in enumerate(Q4, 1):
    Q[f"四-{n}"] = {"stem": it["stem"], "opts": [], "ans": JA4[n - 1]}
for n, it in enumerate(Q6, 1):
    Q[f"六-{n}"] = {"stem": it["stem"], "opts": it["opts"], "ans": KEY["6"][n - 1]}

SEGS = []
for m in re.finditer(
    r'<div class="seg"><span class="segno">(.*?)</span><span class="src">(.*?)</span>\s*'
    r'<div class="passage">(.*?)</div>', zheng, re.S):
    SEGS.append({"lbl": tags(m.group(1)).strip(), "src": tags(m.group(2)).strip(),
                 "jp": tags(m.group(3)).strip()})
for n, s in enumerate(SEGS, 1):
    Q[f"五-{n}"] = {"stem": f"{s['lbl']}（{s['src']}）", "opts": [],
                    "ans": (SEG_ANS.get(n) or {}).get("cn", "")}

# ---------------------------------------------------------------- 5. 锚点
def resolve(cands, prefer=None):
    for ph in cands:
        if not ph or len(ph) < 2:
            continue
        for les in list(prefer or []) + [k for k in LESSONS_ORDER if k not in (prefer or [])]:
            for j, t in enumerate(TXT.get(les, [])):
                if ph in t:
                    return les, j, ph
    for ph in cands:                      # 前缀裁剪兜底
        p = ph
        while len(p) > 2:
            p = p[:-1]
            for les in list(prefer or LESSONS_ORDER):
                for j, t in enumerate(TXT.get(les, [])):
                    if p in t:
                        return les, j, p
    return None, None, None

def bold_parts(s):
    s = re.sub(r"→.*", "", s)
    parts = re.findall(r"\*\*(.+?)\*\*", s) or [md_strip(s)]
    out = []
    for p in parts:
        p = p.replace("「", "").replace("」", "").replace("×", "").replace("△", "")
        p = re.sub(r"[（(].*?[)）]", "", p)
        p = re.sub(r"[／/].*$", "", p).strip("、 ")
        if len(p) >= 2:
            out.append(p)
    return out

# 手工锚点（自动匹配失败或需消歧）：id -> (候选, 优先课文)
MANUAL = {
    "A3":  (["満ち"], ["1-1"]),   "A7":  (["悩ん"], ["1-1"]),
    "A9":  (["防い"], ["2-1"]),   "A12": (["遮っ"], ["2-1"]),
    "A15": (["焦げる", "こげ"], ["2-1"]), "A16": (["肌色"], ["2-2", "2-1"]),
    "A19": (["嫌われ"], ["3-1"]), "A20": (["憎まれ"], ["3-1"]),
    "A21": (["組ん"], ["3-1"]),  "A23": (["改めて"], ["1-2", "1-1"]),
    "B3":  (["進んだり"], ["1-1"]), "B7": (["変え", "変えましょう"], ["1-1"]),
    "C2":  (["友達になって"], ["1-2"]),
    "D8":  (["留学できたら"], ["1-3"]), "D11": (["仕送り"], ["1-3"]),
    "E4":  (["強められて見える"], ["2-1"]), "E6": (["のに役立つ"], ["2-1"]),
    "F1":  (["使い分ける"], ["2-2"]), "F4": (["組み合わせ"], ["2-2"]),
    "G1":  (["見せる"], ["3-1"]),  "G3":  (["習慣がついた"], ["3-1"]),
    "G5":  (["思うまい"], ["3-1"]), "G8":  (["お役に立つ"], ["3-1"]),
    "G10": (["人目につ"], ["3-2"]), "G11": (["近く見え", "遠く見える"], ["2-2"]),
    "H2":  (["学ぶべき"], ["1-2"]), "H3": (["ためです"], ["2-1"]),
    "H5":  (["利用すれば"], ["2-2"]), "H6": (["始まってほしい"], ["1-2"]),
    "A25": (["手前の方へ"], ["2-2"]),
}
# 精确定位（lesson, sent, anchor）
EXACT = {"H1": ("1-1", 17, "において")}
# 明确不做文字锚点（清单可见、课文不标）
NO_ANCHOR = {"C1", "D10", "E2", "F3", "G9", "H4", "A24", "A26"}
NOTE_IDS = {"A24", "A25", "A26"}

SEG_RANGES = {
    1: ("1-1", "年齢を重ねた今", 4),
    2: ("1-2", "暇な時には故郷", 3),
    3: ("2-2", "ところで、みなさんは、夜空", 3),
    4: ("2-3", "ところが、信号機", 5),
    5: ("3-1", "私はマンガ家なので", 2),
}
# 段首文本 → 句号索引（用 lessons.js 的句子纯文本定位）
_LI = lj.find("window.PLAN.lessons = ")
_LESSONS_ARR, _ = json.JSONDecoder().raw_decode(lj, _LI + len("window.PLAN.lessons = "))


def _plain(h):
    h = re.sub(r'<i class="vf-chip">.*?</i>', "", h, flags=re.S)
    h = re.sub(r'<span class="vf-full">.*?</span>', "", h, flags=re.S)
    h = re.sub(r"<rt>.*?</rt>", "", h, flags=re.S)
    return re.sub(r"<[^>]+>", "", h)


_LIDS = ["1-1", "1-2", "1-3", "2-1", "2-2", "2-3", "3-1", "3-2"]
_SEG_PLAIN = {lid: [_plain(s) for s in arr["sents"]]
              for lid, arr in zip(_LIDS, _LESSONS_ARR)}
SEG_RANGES = {k: (v[0],
                  next((i for i, s in enumerate(_SEG_PLAIN[v[0]]) if v[1] in s), None),
                  v[2])
              for k, v in SEG_RANGES.items()}

# ---------------------------------------------------------------- 6. 组装
ITEMS = []

def qrefs(dest):
    out, seen = [], set()
    for a, b in re.findall(r"(?:正卷)?([一二三四五六])-(\d+)", dest):
        key = f"{a}-{b}"
        if key in Q and key not in seen:
            seen.add(key)
            q = dict(Q[key]); q["q"] = "正卷" + key
            out.append(q)
    for k in sorted(set(re.findall(r"补充(Q\d+-\d+)", dest))):
        if k in SUP:
            q = dict(SUP[k]); q["q"] = "补充" + k[1:]
            out.append(q)
    return out

def level_of(dest):
    if "正卷" in dest or re.search(r"[一二三四五六]-\d", dest):
        return "★"
    if "补充" in dest:
        return "◎"
    return "△"

def get_md(aid):
    return MD.get(aid, {"cells": [aid, "", "", "", ""]})

def base_item(aid, kind, img=None, extra=None):
    cells = get_md(aid)["cells"]
    cov = COV.get(aid) or {"content": md_strip(cells[1] if len(cells) > 1 else ""),
                           "dest": ""}
    dest = cov["dest"]
    it = {
        "id": aid, "kind": kind, "lesson": None, "sent": None, "anchor": None,
        "title": cov["content"][:44], "mark": "", "point": "",
        "content": cov["content"], "dest": dest,
        "src": f"prep 图{img} {aid}" if img else "prep",
        "exam": qrefs(dest), "lv": level_of(dest), "orig": "",
    }
    if extra:
        it.update(extra)
    return it

# --- A 组
a_ids = sorted({k for k in MD if k[0] == "A"} | {k for k in COV if k[0] == "A"},
               key=lambda x: int(x[1:]))
for aid in a_ids:
    cells = get_md(aid)["cells"]
    it = base_item(aid, "note" if aid in NOTE_IDS else "word", img=1)
    kanji = md_strip(cells[1] if len(cells) > 1 else "").split("／")[0].split(" ")[0]
    reading = md_strip(cells[2] if len(cells) > 2 else "").split("／")[0]
    it["mark"] = md_strip(cells[3] if len(cells) > 3 else "")
    it["point"] = md_strip(cells[4] if len(cells) > 4 else "")
    it["orig"] = f"{kanji} {reading}".strip()
    it["title"] = it["content"] or it["orig"]
    hint = re.findall(r"(\d-\d)", (cells[4] if len(cells) > 4 else ""))
    cands, pref = ([kanji, reading, kanji[:2]] if len(kanji) >= 2 else [reading], hint)
    if aid in MANUAL:
        cands, pref = MANUAL[aid]
    if aid not in NO_ANCHOR:
        it["lesson"], it["sent"], it["anchor"] = resolve(cands, pref)
    hz = HANZI_BY_KANJI.get(kanji, {})
    it["reading"] = hz.get("reading", reading)
    it["trap"] = hz.get("trap", "")
    ITEMS.append(it)

# --- B/C/D/E/F/G 组
for grp in "BCDEFG":
    ids = sorted({k for k in MD if k[0] == grp} | {k for k in COV if k[0] == grp},
                 key=lambda x: int(x[1:]))
    for aid in ids:
        cells = get_md(aid)["cells"]
        it = base_item(aid, "grammar", img=GROUP_IMG[grp])
        it["mark"] = md_strip(cells[3] if len(cells) > 3 else "")
        it["point"] = md_strip(cells[4] if len(cells) > 4 else "") if len(cells) > 4 else ""
        it["orig"] = md_strip(cells[1] if len(cells) > 1 else "")
        cands = bold_parts(cells[1] if len(cells) > 1 else "")
        pref = GROUP_LESSONS[grp]
        if aid in MANUAL:
            cands, pref = MANUAL[aid]
        if aid not in NO_ANCHOR:
            it["lesson"], it["sent"], it["anchor"] = resolve(cands, pref)
        ITEMS.append(it)

# --- H 组（中译日）
H_ANS = dict(zip([f"H{n}" for n in range(1, 7)], JA4))
h_ids = sorted({k for k in MD if k[0] == "H"} | {k for k in COV if k[0] == "H"},
               key=lambda x: int(x[1:]))
for aid in h_ids:
    cells = get_md(aid)["cells"]
    it = base_item(aid, "trans", img=3)
    it["mark"] = "中译日提示"
    it["orig"] = md_strip(cells[2] if len(cells) > 2 else "")
    it["answer"] = H_ANS.get(aid, "")
    if aid in EXACT:
        it["lesson"], it["sent"], it["anchor"] = EXACT[aid]
    elif aid in MANUAL:
        cands, pref = MANUAL[aid]
        it["lesson"], it["sent"], it["anchor"] = resolve(cands, pref)
    ITEMS.append(it)

# --- J 组（日译中页码 + 考务）
j_ids = sorted({k for k in MD if k[0] == "J"} | {k for k in COV if k[0] == "J"},
               key=lambda x: int(x[1:]))
for aid in j_ids:
    cells = get_md(aid)["cells"]
    it = base_item(aid, "seg", img=4)
    it["mark"] = md_strip(cells[2] if len(cells) > 2 else "")
    it["point"] = md_strip(cells[3] if len(cells) > 3 else "") if len(cells) > 3 else ""
    it["orig"] = md_strip(cells[1] if len(cells) > 1 else "")
    m = re.search(r"五-(\d)", it["dest"])
    if m and int(m.group(1)) in SEG_RANGES:
        base, first, cnt = SEG_RANGES[int(m.group(1))]
        if first is None:
            it["kind"] = "duty"
        else:
            it["kind"] = "seg"
            it["lesson"], it["sent"], it["rng"] = base, first, cnt
            it["segNo"] = int(m.group(1))
            sa = SEG_ANS.get(it["segNo"])
            if sa:
                it["jp"], it["cn"], it["pts"] = sa["jp"], sa["cn"], sa["pts"]
    else:
        it["kind"] = "duty"
    ITEMS.append(it)

# --- 例题
EX_ANS = {"1": "D きょうそう", "2": "C 稼", "3": "B のに",
          "4": "遅刻したのは渋滞のためです。"}
for m in re.finditer(r"<div>例 (\d)（第(.{1,2})题）：(.*?)</div>", zheng):
    no, sub, body = m.group(1), m.group(2), tags(m.group(3)).strip()
    cands = {"1": (["競争力"], ["1-1"]), "2": (["稼がなければならない", "稼"], ["1-3"]),
             "3": (["保つのに役立つ"], ["2-1"]), "4": ([], [])}[no]
    les, sn, anc = resolve(*cands) if cands[0] else (None, None, None)
    ITEMS.append({
        "id": f"例{no}", "kind": "ex", "lesson": les, "sent": sn, "anchor": anc,
        "title": f"例{no}（第{sub}题 · 官方原题）", "mark": "官方例题",
        "point": "官方卷面原题，熟悉命题风格后再答题", "content": body[:70],
        "dest": "例题", "src": "官方卷面", "lv": "★", "orig": body,
        "exam": [{"q": f"例{no}", "stem": body, "opts": [], "ans": EX_ANS[no]}],
        "answer": EX_ANS[no],
    })

# --- 课外（五-6 / 六）
ITEMS.append({
    "id": "五-6", "kind": "ext", "lesson": None, "sent": None, "anchor": None,
    "title": "第五题 · 第 6 段（课外日译中）", "mark": "自编课外段",
    "point": "都会の電車の読書段（新写 4 句）。老师 J 组只标了 5 处课文，第 6 段按官方 6 段结构补课外。",
    "content": "译文与采分点见答案卷「五、逐段参考译文与采分点」",
    "dest": "正卷五-6", "src": "本卷自编", "lv": "★", "orig": "",
    "exam": qrefs("正卷五-6"),
})
ITEMS.append({
    "id": "六", "kind": "ext", "lesson": None, "sent": None, "anchor": None,
    "title": "第六题 · 読解（课外 N3 · 5 题×2 分）", "mark": "自编读解",
    "point": "「読書の記録」新写文章；避开《全考点解读》§6.1《レシピ》与《散歩》。",
    "content": "答案 1.A　2.B　3.C　4.B　5.C", "dest": "正卷六",
    "src": "本卷自编", "lv": "★", "orig": "",
    "exam": [dict(Q[f"六-{n}"], q=f"正卷六-{n}") for n in range(1, 6)],
})

# ---------------------------------------------------------------- 7. 输出
anchored = [it["id"] for it in ITEMS if it.get("anchor") and it.get("lesson")]
no_anchor = [it["id"] for it in ITEMS if not (it.get("anchor") and it.get("lesson"))]
seg_cnt = sum(1 for it in ITEMS if it.get("rng"))
exam_cnt = sum(len(it.get("exam", [])) for it in ITEMS)

payload = {"generated": "2026-12-25", "items": ITEMS}
OUT.write_text(
    "/* 自动生成：scripts/build-exam-points.py —— prep 圈点勾画 → 课文标注数据 */\n"
    "window.PLAN = window.PLAN || {};\n"
    "window.PLAN.examPts = " + json.dumps(payload, ensure_ascii=False, indent=1) + ";\n",
    encoding="utf-8")

print(f"✓ {OUT.relative_to(ROOT)}  ({OUT.stat().st_size // 1024} KB)")
print(f"  条目 {len(ITEMS)} ｜ 文字锚点 {len(anchored)} ｜ 段落标注 {seg_cnt} ｜ 关联题目 {exam_cnt}")
print(f"  无锚点（仅清单）: {', '.join(no_anchor)}")
