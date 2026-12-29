#!/usr/bin/env python3
"""把「第四第五题·老师原话全解」Markdown 生成美观的 HTML SPA 与 A4 PDF。
用法: python3 scripts/build_teacher_words_doc.py <输入.md> <输出.html> <输出.pdf>
复用 scripts/build_final_doc.py 的样式与渲染引擎。
"""
import sys, pathlib, re, html as htmlmod
from bs4 import BeautifulSoup
import build_final_doc as base

TITLE = "第四题·第五题 老师上课原话全解 · 理论可考全覆盖"
HEADER = "第四题·第五题 老师上课原话全解 · 理论可考全覆盖"

EXTRA_BADGE_CSS = """
.t-say  { background:#fff2e0; color:#a85a00; border:1px solid #f6d8ad; }
.t-talk { background:#eef7ff; color:#1d6fa5; border:1px solid #c6e3f7; }
.li-say,.li-talk{list-style:none;margin-left:-24px;padding:9px 14px;border-radius:8px;margin-bottom:7px;border:1px solid var(--line)}
.li-say{background:color-mix(in srgb,#fff5e8 70%,var(--card));border-left:3px solid var(--exp)}
.li-talk{background:color-mix(in srgb,#eaf4ff 70%,var(--card));border-left:3px solid #2b8cc9}
html[data-theme="dark"] .li-say{background:rgba(168,90,0,.16)}
html[data-theme="dark"] .li-talk{background:rgba(43,140,201,.16)}
"""

EXTRA_PRINT_CSS = """
.t-say{background:#fff2e0;color:#a85a00}
.t-talk{background:#eaf4ff;color:#1d6fa5}
li.li-say{list-style:none;margin-left:-5mm;padding:1.4mm 2.4mm;border-radius:1mm;border:.5pt solid #f0d7b5;
  background:#fff9f0;border-left:2.6pt solid #c9821e;margin-bottom:1.2mm}
li.li-talk{list-style:none;margin-left:-5mm;padding:1.4mm 2.4mm;border-radius:1mm;border:.5pt solid #cfe2f2;
  background:#f2f8ff;border-left:2.6pt solid #2b8cc9;margin-bottom:1.2mm}
"""


def enrich(body_html):
    soup = BeautifulSoup(body_html, "html.parser")
    label_map = [
        ("老师怎么讲（原话）", "t-say", "li-say"),
        ("老师口述译文", "t-talk", "li-talk"),
        ("老师式解析", "t-talk", "li-talk"),
        ("满分译文", "t-ans", "li-ans"),
        ("原文", "t-q", "li-q"),
        ("采分点", "t-pick", None),
        ("三个坑", "t-pick", None),
        ("为什么出这题", "t-why", "li-why"),
        ("完整答案", "t-ans", "li-ans"),
        ("题目", "t-q", "li-q"),
    ]
    for li in soup.find_all("li"):
        strong = li.find("strong")
        if not strong or not (li.parent and li.parent.name in ("ul", "ol")):
            continue
        st = strong.get_text()
        for key, tag_cls, li_cls in label_map:
            if st.startswith(key) and (st == key or st[len(key):len(key)+1] in ("：", ":", "（", "(", " ", "｜", "·")):
                badge = soup.new_tag("span", **{"class": f"tag {tag_cls}"})
                badge.string = key
                strong.replace_with(badge)
                rest = re.sub(r"^[：:]\s*", "", st[len(key):])
                if rest:
                    badge.insert_after(soup.new_string(rest))
                nxt = badge.next_sibling
                if nxt is not None and isinstance(nxt, str):
                    nxt.replace_with(re.sub(r"^\s*[：:]\s*", "", nxt))
                if li_cls:
                    li["class"] = li.get("class", []) + [li_cls]
                break
    return str(soup)


def build_spa(body_html, toc_items, out_path):
    toc_html = "\n".join(
        f'<a class="lv{lv}" href="#{htmlmod.escape(id_)}">{htmlmod.escape(txt)}</a>'
        for lv, id_, txt in toc_items
    )
    n_q = sum(1 for _, _, t in toc_items if re.match(r"^[四五]-\d", t))
    doc = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{htmlmod.escape(TITLE)}</title>
<style>{base.SPA_CSS}{base.BADGE_CSS}{EXTRA_BADGE_CSS}</style></head><body>
<div class="progress"><i id="prog"></i></div>
<aside class="sidebar" id="sidebar">
  <div class="brand">
    <h1>第四题·第五题<br>老师上课原话全解 · 理论可考全覆盖</h1>
    <div class="sub">以老师 12 次课＋复习课亲口表述为据 · 逐句还原课堂讲解</div>
    <div class="stats"><span>第四题 15 句母本</span><span>第五题 8 篇逐段</span><span>逐题详解 {n_q}</span><span>翻译评分实训</span></div>
  </div>
  <div class="nav-tools"><input id="navSearch" placeholder="筛选目录…"></div>
  <nav class="nav-scroll"><div class="toc">{toc_html}</div></nav>
</aside>
<div class="backdrop" id="backdrop"></div>
<header class="topbar">
  <button class="btn menu-btn" id="menuBtn">☰ 目录</button>
  <div class="crumb" id="crumb">第四五题老师原话全解</div>
  <input class="btn" id="searchInput" placeholder="全文搜索…（回车跳下一处）" style="width:220px">
  <button class="btn" id="searchBtn">查找</button>
  <button class="btn" id="themeBtn">🌙 深色</button>
  <button class="btn primary" id="printBtn">打印 / 存 PDF</button>
</header>
<main><div class="wrap"><article class="content">{body_html}</article></div></main>
<button class="to-top" id="toTop" title="回到顶部">↑</button>
<script>{base.SPA_JS}</script>
</body></html>"""
    out_path.write_text(doc, encoding="utf-8")
    print("HTML SPA ->", out_path, out_path.stat().st_size, "bytes")


def build_pdf(body_html, out_path):
    full = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<title>{htmlmod.escape(TITLE)}</title><style>{base.PRINT_CSS}{base.BADGE_CSS}{EXTRA_PRINT_CSS}</style></head>
<body>{body_html}</body></html>"""
    out_path = out_path.resolve()
    tmp = out_path.with_suffix(".print.html")
    tmp.write_text(full, encoding="utf-8")
    hdr = ('<div style="font-size:7pt;color:#98a4b0;width:100%;text-align:center;">'
           + HEADER + '</div>')
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        page.goto(tmp.as_uri(), wait_until="load")
        page.emulate_media(media="print")
        page.pdf(
            path=str(out_path), format="A4", print_background=True,
            margin={"top": "15mm", "bottom": "16mm", "left": "14mm", "right": "14mm"},
            display_header_footer=True, header_template=hdr,
            footer_template='<div style="font-size:7.5pt;color:#6b7784;width:100%;text-align:center;">— <span class="pageNumber"></span> / <span class="totalPages"></span> —</div>',
        )
        b.close()
    tmp.unlink(missing_ok=True)
    print("PDF ->", out_path, out_path.stat().st_size, "bytes")


if __name__ == "__main__":
    md = pathlib.Path(sys.argv[1])
    html_out = pathlib.Path(sys.argv[2])
    pdf_out = pathlib.Path(sys.argv[3])
    body, toc = base.process(md)
    body = enrich(body)
    print("headings:", len(toc))
    build_spa(body, toc, html_out)
    build_pdf(body, pdf_out)
