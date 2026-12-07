#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build.py — 3-2《透明な殻》手写体风格作业生成器（完整项目主脚本）
================================================================
风格学习来源：用户手写扫描件（陈冠臻，2026-12-03）
  · 黑色 = 日文原文   · 蓝色 = 中文翻译   · 红色 = 字词句批注
  · 手写体模拟：Klee One（日文钢笔手写）+ 霞鹜文楷（中文楷书手写）
  · 手写版位抖动：每行随机 ±1.4pt 基线浮动 / ±1.2pt 水平浮动 / ±0.45° 倾斜

输出：
  output/透明な殻_手写体.pdf    —— 主交付（A4，可打印）
  output/透明な殻_手写体.html   —— 网页版（同字体同三色，可打印）
  output/透明な殻_手写体.docx   —— 可编辑版（Word/WPS，装字体后同款效果）
  output/preview_p*.png         —— PDF 逐页预览图
"""
import io, json, re, random, html as H, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE)

# ───────────────────────── 风格参数（学习自扫描件） ─────────────────────────
STYLE = {
    "seed": 20261203,          # 抖动随机种子（可复现）
    "jp_color":  "#111111",    # 黑：日文原文
    "cn_color":  "#1c3faa",    # 蓝：中文翻译（近似扫描件圆珠笔蓝）
    "note_color": "#c81e1e",   # 红：批注
    "font_jp":   "KleeOne",    # 日文字体
    "font_cn":   "WenKai",     # 中文字体
    "size_jp":   13.5, "size_cn": 12.5, "size_note": 11.0,
    "size_title_jp": 21.0, "size_title_cn": 15.0, "size_name": 11.0,
    "size_sec":  12.5, "size_ck": 11.5,
    "jitter_dy": 1.4,          # 行基线上下浮动 ±pt
    "jitter_dx": 1.2,          # 行水平浮动 ±pt
    "jitter_ang": 0.45,        # 行倾斜 ±度
    "margin_lm": 56.7, "margin_rm": 56.7,   # 2.0 cm
    "margin_tm": 50.0, "margin_bm": 50.0,
    "indent": 10.0,            # 中文/批注缩进
}
JITTER_BASE = {k: STYLE[k] for k in ("jitter_dy", "jitter_dx", "jitter_ang")}
PAGE_W, PAGE_H = 595.27, 841.89   # A4 pt

# ───────────────────────── 工具 ─────────────────────────
def load_data(path):
    return json.load(io.open(path, encoding="utf-8"))

def strip_md(t):
    """去掉 markdown 粗体标记（PDF/DOCX 用）"""
    return t.replace("**", "")

def rich(t):
    """**x** → (text, bold) 片段（HTML 用）"""
    out, parts = [], t.split("**")
    for i, p in enumerate(parts):
        if p: out.append((p, i % 2 == 1))
    return out or [(t, False)]

def make_rng():
    return random.Random(STYLE["seed"])

def wrap_text(text, font_name, size, maxw, stringWidth):
    """CJK 按字换行；避免行首出现收尾标点"""
    closing = "。、」』）〕…"
    lines, cur = [], ""
    for ch in text:
        if stringWidth(cur + ch, font_name, size) <= maxw:
            cur += ch
        else:
            if ch in closing and cur:   # 收尾标点拉回本行
                lines.append(cur + ch); cur = ""
            else:
                lines.append(cur); cur = ch
    if cur: lines.append(cur)
    return lines or [""]

# ═════════════════════════ 1) PDF ═════════════════════════
def build_pdf(data):
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.lib.colors import HexColor

    if data["meta"].get("style") == "clean":   # 干净排版：统一文泉驿微米黑（无手写抖动）
        pdfmetrics.registerFont(TTFont("KleeOne", "fonts/wqy-microhei.ttf"))
        pdfmetrics.registerFont(TTFont("WenKai", "fonts/wqy-microhei.ttf"))
    else:
        pdfmetrics.registerFont(TTFont("KleeOne", "fonts/KleeOne-Regular.ttf"))
        pdfmetrics.registerFont(TTFont("WenKai", "fonts/LXGWWenKai-Regular.ttf"))
    sw = pdfmetrics.stringWidth
    C = {k: HexColor(v) for k, v in
         [("jp", STYLE["jp_color"]), ("cn", STYLE["cn_color"]), ("note", STYLE["note_color"])]}

    out = f"output/{data['meta']['title_jp']}{data['meta'].get('suffix', '_手写体')}.pdf"
    os.makedirs("output", exist_ok=True)
    cnv = rl_canvas.Canvas(out, pagesize=(PAGE_W, PAGE_H))
    cnv.setTitle(data["meta"]["title_jp"])
    cnv.setAuthor(data["meta"]["name"])
    rng = make_rng()
    page_no = 0
    maxw_jp = PAGE_W - STYLE["margin_lm"] - STYLE["margin_rm"]
    maxw_sub = maxw_jp - STYLE["indent"]

    def new_page():
        nonlocal page_no, y
        if page_no > 0:
            cnv.showPage()
        page_no += 1
        # 页脚
        cnv.setFont("WenKai", 9); cnv.setFillColor(HexColor("#555555"))
        cnv.drawCentredString(PAGE_W / 2, 26, f"—— {page_no} ——")
        # 每页顶部姓名（仿扫描件：每页都有）
        cnv.setFont("WenKai", STYLE["size_name"]); cnv.setFillColor(C["jp"])
        cnv.drawCentredString(PAGE_W / 2, PAGE_H - 34,
                              f'{data["meta"]["name"]}　{data["meta"]["student_id"]}')
        y = PAGE_H - STYLE["margin_tm"] - 16

    def draw_jitter(text, x, y, font, size, color):
        """手写体版位抖动：平移 + 微旋转"""
        dy = rng.uniform(-STYLE["jitter_dy"], STYLE["jitter_dy"])
        dx = rng.uniform(-STYLE["jitter_dx"], STYLE["jitter_dx"])
        ang = rng.uniform(-STYLE["jitter_ang"], STYLE["jitter_ang"])
        cnv.saveState()
        cnv.translate(x + dx, y + dy)
        cnv.rotate(ang)
        cnv.setFillColor(color)
        cnv.setFont(font, size)
        cnv.drawString(0, 0, text)
        cnv.restoreState()

    def block_h(lines_jp, lines_cn, lines_note):
        h = len(lines_jp) * STYLE["size_jp"] * 1.55
        h += len(lines_cn) * STYLE["size_cn"] * 1.50
        h += len(lines_note) * STYLE["size_note"] * 1.60
        return h + 8

    def ensure(h):
        nonlocal y
        if y - h < STYLE["margin_bm"]:
            new_page()

    # ── 封面头部（第1页） ──
    new_page()
    y -= 6
    # 标题行：黑色日文 + 蓝色中文（仿扫描件位置；中文起点按日文实测宽度顺排，避免重叠）
    ty = y - STYLE["size_title_jp"]
    tx = PAGE_W * 0.34
    draw_jitter(data["meta"]["title_jp"], tx, ty,
                "KleeOne", STYLE["size_title_jp"], C["jp"])
    jp_tw = sw(data["meta"]["title_jp"], "KleeOne", STYLE["size_title_jp"])
    draw_jitter(data["meta"]["title_cn"], tx + jp_tw + 14, ty - 2,
                "WenKai", STYLE["size_title_cn"], C["cn"])
    y = ty - 26   # 无副标题，标题下直接留白

    cur_sec = None
    for seg in data["segments"]:
        jp = wrap_text(strip_md(seg["jp"]), "KleeOne", STYLE["size_jp"], maxw_jp, sw)
        cn = wrap_text(strip_md(seg["cn"]), "WenKai", STYLE["size_cn"], maxw_sub, sw)
        nts = [wrap_text(strip_md(t), "WenKai", STYLE["size_note"], maxw_sub, sw)
               for t in seg.get("notes", [])]
        h = len(jp) * STYLE["size_jp"] * 1.55 + len(cn) * STYLE["size_cn"] * 1.50 + 8
        h += sum(len(nl) * STYLE["size_note"] * 1.60 + 4 for nl in nts)
        # 分段标题（与首句一起保证，防止段头孤行在页尾）
        if seg.get("section") and seg["section"] != cur_sec:
            cur_sec = seg["section"]
            ensure(STYLE["size_sec"] * 2.2 + h)
            y -= STYLE["size_sec"] * 0.9
            draw_jitter(cur_sec, STYLE["margin_lm"], y, "WenKai",
                        STYLE["size_sec"], C["jp"])
            y -= STYLE["size_sec"] * 1.35
        else:
            ensure(h)

        for i, l in enumerate(jp):                     # 黑：日文
            y -= STYLE["size_jp"] * (1.55 if i else 1.35)
            draw_jitter(l, STYLE["margin_lm"], y, "KleeOne", STYLE["size_jp"], C["jp"])
        for i, l in enumerate(cn):                     # 蓝：翻译
            y -= STYLE["size_cn"] * (1.50 if i else 1.15)
            draw_jitter(l, STYLE["margin_lm"] + STYLE["indent"], y, "WenKai",
                        STYLE["size_cn"], C["cn"])
        for nl in nts:                                 # 红：批注（每条独立成行）
            for i, l in enumerate(nl):
                y -= STYLE["size_note"] * (1.60 if i else 1.35)
                draw_jitter(l, STYLE["margin_lm"] + STYLE["indent"], y, "WenKai",
                            STYLE["size_note"], C["note"])
            y -= STYLE["size_note"] * 0.55             # 条与条之间留白
        y -= 7

    cnv.save()
    return out

# ═════════════════════════ 2) HTML ═════════════════════════
def build_html(data):
    rng = make_rng()

    def jit():
        dy = rng.uniform(-STYLE["jitter_dy"], STYLE["jitter_dy"]) * 0.8
        dx = rng.uniform(-STYLE["jitter_dx"], STYLE["jitter_dx"]) * 0.8
        ang = rng.uniform(-STYLE["jitter_ang"], STYLE["jitter_ang"])
        return f"transform:translate({dx:.1f}px,{dy:.1f}px) rotate({ang:.2f}deg);"

    def line(cls, text, tag="div"):
        inner = "".join(
            f"<b>{H.escape(t)}</b>" if b else H.escape(t) for t, b in rich(text))
        return f'<{tag} class="{cls}" style="{jit()}">{inner}</{tag}>'

    parts = []
    m = data["meta"]
    parts.append(f'<div class="name" style="{jit()}">{H.escape(m["name"])}　{H.escape(m["student_id"])}</div>')
    parts.append(f'<div class="titlerow"><span class="tjp" style="{jit()}">{H.escape(m["title_jp"])}</span>'
                 f'<span class="tcn" style="{jit()}">{H.escape(m["title_cn"])}</span></div>')
    cur = None
    for s in data["segments"]:
        if s.get("section") and s["section"] != cur:
            cur = s["section"]
            parts.append(f'<div class="sec" style="{jit()}">{H.escape(cur)}</div>')
        parts.append(line("jp", s["jp"]))
        parts.append(line("cn", s["cn"]))
        for nt in s.get("notes", []):
            parts.append(line("note", nt))

    _clean = m.get("style") == "clean"
    _klee_src = "fonts/wqy-microhei.ttf" if _clean else "fonts/KleeOne-Regular.ttf"
    _wk_src = "fonts/wqy-microhei.ttf" if _clean else "fonts/LXGWWenKai-Regular.ttf"
    css = f"""
@font-face{{font-family:'Klee';src:url('{_klee_src}');font-display:swap}}
@font-face{{font-family:'WenKai';src:url('{_wk_src}');font-display:swap}}
*{{box-sizing:border-box}}
body{{font-family:'WenKai',serif;max-width:19cm;margin:14px auto;padding:0 18px;
     color:{STYLE['jp_color']};background:#fdfdfb}}
.name{{text-align:center;font-size:14px;margin:6px 0 10px}}
.titlerow{{text-align:center;margin:4px 0 2px}}
.tjp{{font-family:'Klee';font-size:30px;color:{STYLE['jp_color']};margin-right:18px}}
.tcn{{font-family:'WenKai';font-size:22px;color:{STYLE['cn_color']}}}
.sec{{font-family:'WenKai';font-size:17px;color:{STYLE['jp_color']};
     padding-left:8px;margin:24px 0 6px}}
.jp{{font-family:'Klee';font-size:19.5px;line-height:1.75;color:{STYLE['jp_color']};margin-top:10px}}
.cn{{font-size:18px;line-height:1.7;color:{STYLE['cn_color']};margin-left:14px}}
.note{{font-size:16px;line-height:1.7;color:{STYLE['note_color']};margin-left:14px;margin-bottom:3px}}
@media print{{body{{margin:0 auto}} .jp,.cn,.note,.sec{{transform:none!important}}}}
"""
    doc = ("<!DOCTYPE html><html lang='zh'><head><meta charset='utf-8'>"
           f"<title>{H.escape(m['title_jp'])}</title><style>{css}</style></head><body>"
           + "\n".join(parts) + "</body></html>")
    out = f"output/{m['title_jp']}{m.get('suffix', '_手写体')}.html"
    io.open(out, "w", encoding="utf-8").write(doc)
    return out

# ═════════════════════════ 3) DOCX ═════════════════════════
def build_docx(data):
    from docx import Document
    from docx.shared import Pt, RGBColor, Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn

    if data["meta"].get("style") == "clean":
        FJP = FCN = "WenQuanYi Micro Hei"
    else:
        FJP, FCN = "Klee One", "LXGW WenKai"
    RGB = {"jp": RGBColor(0x11, 0x11, 0x11),
           "cn": RGBColor(0x1c, 0x3f, 0xaa),
           "note": RGBColor(0xc8, 0x1e, 0x1e)}

    def setfont(run, family, size, color, bold=False):
        run.font.name = family
        run._element.rPr.rFonts.set(qn("w:eastAsia"), family)
        run.font.size = Pt(size)
        run.font.color.rgb = color
        run.font.bold = bold

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.0)
    sec.top_margin = sec.bottom_margin = Cm(1.8)

    m = data["meta"]
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    setfont(p.add_run(f'{m["name"]}　{m["student_id"]}'), FCN, 11, RGB["jp"])

    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    setfont(p.add_run(m["title_jp"]), FJP, 22, RGB["jp"])
    setfont(p.add_run("　"), FJP, 22, RGB["jp"])
    setfont(p.add_run(m["title_cn"]), FCN, 16, RGB["cn"])

    cur = None
    for s in data["segments"]:
        if s.get("section") and s["section"] != cur:
            cur = s["section"]
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(12)
            setfont(p.add_run(cur), FCN, 12.5, RGB["jp"], bold=True)
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(1)
        setfont(p.add_run(strip_md(s["jp"])), FJP, 13.5, RGB["jp"])
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Pt(14); p.paragraph_format.space_after = Pt(1)
        setfont(p.add_run(strip_md(s["cn"])), FCN, 12.5, RGB["cn"])
        for nt in s.get("notes", []):                  # 红：批注，每条独立成段
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Pt(14); p.paragraph_format.space_after = Pt(2)
            setfont(p.add_run(strip_md(nt)), FCN, 11, RGB["note"])

    out = f"output/{m['title_jp']}{m.get('suffix', '_手写体')}.docx"
    doc.save(out)
    return out

# ═════════════════════════ 4) PNG 预览 ═════════════════════════
def build_png(pdf_path):
    import pymupdf
    doc = pymupdf.open(pdf_path)
    stem = os.path.splitext(os.path.basename(pdf_path))[0]
    outs = []
    for i in range(len(doc)):
        pix = doc[i].get_pixmap(dpi=110)
        f = f"output/{stem}_p{i+1}.png"
        pix.save(f); outs.append(f)
    doc.close()
    return outs

# ═════════════════════════ main ═════════════════════════
def main():
    # 参数指定 data 文件；缺省=构建 data/ 下全部 *.json
    files = sys.argv[1:] or sorted(
        os.path.join("data", f) for f in os.listdir("data") if f.endswith(".json"))
    assert files, "data/ 下没有 *.json"
    for fp in files:
        data = load_data(fp)
        _clean = data["meta"].get("style") == "clean"
        for _k, _v in JITTER_BASE.items():     # 逐文件恢复/归零抖动（避免串味）
            STYLE[_k] = 0.0 if _clean else _v
        n = len(data["segments"])
        assert n >= 1, f"{fp} 句节数量异常"
        print(f"\n=== {fp} 《{data['meta']['title_jp']}》 {n}句 ===")
        pdf = build_pdf(data)
        htm = build_html(data)
        doc = build_docx(data)
        pngs = build_png(pdf)
        print("✔ PDF :", pdf, f"({os.path.getsize(pdf)//1024} KB)")
        print("✔ HTML:", htm, f"({os.path.getsize(htm)//1024} KB)")
        print("✔ DOCX:", doc, f"({os.path.getsize(doc)//1024} KB)")
        print(f"✔ PNG : {len(pngs)} 页预览")

if __name__ == "__main__":
    main()
