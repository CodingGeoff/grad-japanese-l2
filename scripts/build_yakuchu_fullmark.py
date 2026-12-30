#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成「标准满分日译中译文」三件套：MD ＋ PDF（纯中文）＋ SPA（每句可展开看日文原文）。

数据源（均为书面满分标准译文，非老师口语译文）：
  1. 考试/最终卷_老师录音校准版_正卷与完整答案.md §五 —— 第五题 6 段整段满分译文；
  2. 考试/第二部_日译中全句心路.md —— 8 篇课文＋课外段 195 句逐句满分译文。

产物：
  考试/标准满分日译中译文_纯中文.md      （只给中文）
  考试/标准满分日译中译文_纯中文.pdf     （只给中文，A4）
  考试/标准满分日译中译文_逐句对照.html  （SPA：中文默认显示，每句可展开看日文原文）

用法:
  python3 scripts/build_yakuchu_fullmark.py
"""
from __future__ import annotations
import pathlib, re, sys, html as htmlmod

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_final_doc as base

ROOT = pathlib.Path(__file__).resolve().parent.parent
EX = ROOT / "考试"
MD_OUT = EX / "标准满分日译中译文_纯中文.md"
PDF_OUT = EX / "标准满分日译中译文_纯中文.pdf"
SPA_OUT = EX / "标准满分日译中译文_逐句对照.html"

TITLE = "标准满分日译中译文 · 195 句＋6 段"
HEADER = "标准满分日译中译文 · 纯中文版"

# 课文中文名（MD/PDF 只给中文，避免假名）
CN_NAME = {
    '1-1': '1-1 贤明的选择', '1-2': '1-2 致高中恩师的信', '1-3': '1-3 来自日本的邮件',
    '2-1': '2-1 衣服与颜色', '2-2': '2-2 房间与颜色', '2-3': '2-3 信号与颜色',
    '3-1': '3-1 习惯与礼仪', '3-2': '3-2 透明的壳', '课外段': '课外段（五-6）',
}
ORDER = ['1-1', '1-2', '1-3', '2-1', '2-2', '2-3', '3-1', '3-2', '课外段']
# 6 段整段满分译文的中文标题
PARA_TITLE = {
    1: '1-1 贤明的选择（p2）', 2: '1-2 致高中恩师的信（p12）',
    3: '2-2 房间与颜色（p24）', 4: '2-3 信号与颜色（p26）',
    5: '3-1 习惯与礼仪（p29 第 1 段）', 6: '课外段（N3 程度）',
}


def load_paragraphs():
    t = (EX / '最终卷_老师录音校准版_正卷与完整答案.md').read_text(encoding='utf-8')
    sec = t.split('## 五、日译中｜满分译文 ＋ 每段 5 个采分点', 1)[1].split('### 5.1', 1)[0]
    out = []
    for b in re.split(r'(?=^### ［\d］)', sec, flags=re.M):
        m = re.match(r'^### ［(\d)］', b)
        if not m:
            continue
        idx = int(m.group(1))
        jp = re.search(r'^> (.+)$', b, re.M)
        zh = re.search(r'\*\*你写（满分译文）\*\*\s*\n+> (.+)', b)
        assert jp and zh, f'段 {idx} 解析失败'
        out.append((idx, PARA_TITLE[idx], jp.group(1).strip(), zh.group(1).strip()))
    assert len(out) == 6
    return out


def load_sentences():
    t = (EX / '第二部_日译中全句心路.md').read_text(encoding='utf-8')
    out = []
    for b in re.split(r'(?=^\*\*S\d+\*\*　)', t, flags=re.M):
        ms = re.match(r'^\*\*(S\d+)\*\*　（(.+?)）', b)
        if not ms:
            continue
        label = ms.group(2)
        key = label.split(' ')[0]  # 如 '1-1' 或 '课外段'
        jp = re.search(r'^> (.+)$', b, re.M)
        zh = re.search(r'^- \*\*译文\*\*：(.+)$', b, re.M)
        assert jp and zh, f'{ms.group(1)} 解析失败'
        out.append((key, ms.group(1), jp.group(1).strip(), zh.group(1).strip()))
    assert len(out) == 195, f'期望 195 句，实得 {len(out)}'
    return out


def build_md(paras, sents):
    L = ["# 标准满分日译中译文 · 纯中文版", "",
         "> 收录**全部标准满分日译中译文**：第五题 6 段整段满分译文 ＋ 8 篇课文与课外段 195 句逐句满分译文。",
         "> 均采用书面满分标准译文（非老师口语译文），按采分点校准；本 MD/PDF **只给中文**，不附日文原文。",
         "> 需要逐句对照日文原文，请打开配套 SPA：`标准满分日译中译文_逐句对照.html`（每句可展开看日文）。",
         "> 由 `scripts/build_yakuchu_fullmark.py` 生成。", "",
         "## 一、第五题 6 段整段满分译文（考场直接默写）", ""]
    for idx, title, _jp, zh in paras:
        L += [f"### 段 {idx} · {title}", "", zh, ""]
    L += ["## 二、8 篇课文＋课外段 逐句满分译文（195 句）", ""]
    by_key = {k: [] for k in ORDER}
    for key, sno, _jp, zh in sents:
        by_key[key].append((sno, zh))
    for key in ORDER:
        items = by_key[key]
        L += [f"### {CN_NAME[key]}（{len(items)} 句）", ""]
        for i, (_sno, zh) in enumerate(items, 1):
            L.append(f"{i}. {zh}")
        L.append("")
    MD_OUT.write_text("\n".join(L).rstrip() + "\n", encoding='utf-8')
    print("MD  ->", MD_OUT, MD_OUT.stat().st_size, "bytes")


def build_pdf():
    body, toc = base.process(MD_OUT)
    base.PRINT_CSS += """
h1, h2, h3 { break-inside: avoid; page-break-inside: avoid; }
h2, h3 { break-after: avoid; page-break-after: avoid; }
p, li { overflow-wrap: anywhere; }
ol { margin: 0 0 3mm; padding-left: 6mm; }
"""
    base.build_pdf(body, PDF_OUT, TITLE, HEADER)


EXTRA_CSS = r"""
/* 逐句卡片 */
.sent,.para-card{background:color-mix(in srgb,var(--bg) 42%,var(--card));
  border:1px solid var(--line);border-radius:10px;padding:12px 16px;margin:0 0 10px}
.sent{display:flex;flex-wrap:wrap;align-items:baseline;gap:8px}
.sent .no{display:inline-block;font-size:11.5px;font-weight:700;color:var(--accent);
  background:var(--accent-soft);border-radius:99px;padding:1px 9px;flex:0 0 auto}
.sent .zh{font-size:15px;line-height:1.85;flex:1 1 60%}
.para-card .card-head{display:flex;align-items:center;gap:9px;margin-bottom:8px}
.para-card .badge{font-size:11.5px;font-weight:700;color:#fff;background:var(--accent);
  border-radius:99px;padding:2px 10px}
.para-card .ctitle{font-size:13px;color:var(--muted);font-weight:600}
.para-card .zh{font-size:15.5px;line-height:1.95}
details.jp{margin-top:8px;border-top:1px dashed var(--line);padding-top:7px;flex:1 1 100%}
.para-card details.jp{margin-top:10px}
details.jp summary{cursor:pointer;color:var(--muted);font-size:12.5px;user-select:none;
  list-style:none;display:inline-flex;align-items:center;gap:5px}
details.jp summary::-webkit-details-marker{display:none}
details.jp summary::before{content:'▸';color:var(--accent);font-weight:700}
details.jp[open] summary::before{content:'▾'}
details.jp summary:hover{color:var(--accent)}
.jp-txt{margin-top:8px;font-size:14.3px;line-height:1.9;color:var(--why);
  font-family:"Noto Sans CJK SC","Hiragino Sans","Yu Gothic",sans-serif;
  background:color-mix(in srgb,var(--accent-soft) 55%,var(--card));
  border-left:3px solid var(--accent);padding:8px 12px;border-radius:0 7px 7px 0}
html[data-theme="dark"] .jp-txt{color:#a8c0ff}
.content h1{font-size:21px}
.content h2{font-size:17px}
.intro-note{font-size:13.2px;color:var(--muted);line-height:1.75;margin:0 0 16px}
.tool-row{display:flex;gap:8px;flex-wrap:wrap}
"""


def build_spa(paras, sents):
    toc = []
    parts = []

    parts.append('<h1 id="part-a">一、第五题 6 段整段满分译文（考场直接默写）</h1>')
    parts.append('<p class="intro-note">中文为考场可直接默写的满分译文；点「展开日文原文」核对原句。</p>')
    toc.append((1, 'part-a', '一、第五题 6 段整段满分译文'))
    for idx, title, jp, zh in paras:
        pid = f'para-{idx}'
        parts.append(
            f'<div class="para-card" id="{pid}">'
            f'<div class="card-head"><span class="badge">段 {idx}</span><span class="ctitle">{htmlmod.escape(title)}</span></div>'
            f'<div class="zh">{htmlmod.escape(zh)}</div>'
            f'<details class="jp"><summary>展开日文原文</summary><div class="jp-txt">{htmlmod.escape(jp)}</div></details>'
            f'</div>')
        toc.append((3, pid, f'段 {idx} · {title}'))

    parts.append('<h1 id="part-b">二、8 篇课文＋课外段 逐句满分译文（195 句）</h1>')
    parts.append('<p class="intro-note">默认显示中文满分译文，逐句点「展开日文原文」可对照日文原句；支持全文搜索（中文／日文均可）。</p>')
    toc.append((1, 'part-b', '二、8 篇课文＋课外段 逐句满分译文（195 句）'))
    by_key = {k: [] for k in ORDER}
    for key, sno, jp, zh in sents:
        by_key[key].append((sno, jp, zh))
    for key in ORDER:
        items = by_key[key]
        cid = 'ch-' + key.replace('-', '_')
        parts.append(f'<h2 id="{cid}">{htmlmod.escape(CN_NAME[key])}（{len(items)} 句）</h2>')
        toc.append((2, cid, f'{CN_NAME[key]}（{len(items)} 句）'))
        for i, (sno, jp, zh) in enumerate(items, 1):
            sid = f's-{key.replace("-", "_")}-{i}'
            parts.append(
                f'<div class="sent" id="{sid}">'
                f'<span class="no">{i}</span>'
                f'<div class="zh">{htmlmod.escape(zh)}</div>'
                f'<details class="jp"><summary>展开日文原文</summary><div class="jp-txt">{htmlmod.escape(jp)}</div></details>'
                f'</div>')
    body_html = "\n".join(parts)

    toc_html = "\n".join(
        f'<a class="lv{lv}" href="#{id_}">{htmlmod.escape(txt)}</a>'
        for lv, id_, txt in toc
    )
    js = base.SPA_JS.replace(
        "document.getElementById('printBtn').onclick=()=>window.print();",
        """document.getElementById('printBtn').onclick=()=>window.print();
// 全文展开/收起日文
const jpBtn=document.getElementById('jpBtn');
let jpOpen=false;
jpBtn.onclick=()=>{jpOpen=!jpOpen;
  document.querySelectorAll('details.jp').forEach(d=>d.open=jpOpen);
  jpBtn.textContent=jpOpen?'收起全部日文':'展开全部日文';};
// 搜索命中后自动展开所在 details，保证日文命中可见
const _doSearch=doSearch;
document.getElementById('searchInput').addEventListener('input',()=>setTimeout(()=>{
  document.querySelectorAll('.content details.jp').forEach(d=>{if(d.querySelector('mark'))d.open=true;});
},0));
document.getElementById('searchBtn').addEventListener('click',()=>{
  document.querySelectorAll('.content details.jp').forEach(d=>{if(d.querySelector('mark'))d.open=true;});
});"""
    )
    doc = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{htmlmod.escape(TITLE)} · 逐句对照</title>
<style>{base.SPA_CSS}{base.BADGE_CSS}{EXTRA_CSS}</style></head><body>
<div class="progress"><i id="prog"></i></div>
<aside class="sidebar" id="sidebar">
  <div class="brand">
    <h1>标准满分日译中译文<br>逐句对照 · 可展开看日文</h1>
    <div class="sub">书面满分标准译文 · 第五题 6 段＋8 篇课文 195 句</div>
    <div class="stats"><span>整段 6 段</span><span>逐句 195 句</span><span>可展开日文</span></div>
  </div>
  <div class="nav-tools"><input id="navSearch" placeholder="筛选目录…"></div>
  <nav class="nav-scroll"><div class="toc">{toc_html}</div></nav>
</aside>
<div class="backdrop" id="backdrop"></div>
<header class="topbar">
  <button class="btn menu-btn" id="menuBtn">☰ 目录</button>
  <div class="crumb" id="crumb">标准满分日译中译文</div>
  <input class="btn" id="searchInput" placeholder="全文搜索…（中文／日文，回车跳下一处）" style="width:260px">
  <button class="btn" id="searchBtn">查找</button>
  <button class="btn" id="jpBtn">展开全部日文</button>
  <button class="btn" id="themeBtn">🌙 深色</button>
  <button class="btn primary" id="printBtn">打印 / 存 PDF</button>
</header>
<main><div class="wrap"><article class="content">{body_html}</article></div></main>
<button class="to-top" id="toTop" title="回到顶部">↑</button>
<script>{js}</script>
</body></html>"""
    SPA_OUT.write_text(doc, encoding='utf-8')
    print("SPA  ->", SPA_OUT, SPA_OUT.stat().st_size, "bytes,", len(toc), "目录项")


def main():
    paras = load_paragraphs()
    sents = load_sentences()
    print("载入 6 段整段译文 ＋", len(sents), "句逐句译文")
    build_md(paras, sents)
    build_pdf()
    build_spa(paras, sents)


if __name__ == '__main__':
    main()
