#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把《日译中心路_老师点名五段_两万字.md》预渲染成 docs/yakuchu.html
—— 单文件、零外部依赖（GitHub Pages / 沙箱预览都能用），包含：
  ① 全文 15 章 83 节（一个字都不删）② 智能搜索（加权评分＋片段高亮＋键盘操作）
  ③ 21 句盲译闪卡（Leitner 间隔重复）④ 61 题智能测验（自动生成干扰项＋弱点诊断）
  ⑤ 今日计划算法（按考前天数与掌握度动态排序）⑥ 遮译文自测模式 ⑦ 阅读进度＋掌握勾选
  ⑧ 跨页深链到 grammar.html?q=（语法延伸）
"""
import json, re, pathlib, html
import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "考试" / "日译中心路_老师点名五段_两万字.md"
OUT = ROOT / "docs" / "yakuchu.html"
EXAM = "2026-12-31T14:30:00+09:00"

md_text = SRC.read_text(encoding="utf-8")
md = markdown.Markdown(
    extensions=["tables", "fenced_code", "sane_lists", "attr_list", "md_in_html", "toc"],
    extension_configs={"toc": {"toc_depth": "2-3", "permalink": False}},
)
body = md.convert(md_text)
body = re.sub(r'id="(\d+)"', r'id="s\1"', body)
toc_items = md.toc_tokens

def _fix(toks):
    for t in toks:
        if re.fullmatch(r"\d+", t["id"]):
            t["id"] = "s" + t["id"]
        _fix(t.get("children") or [])
_fix(toc_items)

# ---------------------------------------------------------------- 章 / 节索引
chapters, sections = [], []
cur_ch = None
_flat = []
def _flat_add(toks):
    for t in toks:
        _flat.append(t)
        _flat_add(t.get("children") or [])
_flat_add(toc_items)
for t in _flat:
    if t["level"] == 2:
        cur_ch = {"id": t["id"], "t": t["name"], "secs": []}
        chapters.append(cur_ch)
    elif t["level"] == 3:
        s = {"id": t["id"], "t": t["name"], "ch": chapters[-1]["id"] if chapters else ""}
        sections.append(s)
        if chapters:
            chapters[-1]["secs"].append(s)

# 全文检索块（按 h1/h2/h3 切）
IDX = []
_cur_ch = ""
for part in re.split(r'(?=<h[123] )', body):
    m = re.match(r'<h([123]) id="([^"]+)"[^>]*>(.*?)</h\1>', part, re.S)
    if not m:
        if IDX:
            IDX[-1]["text"] += " " + re.sub(r"<[^>]+>", " ", part)
        continue
    lvl, hid = int(m.group(1)), m.group(2)
    title = re.sub(r"<[^>]+>", "", m.group(3))
    if lvl == 2:
        _cur_ch = hid
    IDX.append({"id": hid, "t": title.strip(), "lvl": lvl, "ch": _cur_ch,
                "text": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", part)).strip()})
for c in IDX:
    c["text"] = c["text"][:1200]

# ---------------------------------------------------------------- 句级心路（闪卡）
def strip_md(s):
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"`(.+?)`", r"\1", s)
    return s.strip()

sent_pat = re.compile(r"^### (\d+\.\d+) 第 (\d+) 句[｜|](.+)$", re.M)
marks = list(sent_pat.finditer(md_text))
CARDS = []
ch_of_sec = {}
tmp_ch = ""
for line in md_text.split("\n"):
    m = re.match(r"^## (第 (\d+) 章)", line)
    if m:
        tmp_ch = m.group(1)
    m2 = re.match(r"^### (\d+\.\d+) ", line)
    if m2:
        ch_of_sec[m2.group(1)] = tmp_ch

for i, m in enumerate(marks):
    sec_no, sent_no, title = m.group(1), m.group(2), strip_md(m.group(3))
    blk = md_text[m.end(): marks[i + 1].start() if i + 1 < len(marks) else len(md_text)]
    jp = ""
    for ln in blk.split("\n"):
        if ln.startswith("> "):
            jp = strip_md(ln[2:])
            break
    best, tip = "", ""
    for ln in blk.split("\n"):
        if re.match(r"^\|\s*\**满分\**\s*\|", ln):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if len(cells) >= 2:
                best = strip_md(cells[1])
                break
    mtip = re.search(r"^\*\*口诀\*\*[：:]\s*(.+)$", blk, re.M)
    if mtip:
        tip = strip_md(mtip.group(1))
    ded = re.search(r"^\*\*扣分点\*\*\s*$", blk, re.M)
    first_ded = ""
    if ded:
        tail = blk[ded.end():]
        md1 = re.search(r"^1\.\s*(.+)$", tail, re.M)
        if md1:
            first_ded = strip_md(md1.group(1))
    sec_id = next((s["id"] for s in sections if s["t"].startswith(sec_no + " ")), "")
    CARDS.append({"k": f"S{len(CARDS)+1}", "sec": sec_no, "n": int(sent_no), "title": title,
                  "jp": jp, "cn": best, "tip": tip, "ded": first_ded,
                  "ch": ch_of_sec.get(sec_no, ""), "id": sec_id})

# ---------------------------------------------------------------- 题库（自动生成）
def rows_of(heading_kw):
    """取出某个 h3 小节下的全部表格行（cells list）"""
    out, grab, hdr = [], False, []
    for ln in md_text.split("\n"):
        if ln.startswith("### "):
            grab = heading_kw in ln
            hdr = []
            continue
        if grab and ln.startswith("|"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if set("".join(cells)) <= set(":- ") or all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                continue
            if not hdr:
                hdr = cells
                continue
            out.append(cells)
    return out

SEC_TAG = {"10.1": "五-1", "10.2": "五-2", "10.3": "五-3", "10.4": "五-4", "10.5": "五-5"}
wrong_rows = []
for sec, tag in SEC_TAG.items():
    for r in rows_of(sec + " "):
        if len(r) >= 5 and r[1] and r[2] and r[3]:
            wrong_rows.append({"k": f"A{len(wrong_rows)+1}", "tag": tag, "jp": strip_md(r[1]),
                               "bad": strip_md(r[2]), "good": strip_md(r[3]), "why": strip_md(r[4])})

QUIZ = []
import random
random.seed(20261231)
bad_pool = list({r["bad"] for r in wrong_rows})
for i, r in enumerate(wrong_rows):
    pool = [b for b in bad_pool if b != r["bad"] and len(b) <= 30]
    dis = random.sample(pool, min(2, len(pool)))
    opts = [r["good"]] + [r["bad"]] + dis
    order = list(range(len(opts)))
    random.shuffle(order)
    QUIZ.append({"k": r["k"], "tag": r["tag"], "kind": "错译排雷", "stem": r["jp"],
                 "opts": [opts[j] for j in order], "a": order.index(0),
                 "exp": "❌ 典型错译：" + r["bad"] + "　｜　✅ " + r["good"] + "　｜　为什么：" + r["why"]})

# 高危词（8.2）
hi_rows = rows_of("8.2 ")
for r in hi_rows:
    if len(r) >= 4 and r[0] and r[1]:
        word, good, bad, seg = strip_md(r[0]), strip_md(r[1]), strip_md(r[2]), strip_md(r[3])
        others = [strip_md(x[2]) for x in hi_rows if strip_md(x[2]) != bad and len(strip_md(x[2])) <= 24]
        dis = random.sample(others, min(2, len(others)))
        opts = [good, bad] + dis
        order = list(range(len(opts)))
        random.shuffle(order)
        QUIZ.append({"k": f"B{len(QUIZ)+1}", "tag": seg.split("／")[0] or "词", "kind": "高危词",
                     "stem": "「" + word + "」最恰当的中文是？",
                     "opts": [opts[j] for j in order], "a": order.index(0),
                     "exp": "常见错译：" + bad + "　→　正确：" + good + "（出现段：" + seg + "）"})

# 一词多面孔（8.3）
face_rows = rows_of("8.3 ")
for r in face_rows:
    if len(r) < 4 or not r[0]:
        continue
    word = strip_md(r[0])
    faces = [strip_md(x) for x in r[1:] if strip_md(x) and strip_md(x) != "—"]
    if len(faces) < 2:
        continue
    ex = re.search(r"（(.+?)）", faces[0])
    exj = ex.group(1) if ex else ""
    labels = [re.sub(r"（.+?）", "", f) for f in faces]
    opts = list(dict.fromkeys(labels))
    if len(opts) < 2:
        continue
    order = list(range(len(opts)))
    random.shuffle(order)
    correct = labels[0]
    QUIZ.append({"k": f"C{len(QUIZ)+1}", "tag": word, "kind": "一词多面孔",
                 "stem": "「" + word + "」在「" + (exj or faces[0]) + "」里是什么意思？",
                 "opts": [opts[j] for j in order], "a": [opts[j] for j in order].index(correct),
                 "exp": "三张面孔：" + "　／　".join(faces)})

# 第 7 章（课外段）为精简版：从 7.1 原文 + 7.2 的「译文：」抽卡片
m71 = re.search(r"^### 7\.1.*?\n\n(> .+)$", md_text, re.M)
m72 = re.search(r"^### 7\.2[\s\S]*?(?=^### 7\.3)", md_text, re.M)
if m71 and m72:
    src72 = m72.group(0)
    jps = [x.strip() + "。" for x in m71.group(1)[2:].split("。") if x.strip()]
    sec7 = next((s_["id"] for s_ in sections if s_["t"].startswith("7.2 ")), "")
    parts = re.split(r"^\*\*第 (\d+) 句\*\*", src72, flags=re.M)
    for i in range(1, len(parts), 2):
        n = int(parts[i]); blk = parts[i + 1]
        cn = re.search(r"^- 译文：(.+)$", blk, re.M)
        kd = re.search(r"^- 关键决策：(.+)$", blk, re.M)
        cut = re.search(r"^- 切块：(.+)$", blk, re.M)
        CARDS.append({"k": "", "sec": "7.2", "n": n, "title": "课外段 都会の電車",
                      "jp": jps[n - 1] if n - 1 < len(jps) else "",
                      "cn": strip_md(cn.group(1)) if cn else "",
                      "tip": strip_md(cut.group(1)) if cut else "",
                      "ded": strip_md(kd.group(1))[:140] if kd else "",
                      "ch": "第 7 章", "id": sec7})
    CARDS.sort(key=lambda c: (int(c["sec"].split(".")[0]), c["n"]))
    for i, c in enumerate(CARDS):
        c["k"] = "S%d" % (i + 1)

# ---- 题库 v2：优先读 docs/quizbank.json（手工 77 + 自动 55，带难度先验）----
QB = ROOT / "docs" / "quizbank.json"
if QB.exists():
    _qb = json.loads(QB.read_text(encoding="utf-8"))
    QUIZ = _qb["items"]
    QUIZ_KINDS = list(_qb["meta"]["kinds"].keys())

TAGS = sorted({q["tag"] for q in QUIZ})

# 段 → 章节锚点
def chap_anchor(tag):
    if tag.startswith("词："):
        for c in chapters:
            if "第 8 章" in c["t"]:
                return c["id"]
    for c in chapters:
        if tag and tag in c["t"]:
            return c["id"]
    return chapters[0]["id"] if chapters else ""

# 语法延伸（跨页深链 grammar.html?q=）
GRAM_KW = ["のに", "ので", "てしまう", "ものです", "ということ", "といえます", "受身", "使役",
           "ば", "と", "てほしい", "ようだ", "みたい", "らしい", "ながら", "てある", "ておく"]
CHIPS = []
for c in chapters:
    txt = c["t"] + " " + " ".join(s["t"] for s in c["secs"]) + " " + next(
        (i["text"] for i in IDX if i["id"] == c["id"]), "")
    hits = [k for k in GRAM_KW if k in txt][:6]
    CHIPS.append({"ch": c["id"], "kw": hits})

DATA = {
    "idx": IDX, "cards": CARDS, "quiz": QUIZ, "tags": TAGS,
    "qkinds": QUIZ_KINDS if "QUIZ_KINDS" in globals() else ["错译排雷"],
    "anchors": {t: chap_anchor(t) for t in TAGS},
    "chapters": [{"id": c["id"], "t": c["t"]} for c in chapters],
    "exam": EXAM,
}

# ---------------------------------------------------------------- 正文后处理：遮译文标记 + 章节 chips
def mark_blur(h):
    # 三个版本表：给 直译/合格/满分 行加 data-ver
    def rowsub(m):
        cells = m.group(0)
        first = re.sub(r"<[^>]+>", "", cells)
        lab = first.strip()[:3]
        for v in ("直译", "合格", "满分"):
            if lab.startswith(v):
                return cells.replace("<tr>", f'<tr data-ver="{v}">', 1)
        return cells
    h = re.sub(r"<tr>\s*<td>.*?</tr>", rowsub, h, flags=re.S)
    # 第 14 章的 3 分版 / 5 分版 段落
    h = h.replace("</strong></p>\n<blockquote>", "</strong></p>\n<blockquote class=\"bb\">")
    return h

body = mark_blur(body)

def toc_html():
    out = []
    for c in chapters:
        out.append(f'<a class="l1" href="#{c["id"]}">{html.escape(c["t"])}</a>')
        for s in c["secs"]:
            out.append(f'<a class="l2" data-sid="{s["id"]}" href="#{s["id"]}">{html.escape(s["t"])}</a>')
    return "\n".join(out)

def chips_html():
    out = []
    for cu in CHIPS:
        if not cu["kw"]:
            continue
        links = "".join(
            f'<a class="chip" href="grammar.html?q={html.escape(k)}" target="_blank">{html.escape(k)}</a>'
            for k in cu["kw"])
        out.append(f'<div class="gchips" data-ch="{cu["ch"]}"><span>语法延伸</span>{links}</div>')
    return "\n".join(out)

for cu in CHIPS:
    if not cu["kw"]:
        continue
    links = "".join(f'<a class="chip" href="grammar.html?q={html.escape(k)}" target="_blank">{html.escape(k)}</a>'
                    for k in cu["kw"])
    block = f'<div class="gchips"><span>语法延伸</span>{links}</div>'
    body = body.replace(f'</h2>', f'</h2>\n{block}', 1) if False else body
# 逐章插入（按 h2 id 定位，避免串章）
for cu in CHIPS:
    if not cu["kw"]:
        continue
    links = "".join(f'<a class="chip" href="grammar.html?q={html.escape(k)}" target="_blank">{html.escape(k)}</a>'
                    for k in cu["kw"])
    block = f'<div class="gchips"><span>语法延伸</span>{links}</div>'
    anchor = f'id="{cu["ch"]}"'
    i = body.find(anchor)
    if i < 0:
        continue
    j = body.find("</h2>", i)
    if j < 0:
        continue
    body = body[: j + 5] + "\n" + block + body[j + 5:]

# 每节加"已掌握"勾选位（JS 注入更稳，这里只加 data 标记）
body = re.sub(r'<h3 id="([^"]+)"', r'<h3 id="\1" data-sec="1"', body)

CSS = r"""
:root{--bg:#eef1f5;--side:#141b2b;--side2:#1b2438;--card:#fff;--ink:#1b2230;--muted:#6b7784;
 --accent:#2f6fed;--gold:#c8a45c;--line:#dde3ea;--ok:#1f9d55;--bad:#c0392b;--warn:#d98324}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font-family:"Noto Serif CJK SC","Noto Serif SC","Songti SC",serif;font-size:15.5px;line-height:1.85}
a{color:var(--accent);text-decoration:none}
#side{position:fixed;inset:0 auto 0 0;width:318px;background:linear-gradient(180deg,var(--side),var(--side2));color:#cdd6ea;overflow-y:auto;padding:16px 14px 70px;z-index:40;scrollbar-width:thin}
#side::-webkit-scrollbar{width:6px}#side::-webkit-scrollbar-thumb{background:rgba(255,255,255,.16);border-radius:99px}
#side h1{font-size:15.5px;margin:0 0 3px;color:#fff;line-height:1.45}
#side .sub{font-size:11.8px;color:#8b9ab5;margin-bottom:10px;line-height:1.6}
.count{font-size:11.5px;color:#ffd479;background:rgba(255,212,121,.12);border:1px solid rgba(255,212,121,.28);border-radius:8px;padding:5px 8px;margin-bottom:10px;line-height:1.5}
#q{width:100%;padding:9px 11px;border-radius:10px;border:1px solid #2c3a55;background:#0d1320;color:#e6ecf7;font-size:13.5px;outline:none;font-family:inherit}
#q:focus{border-color:var(--accent);box-shadow:0 0 0 3px rgba(47,111,237,.18)}
#res{margin:8px 0 10px;max-height:46vh;overflow-y:auto}
.res{display:block;padding:7px 9px;border-radius:9px;font-size:12.3px;color:#b9c6e0;cursor:pointer;border:1px solid transparent;line-height:1.55}
.res:hover,.res.sel{background:#1e2946;border-color:#31456b;color:#fff}
.res b{color:#ffd479}
.res .bd{font-size:10px;padding:1px 5px;border-radius:5px;background:rgba(47,111,237,.3);color:#cfe0ff;margin-right:4px}
.res mark{background:#ffd479;color:#1b2230;border-radius:2px}
.hint{font-size:11.3px;color:#7d8aa5;padding:6px 2px;line-height:1.6}
.tools{display:grid;grid-template-columns:1fr 1fr;gap:7px;margin:10px 0 12px}
.tools button{font-family:inherit;font-size:12.3px;padding:8px 6px;border-radius:9px;border:1px solid #33436b;background:#1a2440;color:#dbe4f7;cursor:pointer;text-align:center;line-height:1.3}
.tools button:hover{background:#243255;color:#fff}
.tools button.wide{grid-column:1/-1;background:linear-gradient(90deg,#2f6fed,#5b8cff);border-color:transparent;color:#fff;font-weight:700}
.ringwrap{display:flex;gap:10px;align-items:center;padding:9px 10px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.09);border-radius:11px;margin-bottom:11px}
.ring{width:52px;height:52px;border-radius:50%;display:grid;place-items:center;font-size:11.5px;color:#fff;font-weight:700;flex:0 0 auto;
 background:conic-gradient(#4f7cff var(--p,0%),rgba(255,255,255,.12) 0)}
.ring i{width:40px;height:40px;border-radius:50%;background:var(--side2);display:grid;place-items:center;font-style:normal}
.ringwrap .txt{font-size:11.6px;line-height:1.6;color:#a7b4cd}
.ringwrap .txt b{color:#fff;font-size:13px}
.ringwrap a{color:#8fb6ff}
.toc a{display:block;padding:6px 9px;border-radius:8px;font-size:13px;color:#b8c4dc;line-height:1.45;position:relative}
.toc a.l1{margin-top:9px;font-weight:700;color:#fff;background:rgba(47,111,237,.2);border:1px solid rgba(47,111,237,.42)}
.toc a.l2{padding-left:16px;font-size:12.4px;color:#a7b4cd}
.toc a.l2.done::after{content:"✓";position:absolute;right:9px;top:5px;color:#57d58b;font-weight:700}
.toc a:hover{background:#1e2946;color:#fff}
.toc a.on{background:rgba(47,111,237,.42);color:#fff}
.foot{margin-top:16px;border-top:1px solid rgba(255,255,255,.1);padding-top:12px;display:flex;flex-direction:column;gap:6px}
.foot a{font-size:12.2px;color:#9db2d6;padding:6px 9px;border-radius:8px;background:rgba(255,255,255,.04)}
.foot a:hover{background:#1e2946;color:#fff}
#main{margin-left:318px;padding:30px 42px 120px;max-width:1060px;background:var(--card);min-height:100vh;box-shadow:0 0 40px rgba(20,30,50,.08)}
#main h1{font-size:25px;border-bottom:3px solid var(--accent);padding-bottom:10px;margin:10px 0 18px}
#main h2{font-size:19px;margin:36px 0 12px;padding:9px 13px;background:#f2f6fc;border-left:5px solid var(--accent);border-radius:4px;scroll-margin-top:14px}
#main h3{font-size:16.5px;margin:26px 0 10px;color:#1c3d6e;border-left:4px solid var(--gold);padding-left:10px;scroll-margin-top:14px;position:relative}
#main h3 .mk{position:absolute;right:0;top:2px;font-size:11px;font-weight:400;color:#98a5b5;border:1px solid var(--line);border-radius:99px;padding:1px 8px;cursor:pointer;background:#fff;user-select:none}
#main h3 .mk:hover{border-color:var(--accent);color:var(--accent)}
#main h3 .mk.on{background:#e8f7ee;border-color:#9fd8b6;color:#1f9d55;font-weight:700}
#main blockquote{margin:10px 0;padding:10px 14px;background:#f5f8fb;border-left:3px solid #7fa6c8;color:#25303f;border-radius:4px}
#main blockquote p{margin:4px 0}
#main{overflow-x:hidden}
.tw{overflow-x:auto;-webkit-overflow-scrolling:touch;margin:12px 0 18px;border-radius:6px}
.tw table{margin:0}
#main table{border-collapse:collapse;width:100%;margin:12px 0 18px;font-size:13.2px;line-height:1.62}
#main code{overflow-wrap:anywhere;word-break:break-word}
#main th,#main td{border:1px solid #c9d2dc;padding:6px 9px;vertical-align:top}
#main th{background:#e7eef7;color:#16294a;font-weight:700}
#main tbody tr:nth-child(even){background:#fafbfd}
#main code{background:#eef1f5;padding:1px 5px;border-radius:4px;font-size:13px;color:#16324f}
#main strong{color:#a3231a}
#main hr{border:0;border-top:1px solid var(--line);margin:26px 0}
.gchips{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:2px 0 10px}
.gchips span{font-size:11.5px;color:#8a97a8}
.gchips .chip{font-size:11.8px;padding:2px 9px;border-radius:99px;background:#eef3ff;border:1px solid #cfdcff;color:#2f5fd0}
.gchips .chip:hover{background:#2f6fed;color:#fff;border-color:#2f6fed}
/* 遮译文 */
body.blind #main [data-ver="满分"] td:nth-child(2),
body.blind #main [data-ver="合格"] td:nth-child(2),
body.blind #main blockquote.bb{filter:blur(5.5px);cursor:zoom-in;transition:filter .18s}
body.blind #main .bb.open,body.blind #main tr.open td:nth-child(2){filter:none;cursor:auto}
.bar{position:fixed;right:16px;bottom:16px;display:flex;gap:7px;z-index:50;flex-wrap:wrap;justify-content:flex-end;max-width:min(96vw,560px)}
.bar button{font-family:inherit;border:0;background:var(--accent);color:#fff;padding:9px 12px;border-radius:99px;font-size:12.6px;cursor:pointer;box-shadow:0 8px 20px rgba(47,111,237,.32)}
.bar button.g{background:#fff;color:#2c3a55;box-shadow:0 6px 16px rgba(20,30,50,.16);border:1px solid var(--line)}
.bar button.on{background:#111a2e}
.bar button.m{display:none;background:#111a2e}
@media (max-width:940px){.bar button.m{display:inline-block}.bar button.g{padding:8px 10px;font-size:12px}}
.hit{background:#fff2b8;transition:background .8s}
/* 面板 */
.panel{position:fixed;inset:0;z-index:80;background:rgba(14,19,32,.62);backdrop-filter:blur(3px);display:none;padding:20px;overflow:auto}
.panel.on{display:block}
.sheet{max-width:760px;margin:0 auto;background:#fff;border-radius:16px;padding:20px 22px 26px;box-shadow:0 24px 60px rgba(8,14,28,.4)}
.sheet h2{margin:0 0 4px;font-size:19px;color:#16294a}
.sheet .meta{font-size:12.4px;color:#6b7784;margin-bottom:14px}
.sheet .x{float:right;border:0;background:#f1f4f8;color:#4a5666;width:32px;height:32px;border-radius:99px;font-size:16px;cursor:pointer}
.card{border:1px solid var(--line);border-radius:13px;padding:16px;margin:12px 0;background:#fcfdff}
.card .jp{font-size:16px;line-height:1.85;color:#12233d;letter-spacing:.01em}
.card .tag{display:inline-block;font-size:11px;color:#fff;background:#2f6fed;border-radius:6px;padding:1px 7px;margin-bottom:8px}
.card .cn{margin-top:10px;padding-top:10px;border-top:1px dashed #cbd6e3;color:#0f4b2e;font-size:15.5px;line-height:1.8;display:none}
.card.on .cn{display:block}
.card .extra{font-size:12.6px;color:#6b7784;margin-top:8px;display:none}
.card.on .extra{display:block}
.row{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}
.row button{font-family:inherit;font-size:13.3px;padding:9px 15px;border-radius:10px;border:1px solid #ccd6e3;background:#fff;color:#26313f;cursor:pointer}
.row button.p{background:#2f6fed;color:#fff;border-color:transparent}
.row button.ok{background:#e8f7ee;border-color:#9fd8b6;color:#177a44}
.row button.no{background:#fdeeea;border-color:#f0c0b4;color:#a33323}
.pbar{height:7px;background:#e8edf3;border-radius:99px;overflow:hidden;margin:6px 0 12px}
.pbar i{display:block;height:100%;background:linear-gradient(90deg,#2f6fed,#5b8cff);width:0;transition:width .25s}
.opt{display:block;width:100%;text-align:left;font-family:inherit;font-size:14px;line-height:1.7;padding:11px 13px;margin:8px 0;border-radius:10px;border:1px solid #ccd6e3;background:#fff;cursor:pointer;color:#1b2230}
.opt:hover{border-color:#2f6fed;background:#f7faff}
.opt.ok{background:#e8f7ee;border-color:#63bf8b;color:#125c33;font-weight:600}
.opt.no{background:#fdeeea;border-color:#e79f8d;color:#9b2f1d}
.opt.dis{pointer-events:none;opacity:.85}
.exp{margin-top:10px;padding:11px 13px;background:#f6f8fb;border-left:3px solid var(--gold);border-radius:6px;font-size:13.2px;line-height:1.75;display:none}
.exp.on{display:block}
.stat{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:9px;margin:10px 0}
.stat div{background:#f6f8fb;border:1px solid var(--line);border-radius:10px;padding:9px 11px;font-size:12.6px;color:#4a5666}
.stat b{display:block;font-size:19px;color:#16294a}
.tkb{display:flex;gap:6px;align-items:center;font-size:12.4px;margin:6px 0}
.tkb .n{width:74px;flex:0 0 auto;color:#4a5666}
.tkb .b{flex:1;height:8px;background:#eef1f5;border-radius:99px;overflow:hidden}
.tkb .b i{display:block;height:100%;background:var(--accent)}
.plan{list-style:none;padding:0;margin:8px 0}
.plan li{display:flex;gap:10px;align-items:flex-start;padding:10px 12px;border:1px solid var(--line);border-radius:11px;margin:8px 0;background:#fcfdff}
.plan li.done{opacity:.55;text-decoration:line-through}
.plan input{margin-top:4px;width:17px;height:17px}
.plan .t{flex:1;font-size:13.6px;line-height:1.65}
.plan .t small{display:block;color:#7b8798;font-size:11.8px}
.plan .go{border:1px solid #ccd6e3;background:#fff;border-radius:8px;font-size:12px;padding:5px 10px;cursor:pointer;font-family:inherit;white-space:nowrap}
.qm{display:flex;flex-wrap:wrap;gap:12px;align-items:center;font-size:12.6px;color:#4a5666;margin:6px 0 12px}
.qm select{font-family:inherit;font-size:12.6px;padding:5px 8px;border-radius:8px;border:1px solid #ccd6e3;background:#fff}
#quizBody h2 select{font-family:inherit;font-size:13px;padding:4px 6px;border-radius:8px;border:1px solid #ccd6e3}
.abil{display:flex;gap:10px;align-items:center;font-size:12.4px;color:#4a5666;background:#f6f8fb;border:1px solid var(--line);border-radius:10px;padding:8px 11px;margin:0 0 12px}
.abil b{color:#16294a;font-size:14px}
.abil .g{flex:1;height:7px;background:#e6ecf4;border-radius:99px;overflow:hidden}
.abil .g i{display:block;height:100%;background:linear-gradient(90deg,#7aa2ff,#2f6fed)}
.dif{font-size:11.4px;color:#8a97a8}
.bar{transition:transform .24s ease,opacity .24s ease}
.bar.hide{transform:translateY(140%);opacity:0;pointer-events:none}
.hamb{display:none;position:fixed;left:12px;top:12px;z-index:60;width:42px;height:42px;border-radius:12px;border:0;background:#141b2b;color:#fff;font-size:19px;cursor:pointer;box-shadow:0 8px 20px rgba(20,30,50,.3)}
@media (max-width:940px){
  #main h3 .mk{position:static;display:inline-block;margin:0 0 4px;font-size:10.5px;padding:0 7px}
  #main h3{padding-right:0}
  .bar{gap:6px;right:10px;bottom:10px}
  .bar button{padding:8px 10px;font-size:12px}
  #fsBtn{display:none}
  #side{transform:translateX(-102%);transition:transform .22s;width:88vw;max-width:340px}
  body.nav #side{transform:none}
  #main{margin-left:0;padding:56px 15px 110px;box-shadow:none}
  .hamb{display:block;width:38px;height:38px;font-size:17px;opacity:.82;transition:transform .24s,opacity .24s}
  .hamb.hide{transform:translateY(-140%);opacity:0;pointer-events:none}
  body{font-size:15px}
  #main table{font-size:12.4px}
  .tw table{min-width:520px}
  .tw{border:1px solid var(--line);position:relative;background:
     linear-gradient(90deg,transparent 92%,rgba(20,30,50,.07)) right/22px 100% no-repeat}
  .tw::-webkit-scrollbar{height:8px}
  .tw::-webkit-scrollbar-thumb{background:#c3cddb;border-radius:99px}
  .tw::-webkit-scrollbar-track{background:#f1f4f8}
  .sheet{padding:16px 14px 22px}
}
@media print{
  #side,.bar,.hamb,.panel,.gchips{display:none!important}
  #main{margin:0;box-shadow:none;max-width:none;padding:0}
  #main h2{page-break-after:avoid}#main table{page-break-inside:auto}
  body.blind #main .bb,body.blind #main tr td:nth-child(2){filter:none!important}
}
"""

JS = r"""
const D = __DATA__;
const EXAM = new Date(D.exam).getTime();
/* ---------- 安全存储（沙箱 iframe 里 localStorage 可能抛错） ---------- */
const store = (() => {
  try { localStorage.setItem('__t','1'); localStorage.removeItem('__t'); return localStorage; }
  catch(e){ const m={}; return {getItem:k=>(k in m?m[k]:null),setItem:(k,v)=>{m[k]=String(v);},removeItem:k=>{delete m[k];}}; }
})();
const KEY = 'yk5:';
const S = {
  get(k, d){ try{ const v = store.getItem(KEY+k); return v===null? d : JSON.parse(v); }catch(e){ return d; } },
  set(k, v){ try{ store.setItem(KEY+k, JSON.stringify(v)); }catch(e){} }
};
let P = S.get('prog', {});        // 节掌握
let CZ = S.get('cz', {});         // 闪卡 box
let QZ = S.get('qz', {});         // 题目 {box,c,w}
let ST = S.get('st', {ans:0, ok:0, days:{}, tags:{}});  // 统计
const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];

/* ---------- 1. 智能搜索 ---------- */
const IDX = D.idx, CARDS = D.cards, QUIZ = D.quiz;
const qEl = $('#q'), resEl = $('#res');
function terms(v){ // 中文按 2-gram + 原串；日文假名保留
  const s = v.trim().toLowerCase(); if(!s) return [];
  const out = new Set([s]);
  for(let n=2;n<=3;n++) for(let i=0;i+n<=s.length;i++) out.add(s.slice(i,i+n));
  return [...out].filter(x=>x.length>1 || /[\u3040-\u30ff]/.test(x));
}
function scoreText(text, ts){
  const t = text.toLowerCase(); let sc = 0;
  for(const x of ts){ let i = t.indexOf(x), c = 0; while(i>=0 && c<12){ sc += x.length>=3?2:1; c++; i = t.indexOf(x, i+x.length); } }
  return sc;
}
function snip(text, ts){
  const t = text; let pos = -1;
  for(const x of ts){ const i = t.toLowerCase().indexOf(x); if(i>=0 && (pos<0 || i<pos)) pos = i; }
  if(pos<0) pos = 0;
  const s = Math.max(0, pos-26), e = Math.min(t.length, s+96);
  let out = (s>0?'…':'') + t.slice(s,e) + (e<t.length?'…':'');
  for(const x of ts){ if(x.length>1) out = out.replaceAll(x, '<mark>'+x+'</mark>'); }
  return out;
}
function runSearch(){
  const v = qEl.value.trim(); resEl.innerHTML = ''; cur = -1;
  if(!v){ resEl.innerHTML = '<div class="hint">① 输入中文或日语都能搜：<b>不由得</b> / <b>のに</b> / <b>見せる</b> / <b>五-3</b><br>② 按 <b>/</b> 聚焦，<b>↑↓</b> 选择，<b>Enter</b> 打开</div>'; return; }
  const ts = terms(v), out = [];
  IDX.forEach(c=>{
    let sc = scoreText(c.t, ts)*3 + scoreText(c.text, ts);
    if(sc>0) out.push({kind: c.lvl===3?'节':'章', sc, id:c.id, t:c.t, s:snip(c.text, ts)});
  });
  CARDS.forEach(c=>{
    const sc = scoreText(c.jp, ts)*2 + scoreText((c.cn||'')+(c.tip||''), ts);
    if(sc>0) out.push({kind:'闪卡', sc:sc*1.2, act:'flash', key:c.k, t:c.k+' '+c.title, s:snip(c.jp+' · '+(c.cn||''), ts)});
  });
  QUIZ.forEach(q=>{
    const sc = scoreText(q.stem, ts)*2 + scoreText(q.opts.join(' ')+q.exp, ts);
    if(sc>0) out.push({kind:'题库', sc, act:'quiz', key:q.k, t:(q.kind||'题')+' '+q.stem, s:snip(q.opts.join(' / '), ts)});
  });
  out.sort((a,b)=>b.sc-a.sc);
  if(!out.length){ resEl.innerHTML = '<div class="hint">没有匹配。试试 <b>のに</b>、<b>不由得</b>、<b>見せる</b>、<b>五-3</b>、<b>错译</b>。</div>'; return; }
  out.slice(0,36).forEach(o=>{
    const a = document.createElement('a'); a.className = 'res'; a.dataset.act = o.act||'jump'; a.dataset.key = o.key||'';
    a.innerHTML = '<b class="bd">'+o.kind+'</b>' + o.t.replace(/</g,'&lt;') + (o.s? '<br><span style="opacity:.82">'+o.s+'</span>':'');
    a.onclick = () => go(o);
    resEl.appendChild(a);
  });
  cur = -1;
}
function go(o){
  qEl.value=''; resEl.innerHTML='';
  if(o.act==='flash'){ openFlash(o.key); return; }
  if(o.act==='quiz'){ openQuiz(o.key); return; }
  const el = document.getElementById(o.id); if(!el) return;
  document.body.classList.remove('nav');
  el.scrollIntoView({behavior:'smooth', block:'start'});
  el.classList.add('hit'); setTimeout(()=>el.classList.remove('hit'), 1600);
}
let cur = -1;
function moveCur(d){
  const rs = $$('.res'); if(!rs.length) return;
  cur = Math.max(0, Math.min(rs.length-1, cur+d));
  rs.forEach((r,i)=>r.classList.toggle('sel', i===cur));
  rs[cur].scrollIntoView({block:'nearest'});
}
qEl.addEventListener('input', runSearch);
qEl.addEventListener('keydown', e=>{
  if(e.key==='ArrowDown'){ e.preventDefault(); moveCur(1); }
  else if(e.key==='ArrowUp'){ e.preventDefault(); moveCur(-1); }
  else if(e.key==='Enter'){ const r = $$('.res')[cur<0?0:cur]; if(r) r.click(); }
  else if(e.key==='Escape'){ qEl.value=''; runSearch(); qEl.blur(); }
});
document.addEventListener('keydown', e=>{
  if(e.key==='/' && document.activeElement!==qEl && !$('.panel.on')){ e.preventDefault(); qEl.focus(); }
  if(e.key==='Escape') $$('.panel.on').forEach(p=>p.classList.remove('on'));
});

/* ---------- 2. 目录 / 滚动定位 / 掌握勾选 ---------- */
const tocLinks = $$('.toc a');
const markMap = {};
const obs = new IntersectionObserver(es=>{
  es.forEach(e=>{
    if(e.isIntersecting){
      const id = e.target.id;
      tocLinks.forEach(a=>a.classList.toggle('on', a.getAttribute('href')==='#'+id));
      S.set('last', id);
    }
  });
},{rootMargin:'-8% 0px -84% 0px'});
$$('#main h2,#main h3').forEach(h=>obs.observe(h));

function paintProg(){
  const total = D.idx.filter(c=>c.lvl===3).length || 1;
  const done = Object.keys(P).length;
  const pct = Math.round(done*100/total);
  $('#ring').style.setProperty('--p', pct+'%');
  $('#ringTxt').textContent = pct+'%';
  $('#progTxt').innerHTML = '已掌握 <b>'+done+'</b>/'+total+' 节';
  tocLinks.forEach(a=>{ const sid = a.dataset.sid; if(sid) a.classList.toggle('done', !!P[sid]); });
}
$$('#main h3[data-sec]').forEach(h=>{
  const b = document.createElement('span');
  b.className = 'mk' + (P[h.id]?' on':'');
  b.textContent = P[h.id]? '已掌握' : '标记掌握';
  b.onclick = ev => {
    ev.stopPropagation();
    if(P[h.id]) delete P[h.id]; else P[h.id] = 1;
    S.set('prog', P); b.classList.toggle('on', !!P[h.id]);
    b.textContent = P[h.id]? '已掌握' : '标记掌握';
    paintProg();
/* 宽表格放进可横向滚动容器，避免整页溢出（手机端） */
$$('#main table').forEach(t=>{
  const w = document.createElement('div'); w.className = 'tw';
  t.parentNode.insertBefore(w, t); w.appendChild(t);
});
  };
  h.appendChild(b);
});
paintProg();
/* 宽表格放进可横向滚动容器，避免整页溢出（手机端） */
$$('#main table').forEach(t=>{
  const w = document.createElement('div'); w.className = 'tw';
  t.parentNode.insertBefore(w, t); w.appendChild(t);
});

/* ---------- 3. 遮译文模式 ---------- */
(function markBlur(){
  // 「整段满分译文」小节下的内容
  $$('#main h3').forEach(h=>{
    if(!h.textContent.includes('满分译文')) return;
    let n = h.nextElementSibling;
    while(n && n.tagName !== 'H3' && n.tagName !== 'H2'){
      if(n.tagName === 'BLOCKQUOTE' || n.tagName === 'P') n.classList.add('bb');
      n = n.nextElementSibling;
    }
  });
  // 以「译文：」开头的列表项 / 段落（第 7 章精简版）
  $$('#main li,#main p').forEach(el=>{
    const t = el.textContent.trim();
    if(t.startsWith('译文：') || t.startsWith('满分译文')) el.classList.add('bb');
  });
})();
function blind(on){
  document.body.classList.toggle('blind', on);
  $('#blindBtn').classList.toggle('on', on);
  $('#blindBtn').textContent = on? '👁 显示译文' : '🙈 遮译文';
  S.set('blind', on?1:0);
}
$('#blindBtn').onclick = () => blind(!document.body.classList.contains('blind'));
if(S.get('blind',0)) blind(true);
document.addEventListener('click', e=>{
  const t = e.target.closest('#main blockquote.bb, #main tr[data-ver]');
  if(t && document.body.classList.contains('blind')){ t.classList.add('open'); }
});

/* ---------- 4. 闪卡（Leitner） ---------- */
let flashQ = [], flashI = 0, flashOrder = [];
function boxW(b){ return b===0?4 : b===1?3 : b===2?1.5 : 0.7; }
function shuffle(a){ for(let i=a.length-1;i>0;i--){ const j = Math.floor(Math.random()*(i+1)); [a[i],a[j]]=[a[j],a[i]]; } return a; }
function openFlash(startKey){
  const keys = CARDS.map(c=>c.k);
  flashOrder = shuffle(keys.slice()).sort((a,b)=>{
    const A = CARDS.find(c=>c.k===a), B = CARDS.find(c=>c.k===b);
    return boxW(CZ[B.k]?CZ[B.k].box:0) - boxW(CZ[A.k]?CZ[A.k].box:0);
  });
  if(startKey){ const i = flashOrder.indexOf(startKey); if(i>0){ flashOrder.splice(i,1); flashOrder.unshift(startKey); } }
  flashI = 0; $('#flashPanel').classList.add('on'); renderFlash();
}
function renderFlash(){
  const k = flashOrder[flashI], c = CARDS.find(x=>x.k===k);
  const st = CZ[k] || {box:0, seen:0};
  $('#flashBody').innerHTML =
    '<div class="card" id="fcard"><span class="tag">'+c.k+' · '+c.ch+' · 第 '+c.n+' 句 · 盒 '+st.box+'</span>'+
    '<div class="jp">'+ (c.jp || c.title) +'</div>'+
    '<div class="extra">'+ (c.tip? '<b>口诀：</b>'+c.tip : '') + (c.ded? '<br><b>最容易扣分：</b>'+c.ded : '') +'</div>'+
    '<div class="cn">'+ (c.cn || '（见正文）') +'</div></div>'+
    '<div class="row"><button class="p" id="fShow">👁 显示译文</button>'+
    '<button class="no" id="fNo">↻ 不熟（下一轮再来）</button>'+
    '<button class="ok" id="fOk">✓ 记住了</button>'+
    '<button id="fGo">→ 到正文这一节</button></div>'+
    '<div class="row" style="justify-content:space-between"><span style="font-size:12.4px;color:#6b7784">'+ (flashI+1) +' / '+ flashOrder.length +'　（不熟的会排到后面）</span><button id="fShuf">🔀 重新打乱</button></div>';
  $('#fShow').onclick = ()=> $('#fcard').classList.add('on');
  $('#fcard').onclick = ()=> $('#fcard').classList.add('on');
  $('#fNo').onclick = ()=>{ CZ[k] = {box:0, seen:(st.seen||0)+1}; S.set('cz', CZ); next(); };
  $('#fOk').onclick = ()=>{ CZ[k] = {box:Math.min(3,(st.box||0)+1), seen:(st.seen||0)+1}; S.set('cz', CZ); next(); };
  $('#fGo').onclick = ()=>{ $('#flashPanel').classList.remove('on'); const el = document.getElementById(c.id); if(el){ el.scrollIntoView({behavior:'smooth'}); el.classList.add('hit'); setTimeout(()=>el.classList.remove('hit'),1600);} };
  $('#fShuf').onclick = ()=>{ flashOrder = shuffle(flashOrder); flashI = 0; renderFlash(); };
  function next(){ if(flashI < flashOrder.length-1) { flashI++; renderFlash(); } else { renderFlash(); $('#fcard').classList.add('on'); } }
}
$('#flashBtn').onclick = ()=> openFlash();
$('#flashBtn2').onclick = ()=> openFlash();
$('#flashBtnM').onclick = ()=> openFlash();

/* ---------- 5. 智能测验 v2：Elo 能力追踪 + 最近发展区选题 ---------- */
const QZB = D.quiz.filter(q => q && q.opts && q.opts.length >= 3);
const KINDS = D.qkinds || [...new Set(QZB.map(q => q.kind))];
let ses = [], si = 0, ok = 0, bad = [], answered = 0, lastKind = '', recentTags = [];

/* —— 5.1 能力模型 —— */
const R0 = 1000, K0 = 400;
function dEff(q){            // 题目难度先验 + 逐题抖动（让题库有梯度，强的人也能碰到硬骨头）
  let h = 0; for(const ch of q.k) h = (h * 31 + ch.charCodeAt(0)) % 1000;
  const jitter = (h / 1000 - 0.5) * 0.26;
  const d = Math.min(0.88, Math.max(0.06, (q.d0 || 0.35) + jitter));
  return d;
}
function priorR(q){
  const d = dEff(q);
  return R0 + K0 * Math.log10(d / (1 - d));
}
function itemR(q){
  const st = QZ[q.k] || {};
  if(typeof st.r === 'number') return st.r;
  return priorR(q);
}
function myR(){ return (typeof ST.R === 'number') ? ST.R : R0; }
function pSucc(q){ return 1 / (1 + Math.pow(10, (itemR(q) - myR()) / 400)); }
function eloUpdate(q, right){
  const p = pSucc(q);
  const n = ST.n || 0;
  const K = n < 6 ? 56 : n < 12 ? 34 : n < 30 ? 22 : 14;   // 冷启动快、之后稳
  ST.R = myR() + K * ((right ? 1 : 0) - p);
  const st = QZ[q.k] || {box:0};
  const pr = priorR(q);
  const rNew = itemR(q) - 7 * ((right ? 1 : 0) - p);      // 题目难度微调（幅度很小，防止整库被"刷简单"）
  st.r = Math.min(pr + 150, Math.max(pr - 150, rNew));
  st.c = (st.c||0) + (right?1:0); st.w = (st.w||0) + (right?0:1);
  st.box = right ? Math.min(3, (st.box||0)+1) : 0;
  QZ[q.k] = st;
  ST.n = n + 1;
  if(right) ST.ok = (ST.ok||0)+1;
  const d = new Date().toISOString().slice(0,10);
  ST.days[d] = (ST.days[d]||0)+1;
  const t = ST.tags[q.tag] || {n:0, ok:0};
  t.n++; if(right) t.ok++; ST.tags[q.tag] = t;
  const kd = ST.kinds = ST.kinds || {};
  const kt = kd[q.kind] || {n:0, ok:0}; kt.n++; if(right) kt.ok++; kd[q.kind] = kt;
  S.set('qz', QZ); S.set('st', ST);
}
/* 把能力值折成「第五题预计得分（30 分制）」 */
function estScore(){
  const ps = QZB.map(pSucc);
  const avg = ps.reduce((a,b)=>a+b,0) / Math.max(1, ps.length);
  return Math.round(30 * (0.15 + 0.85 * avg));
}

/* —— 5.2 选题：最近发展区（目标命中率 0.72）＋ 记忆盒 ＋ 去重 —— */
function pickSession(n, kindFilter, onlyWrong){
  const weak = {};
  Object.keys(ST.tags||{}).forEach(t=>{ const v = ST.tags[t]; if(v.n >= 2) weak[t] = 1 - v.ok/v.n; });
  let pool = QZB.filter(q => (!kindFilter || q.kind === kindFilter));
  if(onlyWrong) pool = pool.filter(q => (QZ[q.k]||{}).w > 0);
  if(!pool.length) pool = QZB.slice();
  const cand = pool.map(q=>{
    const st = QZ[q.k] || {};
    const p = pSucc(q);
    const zone = Math.exp(-Math.pow(p - 0.72, 2) / (2 * 0.17 * 0.17));   // 越接近 0.72 越高
    const box = boxW(st.box || 0) / 4;                                    // 没做过/做错过的优先
    const weakBoost = 1 + 1.2 * (weak[q.tag] || 0);
    const fresh = st.n ? 1 : 1.25;
    return {q, s: (0.45 + 0.55*zone) * (0.5 + 0.5*box) * weakBoost * fresh * (0.85 + Math.random()*0.3)};
  }).sort((a,b)=>b.s-a.s);
  const out = [], used = new Set(), tags = [];
  const left = cand.slice();
  const target = Math.min(n, cand.length);
  while(out.length < target && left.length){
    let idx = left.findIndex(({q}) =>
      q.kind !== lastKind && !tags.slice(-4).includes(q.tag) && !used.has(q.k));
    if(idx < 0) idx = 0;
    const {q} = left.splice(idx,1)[0];
    out.push(q); used.add(q.k); tags.push(q.tag);
  }
  return out;
}

/* —— 5.3 一场测验 —— */
function shuffleOptsFor(q, target){
  // 把正确答案转到指定位置：让整场 A/B/C/D 近似均匀
  const cur = q.opts[q.a];
  const rest = q.opts.filter((_,i)=>i!==q.a);
  const opts = rest.slice(0, target).concat([cur], rest.slice(target));
  return {opts, a: target};
}
function openQuiz(startKey){
  const kindFilter = ($('#quizKind') && $('#quizKind').value) || '';
  const nRaw = parseInt(($('#quizN') && $('#quizN').value) || '12', 10);
  if(startKey){
    const q = QZB.find(x=>x.k===startKey);
    ses = q ? [q] : pickSession(Math.min(nRaw,12), kindFilter, false);
  } else {
    const onlyWrong = false;
    ses = pickSession(Math.min(nRaw, QZB.length), kindFilter, onlyWrong);
  }
  si = 0; ok = 0; bad = []; answered = 0; lastKind = ''; recentTags = [];
  $('#quizPanel').classList.add('on');
  renderQuiz();
}
function renderQuiz(){
  if(si >= ses.length) return renderReport();
  const q = ses[si];
  const remap = shuffleOptsFor(q, si % q.opts.length);
  const st = QZ[q.k] || {};
  const p = Math.round(pSucc(q) * 100);
  const showHint = $('#quizHint') && $('#quizHint').checked;
  const head = showHint
    ? q.kind + ' · ' + q.tag + (q.sec ? ' · 第 ' + q.sec.split('.')[0] + ' 章' : '')
    : '第 ' + (si+1) + ' 题（题型与出处已隐藏，答完显示）';
  $('#quizBody').innerHTML =
    '<div class="abil">能力值 <b>' + Math.round(myR()) + '</b>' +
      '<span class="g"><i style="width:' + Math.min(100, Math.max(4, (myR()-700)/6)) + '%"></i></span>' +
      '<span>本题命中率约 <b>' + p + '%</b></span>' +
      '<span class="dif">' + (st.n ? '做过 ' + st.n + ' 次' : '首次') + (st.box ? ' · 盒 ' + st.box : '') + '</span></div>' +
    '<div class="meta">' + head + '</div>' +
    '<div class="pbar"><i style="width:' + Math.round(si*100/ses.length) + '%"></i></div>' +
    '<div class="card"><div class="jp">' + (q.kind === '错译排雷' || q.kind === '主干识别' ? q.stem : '<b>' + q.stem + '</b>') + '</div></div>' +
    '<div id="opts">' + remap.opts.map((o,i)=>'<button class="opt" data-i="'+i+'">' + String.fromCharCode(65+i) + '. ' + o + '</button>').join('') + '</div>' +
    '<div class="exp" id="exp"></div>' +
    '<div class="row"><button class="p" id="qNext" style="display:none">下一题 →</button>' +
    '<button id="qStop">结束并看诊断</button></div>';
  $$('#opts .opt').forEach(b=>{
    b.onclick = () => {
      const i = +b.dataset.i, right = i === remap.a;
      $$('#opts .opt').forEach(x=>x.classList.add('dis'));
      b.classList.add(right ? 'ok' : 'no');
      if(!right) $$('#opts .opt')[remap.a].classList.add('ok');
      const pNow = pSucc(q);
      eloUpdate(q, right);
      $('#exp').innerHTML = '<b>' + (right ? '✅ 对' : '❌ 错') + '</b>　命中率预测 ' + Math.round(pNow*100) +
        '%　→　能力值 ' + Math.round(myR()) + '<br>' + q.exp +
        '<div style="margin-top:6px;color:#7b8798">题型：' + q.kind + '　·　标签：' + q.tag + '</div>';
      $('#exp').classList.add('on');
      $('#qNext').style.display = 'inline-block';
      if(right) ok++; else bad.push(q);
      answered++;
      lastKind = q.kind; recentTags.push(q.tag);
    };
  });
  $('#qNext').onclick = ()=>{ si++; renderQuiz(); };
  $('#qStop').onclick = ()=> renderReport();
}
function renderReport(){
  const acc = answered ? Math.round(ok*100/answered) : 0;
  const kinds = ST.kinds || {};
  const krows = Object.keys(kinds).sort((a,b)=> (kinds[a].ok/kinds[a].n) - (kinds[b].ok/kinds[b].n))
    .map(k=>{ const v = kinds[k], pct = Math.round(v.ok*100/v.n);
      return '<div class="tkb"><span class="n">'+k+'</span><span class="b"><i style="width:'+pct+'%"></i></span>' +
             '<span style="width:52px;text-align:right">'+pct+'% ('+v.ok+'/'+v.n+')</span></div>'; }).join('');
  const tags = ST.tags || {};
  const trows = Object.keys(tags).filter(t=>tags[t].n>=2).sort((a,b)=> (tags[a].ok/tags[a].n)-(tags[b].ok/tags[b].n)).slice(0,6)
    .map(t=>{ const v = tags[t], pct = Math.round(v.ok*100/v.n);
      const a = D.anchors[t] || '';
      return '<div class="tkb"><span class="n">'+t+'</span><span class="b"><i style="width:'+pct+'%"></i></span>' +
             '<span style="width:52px;text-align:right">'+pct+'%</span>' +
             (a? ' <a href="#'+a+'" style="font-size:11.5px">去补</a>' : '') + '</div>'; }).join('');
  const est = estScore();
  $('#quizBody').innerHTML =
    '<h2 style="font-size:17px;margin:0 0 6px">诊断报告</h2>' +
    '<div class="stat"><div>本轮正确率<b>'+acc+'%</b></div><div>答对 / 已答<b>'+ok+' / '+answered+'</b></div>' +
    '<div>能力值 Elo<b>'+Math.round(myR())+'</b></div><div>第五题预计<b>'+est+' / 30</b></div></div>' +
    '<div class="meta">能力值说明：起点 1000，答对升、答错降；题目难度也跟着动，所以这个数字只会随<b>真实水平</b>变化，不会被刷题刷高。' +
    '「第五题预计」＝按你现在的能力，在全部 134 题上的平均命中率折算成 30 分制。</div>' +
    (krows? '<div class="meta" style="margin-top:12px"><b>按题型</b>（从低到高，越低越该练）</div>' + krows : '') +
    (trows? '<div class="meta" style="margin-top:12px"><b>按考点</b>（至少答过 2 题的才统计）</div>' + trows : '') +
    (bad.length? '<div class="meta" style="margin-top:14px"><b>本轮错题</b>（已回第 0 盒，下轮必出）</div>' +
      bad.map(q=>'<div class="card"><span class="tag">'+q.kind+' · '+q.tag+'</span><div class="jp" style="font-size:14px">'+
        (q.stem.length>64? q.stem.slice(0,64)+'…' : q.stem)+'</div><div class="extra" style="display:block">'+q.exp+'</div></div>').join('')
      : '<div class="meta" style="margin-top:12px">本轮全对。要不要加练 8 题？系统会自动提高难度。</div>') +
    '<div class="row"><button class="p" id="qAgain">再来 8 题（专攻弱项）</button>' +
    '<button id="qWrong">只练错题</button><button id="qClose">关闭</button></div>';
  $('#qClose').onclick = ()=> $('#quizPanel').classList.remove('on');
  $('#qAgain').onclick = ()=> openQuiz();
  $('#qWrong').onclick = ()=>{
    const pool = QZB.filter(q => (QZ[q.k]||{}).w > 0);
    if(!pool.length){ renderQuiz(); return; }
    ses = pool.slice().sort(()=>Math.random()-0.5).slice(0, 8);
    si = 0; ok = 0; bad = []; answered = 0; renderQuiz();
  };
}
$('#quizBtn').onclick = ()=> openQuiz();
$('#quizBtn2').onclick = ()=> openQuiz();
$('#quizBtnM').onclick = ()=> openQuiz();
(function fillKinds(){
  const sel = $('#quizKind'); if(!sel || !D.qkinds) return;
  D.qkinds.forEach(k=>{
    const o = document.createElement('option'); o.value = k; o.textContent = k;
    sel.appendChild(o);
  });
})();
$('#quizHint') && ($('#quizHint').checked = !!S.get('qhint', 0));
$('#quizHint') && $('#quizHint').addEventListener('change', e=> S.set('qhint', e.target.checked?1:0));

/* ---------- 6. 今日计划（按剩余天数＋掌握度动态排序） ---------- */
function daysLeft(){ return Math.max(0, Math.ceil((EXAM - Date.now())/86400000)); }
function loadPlan(){
  const today = new Date().toISOString().slice(0,10);
  const rec = S.get('plan:'+today, null);
  const L = daysLeft();
  const donePct = Object.keys(P).length / Math.max(1, D.idx.filter(c=>c.lvl===3).length);
  const secTotal = {}, secDone = {};
  D.idx.filter(c=>c.lvl===3).forEach(c=>{ secTotal[c.ch]=(secTotal[c.ch]||0)+1; if(P[c.id]) secDone[c.ch]=(secDone[c.ch]||0)+1; });
  const chMastery = id => (secTotal[id]? (secDone[id]||0)/secTotal[id] : 0);
  const cardM = (()=>{ const ks = CARDS.map(c=>c.k); const p = ks.reduce((a,k)=>a+((CZ[k]? CZ[k].box:0)/3),0); return ks.length? p/ks.length : 0; })();
  const CH = n => (D.chapters[n]||{}).id;
  const units = [
    {k:'ch2', t:'第 2 章 五-1 逐句心路（4 句）', min:18, w:1.7, ch:CH(1)},
    {k:'ch3', t:'第 3 章 五-2 逐句心路（3 句）', min:15, w:1.7, ch:CH(2)},
    {k:'ch4', t:'第 4 章 五-3 逐句心路（3 句）', min:16, w:1.7, ch:CH(3)},
    {k:'ch5', t:'第 5 章 五-4 逐句心路（5 句）', min:20, w:1.7, ch:CH(4)},
    {k:'ch6', t:'第 6 章 五-5 逐句心路（2 句）', min:12, w:1.7, ch:CH(5)},
    {k:'flash', t:'21 句盲译闪卡（不熟的会再出现）', min:12, w:1.35, m:cardM, act:'flash'},
    {k:'w40', t:'第 10 章 错译档案（40 题测验）', min:12, w:1.1, m:Math.min(1, Object.keys(QZ).length/40), act:'quiz'},
    {k:'hi', t:'8.2 高危词 ＋ 8.3 一词多面孔（测验）', min:8, w:0.95, act:'quiz'},
    {k:'ch14', t:'第 14 章 3 分版 vs 5 分版（对照找差距）', min:10, w:0.85, ch:CH(13)},
    {k:'ch13', t:'第 13 章 回译训练（今天的 25 分钟）', min:15, w:0.8, ch:CH(12)},
    {k:'ch11', t:'第 11 章 应急预案（换段也不慌）', min:8, w:0.6, ch:CH(10)},
    {k:'ch8', t:'第 8 章 横向对比（必译信号＋策略）', min:8, w:0.75, ch:CH(7)},
    {k:'ch9', t:'第 9 章 12 句口诀总表（默写）', min:6, w:0.9, ch:CH(8)}
  ];
  const budget = L>=5? 92 : L>=3? 76 : L>=1? 58 : 45;
  const pr = units.map(u=>{
    const m = (u.m !== undefined) ? u.m : (u.ch ? chMastery(u.ch) : 0);
    const pri = (1-Math.min(1,m)) * u.w / Math.sqrt(u.min);
    return {...u, m, pri, href: u.ch? '#'+u.ch : ''};
  }).sort((a,b)=>b.pri-a.pri);
  const chosen = []; let used = 0;
  // 五段是核心：无论预算，先全部进来
  pr.filter(u=>u.w>=1.7).forEach(u=>{ chosen.push(u); used += u.min; });
  for(const u of pr){
    if(chosen.includes(u)) continue;
    if(used + u.min <= budget){ chosen.push(u); used += u.min; }
    if(used >= budget-6) break;
  }
  if(!chosen.length) chosen.push(pr[0]);
  chosen.sort((a,b)=>b.pri-a.pri);
  return {today, L, budget, used, chosen, done: rec||{}, donePct};
}
function renderPlan(){
  const p = loadPlan();
  const list = p.chosen.map(u=>{
    const on = !!p.done[u.k];
    return '<li class="'+(on?'done':'')+'"><input type="checkbox" data-k="'+u.k+'" '+(on?'checked':'')+'>'+
      '<span class="t">'+u.t+'<small>约 '+u.min+' 分钟 · 优先级 '+u.pri.toFixed(2)+' · 本章掌握 '+Math.round(Math.min(1,u.m)*100)+'%</small></span>'+
      (u.act? '<button class="go" data-act="'+u.act+'">开始</button>' : '<button class="go" data-href="'+u.href+'">去读</button>')+'</li>';
  }).join('');
  $('#planBody').innerHTML =
    '<h2 style="font-size:17px;margin:0 0 6px">今日计划 · '+p.today+'</h2>'+
    '<div class="meta">距 2026-12-31 14:30 期末还有 <b>'+p.L+' 天</b>　·　今天预算 <b>'+p.used+' 分钟</b>　·　全书掌握度 <b>'+Math.round(p.donePct*100)+'%</b><br>'+
    '排序规则：<code>(1−掌握度) × 权重 ÷ 耗时</code> —— 越"没掌握、又重要、又快"的越先做；每完成一项就打勾，明天重算。</div>'+
    '<ul class="plan">'+list+'</ul>'+
    '<div class="row"><button class="p" id="planAll">全做一遍（'+p.used+' 分钟）</button><button id="planReset">清空今日打勾</button></div>'+
    (p.L<=1? '<div class="meta" style="color:#a33323;margin-top:10px">只剩最后 1 天：只做闪卡＋第 9.4 十二句口诀＋8.2 高危词，不要再新学。</div>':'');
  $$('#planBody input').forEach(cb=>{
    cb.onchange = () => { p.done[cb.dataset.k] = cb.checked? 1:0; S.set('plan:'+p.today, p.done); renderPlan(); };
  });
  $$('#planBody .go').forEach(b=>{
    b.onclick = () => {
      const panel = $('#planPanel');
      if(b.dataset.act){ panel.classList.remove('on'); if(b.dataset.act==='flash') openFlash(); else openQuiz(); }
      else { panel.classList.remove('on'); const el = document.getElementById((b.dataset.href||'').replace('#','')); if(el){ el.scrollIntoView({behavior:'smooth'}); el.classList.add('hit'); setTimeout(()=>el.classList.remove('hit'),1600);} }
    };
  });
  $('#planReset').onclick = ()=>{ S.set('plan:'+p.today, {}); renderPlan(); };
  $('#planAll').onclick = ()=>{ p.chosen.forEach(u=>p.done[u.k]=1); S.set('plan:'+p.today, p.done); renderPlan(); };
}
$('#planBtn').onclick = ()=>{ $('#planPanel').classList.add('on'); renderPlan(); };
$('#planBtnM').onclick = ()=>{ $('#planPanel').classList.add('on'); renderPlan(); };

/* ---------- 7. 杂项：顶栏、字号、抽屉、倒计时 ---------- */
(function autoHide(){
  let last = window.scrollY, ticking = false;
  const bar = document.querySelector('.bar'), ham = document.getElementById('hamb');
  window.addEventListener('scroll', () => {
    if(ticking) return; ticking = true;
    requestAnimationFrame(() => {
      const y = window.scrollY, down = y > last && y > 220;
      bar.classList.toggle('hide', down); ham.classList.toggle('hide', down);
      last = y; ticking = false;
    });
  }, {passive:true});
})();
$('#toTop').onclick = ()=> window.scrollTo({top:0,behavior:'smooth'});
$('#printBtn').onclick = ()=> window.print();
$('#hamb').onclick = ()=> document.body.classList.toggle('nav');
let fs = S.get('fs', 100);
function applyFs(){ document.documentElement.style.fontSize = (fs/100*16)+'px'; $('#fsBtn').textContent = 'A '+fs+'%'; }
$('#fsBtn').onclick = ()=>{ fs = fs>=120? 92 : fs+8; S.set('fs', fs); applyFs(); };
applyFs();
(function countdown(){
  const ms = EXAM - Date.now(), d = Math.floor(ms/86400000), h = Math.floor(ms%86400000/3600000);
  $('#cd').textContent = ms>0? ('距期末 '+d+' 天 '+h+' 小时') : '期末已过 · 进入复习模式';
})();
(function resume(){
  const last = S.get('last','');
  if(last){ $('#resume').onclick = ()=>{ const el = document.getElementById(last); if(el) el.scrollIntoView(); }; $('#resume').style.display='inline'; }
})();
runSearch();
/* ---------- 8. 从别的页面深链进来：落到目标节并高亮 ---------- */
(function land(){
  if(!location.hash) return;
  const el = document.getElementById(location.hash.slice(1));
  if(!el) return;
  setTimeout(()=>{ el.scrollIntoView({block:'start'}); el.classList.add('hit');
    setTimeout(()=>el.classList.remove('hit'), 2600); }, 120);
})();
/* ---------- 9. 首次引导 ---------- */
(function onboard(){
  if(location.hash && location.hash.length > 2){ S.set('seen',1); return; }
  if(S.get('seen',0)) return;
  const p = $('#planPanel');
  $('#planBody').innerHTML =
    '<h2 style="font-size:18px;margin:0 0 8px">👋 先花 30 秒，知道这页怎么用</h2>'+
    '<div class="meta">这页把老师的 5 段做成了「能读、能练、能自测」的一整套。按下面三步走，比从头读到尾有效得多。</div>'+
    '<ol style="font-size:14px;line-height:1.95;padding-left:20px">'+
    '<li><b>先读第 0 章</b>（锁定范围，3 分钟）——确认老师点的到底是哪五段，别背错段。</li>'+
    '<li><b>再做闪卡盲译</b>——21 句，先自己译，再点开看满分译文；选「不熟」的会自动排到后面。</li>'+
    '<li><b>然后做 12 题智能测验</b>——答错会自动加权，诊断报告会告诉你该回哪一章补。</li></ol>'+
    '<div class="meta">侧栏三角按钮随时可回到这三件事；读完的节可以点「标记掌握」，进度会自动记住。</div>'+
    '<div class="row"><button class="p" id="obPlan">🎯 直接给我今日计划</button>'+
    '<button id="obFlash">🃏 先做闪卡</button><button id="obQuiz">🧪 先做测验</button>'+
    '<button id="obClose">我要自己读</button></div>';
  p.classList.add('on');
  $('#obClose').onclick = ()=>{ p.classList.remove('on'); S.set('seen',1); };
  $('#obPlan').onclick = ()=>{ S.set('seen',1); renderPlan(); };
  $('#obFlash').onclick = ()=>{ S.set('seen',1); p.classList.remove('on'); openFlash(); };
  $('#obQuiz').onclick = ()=>{ S.set('seen',1); p.classList.remove('on'); openQuiz(); };
})();
"""

page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>日译中心路 · 老师点名的五段（2 万字 · 21 句 · 闪卡自测）</title>
<meta name="description" content="期末日语第五题（日译中）专用：老师点名的五段课文＋一段课外，逐句拆解翻译心路，含 21 句盲译闪卡、55 题智能测验、40 例错译档案与今日计划算法。">
<meta name="theme-color" content="#141b2b">
<style>__CSS__</style></head><body>
<button class="hamb" id="hamb">☰</button>
<aside id="side">
  <h1>🈶 日译中心路 · 老师点名的五段</h1>
  <div class="sub">21 句逐句心路 ＋ 40 错译档案 ＋ 3 分/5 分并排　·　15 章 / 83 节 / 2.0 万字</div>
  <div class="count" id="cd">—_</div>
  <input id="q" placeholder="🔍 搜：不由得 / のに / 見せる / 五-3" autocomplete="off">
  <div id="res"></div>
  <div class="ringwrap">
    <div class="ring" id="ring" style="--p:0%"><i id="ringTxt">0%</i></div>
    <div class="txt"><span id="progTxt">已掌握 <b>0</b>/83 节</span><br>
      <a href="#" id="resume" style="display:none">↩ 继续上次位置</a></div>
  </div>
  <div class="tools">
    <button class="wide" id="planBtn">🎯 今日计划（智能排序）</button>
    <button id="flashBtn">🃏 盲译闪卡</button>
    <button id="quizBtn">🧪 智能测验</button>
    <button id="flashBtn2">🔀 闪卡（打乱）</button>
    <button id="quizBtn2">🎲 随机 12 题</button>
  </div>
  <nav class="toc">
  __TOC__
  </nav>
  <div class="foot">
    <a href="index.html">🏠 首页 · 24 天复习</a>
    <a href="grammar.html">📘 语法全书（195 句全量）</a>
    <a href="https://github.com/CodingGeoff/grad-japanese-l2/blob/main/%E8%80%83%E8%AF%95/%E6%97%A5%E8%AF%91%E4%B8%AD%E5%BF%83%E8%B7%AF_%E8%80%81%E5%B8%88%E7%82%B9%E5%90%8D%E4%BA%94%E6%AE%B5_%E4%B8%A4%E4%B8%87%E5%AD%97.pdf" target="_blank" rel="noopener">📄 本文 PDF（48 页）</a>
    <a href="https://github.com/CodingGeoff/grad-japanese-l2/blob/main/%E8%80%83%E8%AF%95/%E6%97%A5%E8%AF%91%E4%B8%AD%E5%BF%83%E8%B7%AF_%E8%80%81%E5%B8%88%E7%82%B9%E5%90%8D%E4%BA%94%E6%AE%B5_%E4%B8%A4%E4%B8%87%E5%AD%97.md" target="_blank" rel="noopener">📝 本文 Markdown</a>
  </div>
</aside>
<main id="main"><noscript><div style="padding:14px;background:#fff6d8;border:1px solid #e8c66a;border-radius:8px;margin-bottom:14px">
⚠️ 你的浏览器禁用了 JavaScript：<b>正文全部内容照常可读</b>，但「搜索 / 盲译闪卡 / 智能测验 / 今日计划 / 遮译文」需要开启 JS 才能使用。</div></noscript>__BODY__</main>
<div class="bar">
  <button class="g" id="fsBtn">A 100%</button>
  <button class="g" id="blindBtn">🙈 遮译文</button>
  <button class="m" id="planBtnM">🎯 计划</button>
  <button class="m" id="flashBtnM">🃏 闪卡</button>
  <button class="m" id="quizBtnM">🧪 测验</button>
  <button class="g" id="toTop">↑ 顶部</button>
  <button id="printBtn">🖨 打印 / 存 PDF</button>
</div>

<div class="panel" id="flashPanel"><div class="sheet">
  <button class="x">✕</button>
  <h2>🃏 盲译闪卡 · 21 句</h2>
  <div class="meta">先自己译 → 点开看满分译文与口诀。选「记住了」升盒（3 盒为熟练），「不熟」回第 0 盒，下次优先出现。</div>
  <div id="flashBody"></div>
</div></div>

<div class="panel" id="quizPanel"><div class="sheet">
  <button class="x">✕</button>
  <h2>🧪 智能测验 <select id="quizN">
    <option value="8">8 题</option><option value="12" selected>12 题</option><option value="20">20 题</option><option value="999">全部</option></select></h2>
  <div class="meta">题库 134 题 · 7 类题型（错译排雷／高危词／一词多面孔／信号词公式／满分择优／回译定位／主干识别）。
    每题带<b>难度先验</b>，答完按 <b>Elo</b> 同时更新「你的能力值」和「这题的难度」，下一题专挑你 <b>七成能答对</b> 的区间（最近发展区）。</div>
  <div class="qm">
    <label>范围 <select id="quizKind">
      <option value="">全部 7 类（混合）</option>
    </select></label>
    <label id="quizHintWrap"><input type="checkbox" id="quizHint"> 显示题型与出处（默认隐藏，防靠标签猜）</label>
  </div>
  <div id="quizBody"></div>
</div></div>

<div class="panel" id="planPanel"><div class="sheet">
  <button class="x">✕</button>
  <div id="planBody"></div>
</div></div>

<script>__JS__</script>
</body></html>
"""

out = (page.replace("__CSS__", CSS)
           .replace("__TOC__", toc_html())
           .replace("__BODY__", body)
           .replace("__DATA__", json.dumps(DATA, ensure_ascii=False))
           .replace("__JS__", JS.replace("__DATA__", json.dumps(DATA, ensure_ascii=False))))
OUT.write_text(out, encoding="utf-8")

# ---- 同时导出跨页搜索索引（供 docs/index.html 的「知识搜索」使用） ----
cross = []
for c in IDX:
    if c["lvl"] == 1:
        continue
    cross.append({"id": c["id"], "t": c["t"], "kind": "章" if c["lvl"] == 2 else "节",
                  "text": c["text"][:600]})
for cd in CARDS:
    cross.append({"id": cd["id"], "t": f'{cd["k"]} {cd["title"]}', "kind": "句",
                  "text": (cd["jp"] + " " + (cd["cn"] or "") + " " + (cd["tip"] or ""))})
IDXOUT = ROOT / "docs" / "yakuchu-index.js"
IDXOUT.write_text("window.YAKU5=" + json.dumps(cross, ensure_ascii=False) + ";",
                  encoding="utf-8")
print("->", IDXOUT, len(cross), "条跨页索引")
print("->", OUT, len(out), "bytes |", len(chapters), "章,", len(sections), "节,", len(CARDS), "闪卡,",
      len(QUIZ), "题,", len(IDX), "检索块")
