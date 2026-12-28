#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 docs_src/final_*.md 编译成单文件 docs/final.html（三档详略 + 自包含）。"""
import re, html, pathlib, json

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = [ROOT / 'docs_src' / f for f in ('final_1.md', 'final_2.md', 'final_3.md')]
WORDS = (ROOT / 'docs_src' / 'words_table.md')
OUT = ROOT / 'docs' / 'final.html'


def inline(t: str) -> str:
    t = html.escape(t, quote=False)
    t = re.sub(r'`([^`]+)`', lambda m: f'<code>{m.group(1)}</code>', t)
    t = re.sub(r'\*\*([^*]+)\*\*', lambda m: f'<strong>{m.group(1)}</strong>', t)
    t = re.sub(r'(?<![*\w])\*([^*\n]+)\*(?!\*)', lambda m: f'<em>{m.group(1)}</em>', t)
    return t


def md_to_html(md: str) -> str:
    lines = md.split('\n')
    out, i, n = [], 0, len(lines)
    while i < n:
        ln = lines[i]
        s = ln.strip()
        if not s:
            i += 1
            continue
        if s.startswith('#### '):
            out.append(f'<h4>{inline(s[5:])}</h4>'); i += 1; continue
        if s.startswith('### '):
            out.append(f'<h3>{inline(s[4:])}</h3>'); i += 1; continue
        if s == '---':
            out.append('<hr>'); i += 1; continue
        if s.startswith('|'):
            rows = []
            while i < n and lines[i].strip().startswith('|'):
                rows.append(lines[i].strip()); i += 1
            cells = [[c.strip() for c in r.strip('|').split('|')] for r in rows]
            cells = [c for c in cells if not re.match(r'^[-: ]+$', ''.join(c))]
            head, body = cells[0], cells[1:]
            th = ''.join(f'<th>{inline(c)}</th>' for c in head)
            tb = ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>' for r in body)
            out.append(f'<div class="tw"><table><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>')
            continue
        if s.startswith('>>'):
            buf = []
            while i < n and lines[i].strip().startswith('>>'):
                buf.append(lines[i].strip()[2:].strip()); i += 1
            txt = ' '.join(x for x in buf if x)
            out.append(f'<blockquote class="q jp"><span class="qi">📖</span><div>{inline(txt)}</div></blockquote>')
            continue
        if s.startswith('>'):
            buf = []
            while i < n and lines[i].strip().startswith('>') and not lines[i].strip().startswith('>>'):
                buf.append(lines[i].strip()[1:].strip()); i += 1
            txt = ' '.join(x for x in buf if x)
            kind = 'oral' if txt.startswith('口述') or '口述：' in txt[:6] else 'say'
            icon = '💬' if kind == 'oral' else '🎙'
            out.append(f'<blockquote class="q {kind}"><span class="qi">{icon}</span><div>{inline(txt)}</div></blockquote>')
            continue
        if re.match(r'^[-*] ', s):
            items = []
            while i < n and re.match(r'^[-*] ', lines[i].strip()):
                items.append(lines[i].strip()[2:]); i += 1
            out.append('<ul>' + ''.join(f'<li>{inline(x)}</li>' for x in items) + '</ul>')
            continue
        if re.match(r'^\d+\.\s', s):
            items = []
            while i < n and re.match(r'^\d+\.\s', lines[i].strip()):
                items.append(re.sub(r'^\d+\.\s', '', lines[i].strip())); i += 1
            out.append('<ol>' + ''.join(f'<li>{inline(x)}</li>' for x in items) + '</ol>')
            continue
        # paragraph
        buf = [s]; i += 1
        while i < n and lines[i].strip() and not re.match(r'^(#{3,4} |[-*] |\d+\.\s|\||>)', lines[i].strip()):
            buf.append(lines[i].strip()); i += 1
        out.append('<p>' + '<br>'.join(inline(x) for x in buf) + '</p>')
    return '\n'.join(out)


def parse_sections():
    text = '\n'.join(p.read_text() for p in SRC)
    words_html = md_to_html(WORDS.read_text())
    text = text.replace('{{WORDS_TABLE}}', '\n@@RAW\n' + words_html + '\n@@ENDRAW\n')
    sections, cur = [], None
    lvl, buf, raw = None, [], False
    for ln in text.split('\n'):
        if ln.startswith('@@SECTION '):
            if cur:
                if lvl: cur[lvl].append(''.join(buf)); buf = []
                sections.append(cur)
            head = ln[len('@@SECTION '):]
            sid, title, icon = [x.strip() for x in head.split('|')]
            cur = {'id': sid, 'title': title, 'icon': icon, 'L1': [], 'L2': [], 'L3': []}
            lvl, buf, raw = None, [], False
            continue
        if ln.startswith('@@L') and ln[3:4] in '123' and len(ln.strip()) == 4:
            if lvl and cur: cur[lvl].append(''.join(buf)); buf = []
            lvl = 'L' + ln[3]
            continue
        if ln.startswith('@@RAW'):
            raw = True; buf.append('<RAW>'); continue
        if ln.startswith('@@ENDRAW'):
            raw = False; buf.append('</RAW>'); continue
        buf.append(ln + '\n')
    if cur:
        if lvl: cur[lvl].append(''.join(buf))
        sections.append(cur)
    for s in sections:
        if lvl: pass
        for k in ('L1', 'L2', 'L3'):
            s[k] = ''.join(s[k])
            # 把 RAW 段原样保留，其它走 markdown
            parts = re.split(r'(<RAW>.*?</RAW>)', s[k], flags=re.S)
            s[k] = ''.join(p.replace('<RAW>', '').replace('</RAW>', '') if p.startswith('<RAW>') else md_to_html(p) for p in parts)
    return sections


CSS = """
:root{color-scheme:only light;--bg:#f5f6fa;--card:#fff;--ink:#1f2430;--muted:#6b7280;--line:#e5e8f0;
--navy:#141a2e;--navy2:#1d2542;--accent:#4f7cff;--accent-soft:#eef3ff;--red:#e5484d;--amber:#f59e0b;--green:#10b981;
--side:280px;--maxw:980px}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{font-family:system-ui,-apple-system,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
background:var(--bg);color:var(--ink);font-size:15.5px;line-height:1.8;-webkit-font-smoothing:antialiased}
.app{display:flex;min-height:100vh}
/* sidebar */
.sidebar{width:var(--side);background:linear-gradient(180deg,var(--navy),var(--navy2));color:#cdd3e6;
position:fixed;inset:0 auto 0 0;display:flex;flex-direction:column;z-index:60}
.brand{padding:20px 18px 14px;border-bottom:1px solid rgba(255,255,255,.08)}
.brand h1{font-size:16.5px;color:#fff;letter-spacing:.4px}
.brand .sub{font-size:11.5px;color:#8b93b2;margin-top:4px;line-height:1.6}
.modes{display:flex;gap:6px;padding:12px 14px 6px}
.modes button{flex:1;padding:8px 0;font-size:12.5px;border-radius:9px;cursor:pointer;border:1px solid rgba(255,255,255,.16);
background:rgba(255,255,255,.05);color:#c3cbe6;font-weight:600;transition:.15s}
.modes button:hover{background:rgba(255,255,255,.12)}
.modes button.on{background:var(--accent);border-color:var(--accent);color:#fff;box-shadow:0 4px 14px rgba(79,124,255,.4)}
.nav-scroll{flex:1;overflow-y:auto;padding:10px 12px 24px}
.nav-scroll::-webkit-scrollbar{width:6px}.nav-scroll::-webkit-scrollbar-thumb{background:rgba(255,255,255,.16);border-radius:99px}
.navitem{display:flex;gap:9px;align-items:center;padding:9px 11px;border-radius:10px;color:#c9d0e6;font-size:13.5px;
cursor:pointer;border:1px solid transparent;margin-bottom:3px;transition:.15s}
.navitem:hover{background:rgba(255,255,255,.07)}
.navitem.on{background:linear-gradient(90deg,rgba(79,124,255,.34),rgba(79,124,255,.12));border-color:rgba(79,124,255,.5);color:#fff}
.navitem .ic{width:20px;text-align:center;font-size:14px}
.side-foot{padding:12px 16px 18px;border-top:1px solid rgba(255,255,255,.08);font-size:11px;color:#7f88ab;line-height:1.7}
.side-foot a{color:#9db4ff;text-decoration:none}
/* main */
.main{flex:1;margin-left:var(--side);min-width:0}
.topbar{position:sticky;top:0;z-index:40;background:rgba(245,246,250,.92);backdrop-filter:blur(10px);
border-bottom:1px solid var(--line);padding:12px 28px;display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.topbar .ttl{font-weight:700;font-size:15px}
.topbar .badge{font-size:11.5px;background:var(--accent-soft);color:#3556c9;border:1px solid #d3e0ff;padding:2.5px 9px;border-radius:99px;font-weight:600}
.search{margin-left:auto;display:flex;align-items:center;gap:7px;background:#fff;border:1px solid var(--line);
border-radius:10px;padding:7px 11px;min-width:210px}
.search input{border:0;outline:0;font-size:13px;width:100%;background:transparent;color:var(--ink)}
.wrap{max-width:var(--maxw);margin:0 auto;padding:26px 28px 90px}
.hero{background:linear-gradient(135deg,#1b2340,#2b3a6b);color:#e9eeff;border-radius:18px;padding:26px 28px;margin-bottom:26px;
box-shadow:0 12px 34px rgba(24,33,66,.18);position:relative;overflow:hidden}
.hero:after{content:"";position:absolute;right:-60px;top:-60px;width:220px;height:220px;border-radius:50%;
background:radial-gradient(circle,rgba(79,124,255,.5),transparent 70%)}
.hero h2{font-size:22px;letter-spacing:.5px;margin-bottom:8px}
.hero p{font-size:13.5px;color:#b9c4e6;line-height:1.85}
.hero .kpis{display:flex;gap:10px;flex-wrap:wrap;margin-top:16px}
.kpi{background:rgba(255,255,255,.09);border:1px solid rgba(255,255,255,.16);border-radius:11px;padding:9px 14px;font-size:12.5px}
.kpi b{display:block;color:#fff;font-size:16px;font-weight:700}
section.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:24px 26px;margin-bottom:22px;
box-shadow:0 1px 2px rgba(16,24,40,.04);scroll-margin-top:80px}
section.card>h2{font-size:19px;display:flex;align-items:center;gap:10px;margin-bottom:6px}
section.card>h2 .ic{font-size:18px}
.card .hint{font-size:12.5px;color:var(--muted);margin-bottom:14px}
.lvl{border-top:1px dashed var(--line);padding-top:16px;margin-top:16px}
.lvl:first-of-type{border-top:0;padding-top:0;margin-top:8px}
.lvl-tag{display:inline-flex;align-items:center;gap:6px;font-size:11.5px;font-weight:700;letter-spacing:.4px;
padding:3px 10px;border-radius:99px;margin-bottom:12px}
.lvl-tag.L1{background:#fdecec;color:#c0353a;border:1px solid #f7cfd0}
.lvl-tag.L2{background:var(--accent-soft);color:#3556c9;border:1px solid #d3e0ff}
.lvl-tag.L3{background:#eefaf3;color:#0b7a55;border:1px solid #c8eeda}
h3{font-size:16px;margin:20px 0 9px;padding-left:11px;border-left:4px solid var(--accent);line-height:1.5}
h4{font-size:14.5px;margin:15px 0 6px;color:#2c3550}
p{margin:9px 0}
ul,ol{margin:8px 0 8px 22px}li{margin:4px 0}
strong{font-weight:700;color:#111827}
em{font-style:normal;color:#b45309;font-weight:600}
code{background:#f1f3f9;border:1px solid #e3e7f2;border-radius:5px;padding:1px 5px;font-size:13px;
font-family:ui-monospace,SFMono-Regular,Menlo,monospace;color:#3a4a7a}
hr{border:0;border-top:1px solid var(--line);margin:16px 0}
.tw{overflow-x:auto;margin:12px 0;border:1px solid var(--line);border-radius:12px}
table{border-collapse:collapse;width:100%;font-size:13.5px;background:#fff}
th{background:#f6f8fd;text-align:left;font-weight:700;color:#33406a;padding:9px 11px;border-bottom:1px solid var(--line);white-space:nowrap}
td{padding:8px 11px;border-bottom:1px solid #eef0f6;vertical-align:top}
td:first-child,th:first-child{white-space:nowrap}
tr:last-child td{border-bottom:0}
tbody tr:hover{background:#fafbff}
blockquote.q{display:flex;gap:10px;background:#f8faff;border:1px solid #e4eaff;border-left:4px solid var(--accent);
border-radius:0 10px 10px 0;padding:12px 14px;margin:12px 0;font-size:13.8px;color:#2b3559}
blockquote.q.jp{background:#fbfbfd;border-color:#e7e9f2;border-left-color:#8e9ab5;color:#2a3247}
blockquote.q.oral{background:#fffaf0;border-color:#fbe4b8;border-left-color:var(--amber);color:#5c4416}
blockquote.q .qi{flex:0 0 auto}
/* 详略控制 */
body[data-mode="1"] .L2,body[data-mode="1"] .L3{display:none}
body[data-mode="2"] .L3{display:none}
body[data-mode="2"] .lvl.L2 .lvl-tag,body[data-mode="1"] .lvl.L1 .lvl-tag{display:none}
.mode-note{font-size:12px;color:var(--muted);margin-top:10px}
.hidden{display:none!important}
.foot{max-width:var(--maxw);margin:0 auto;padding:0 28px 60px;font-size:12px;color:var(--muted);line-height:1.9}
/* responsive */
.mob-modes{display:none;gap:5px;margin-left:auto}
.mob-modes button{padding:6px 10px;font-size:12px;font-weight:600;border-radius:8px;cursor:pointer;
border:1px solid var(--line);background:#fff;color:#4a5470}
.mob-modes button.on{background:var(--accent);border-color:var(--accent);color:#fff}
.burger{display:none}
@media(max-width:900px){
 .sidebar{transform:translateX(-100%);transition:.25s;width:270px}
 .sidebar.open{transform:none;box-shadow:0 0 40px rgba(0,0,0,.4)}
 .main{margin-left:0}
 .mob-modes{display:flex}
 .burger{display:inline-flex;align-items:center;gap:6px;background:#fff;border:1px solid var(--line);border-radius:9px;
 padding:7px 11px;font-size:13px;cursor:pointer;font-weight:600;color:var(--ink)}
 .wrap{padding:18px 14px 70px}section.card{padding:18px 15px;border-radius:13px}
 .hero{padding:20px 18px;border-radius:14px}.hero h2{font-size:18px}
 .topbar{padding:10px 14px;gap:8px}.search{margin-left:0;width:100%;min-width:0}
 h3{font-size:15px}
}
@media print{.sidebar,.topbar,.modes,.mob-modes{display:none;gap:5px;margin-left:auto}
.mob-modes button{padding:6px 10px;font-size:12px;font-weight:600;border-radius:8px;cursor:pointer;
border:1px solid var(--line);background:#fff;color:#4a5470}
.mob-modes button.on{background:var(--accent);border-color:var(--accent);color:#fff}
.burger{display:none}.main{margin:0}body{background:#fff}
section.card{box-shadow:none;border:0;padding:0;margin-bottom:18px}.hero{color:#111;background:#f0f3fb}
body[data-mode="2"] .L3,body[data-mode="1"] .L2,body[data-mode="1"] .L3{display:block!important}}
"""

JS = """
const body=document.body, nav=document.getElementById('nav');
const btns=[...document.querySelectorAll('button[data-m]')];
function setMode(m){
  body.dataset.mode=m;localStorage.setItem('finalMode',m);
  btns.forEach(b=>b.classList.toggle('on',b.dataset.m===m));
}
btns.forEach(b=>b.onclick=()=>setMode(b.dataset.m));
setMode(localStorage.getItem('finalMode')||'2');
document.addEventListener('keydown',e=>{
  if(e.target.tagName==='INPUT')return;
  if('123'.includes(e.key))setMode(e.key);
});
// nav click
document.querySelectorAll('.navitem').forEach(a=>{
  a.onclick=()=>{
    const el=document.getElementById(a.dataset.to);
    if(el)el.scrollIntoView({behavior:'smooth',block:'start'});
    nav.classList.remove('open');
    document.querySelectorAll('.navitem').forEach(x=>x.classList.remove('on'));
    a.classList.add('on');
  };
});
// scroll spy
const secs=[...document.querySelectorAll('section.card')];
const io=new IntersectionObserver(es=>{
  es.forEach(e=>{if(e.isIntersecting){
    document.querySelectorAll('.navitem').forEach(x=>x.classList.toggle('on',x.dataset.to===e.target.id));
  }});
},{rootMargin:'-45% 0px -50% 0px'});
secs.forEach(s=>io.observe(s));
// burger
const bg=document.getElementById('burger');
if(bg)bg.onclick=()=>nav.classList.toggle('open');
// search
const q=document.getElementById('q');
q.oninput=()=>{
  const v=q.value.trim().toLowerCase();
  document.querySelectorAll('.navitem').forEach(x=>{
    const s=document.getElementById(x.dataset.to);
    const hit=!v||(s&&s.textContent.toLowerCase().includes(v));
    x.classList.toggle('hidden',!hit);
  });
};
"""


def build():
    sections = parse_sections()
    nav, cards = [], []
    for i, s in enumerate(sections, 1):
        nav.append(f'<div class="navitem" data-to="{s["id"]}"><span class="ic">{s["icon"]}</span><span>{s["title"]}</span></div>')
        blocks = []
        for lv, name in (('L1', '速记 · 只看结论'), ('L2', '标准 · 题目＋答案'), ('L3', '深入 · 老师原话／出题依据')):
            if s[lv].strip():
                blocks.append(f'<div class="lvl {lv}"><span class="lvl-tag {lv}">{name}</span>{s[lv]}</div>')
        cards.append(f'<section class="card" id="{s["id"]}"><h2><span class="ic">{s["icon"]}</span>{html.escape(s["title"])}</h2>'
                     f'{"".join(blocks)}</section>')
    doc = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="color-scheme" content="only light">
<title>期末最终卷 · 全解（速记／标准／深入）</title>
<style>{CSS}</style></head>
<body data-mode="2">
<div class="app">
<aside class="sidebar" id="nav">
  <div class="brand">
    <h1>期末最终卷 · 全解</h1>
    <div class="sub">日语泛读 1 ｜ 12/31 14:30–16:00<br>录音＋课本逐页核对版</div>
  </div>
  <div class="modes">
    <button data-m="1">速记</button><button data-m="2">标准</button><button data-m="3">深入</button>
  </div>
  <div class="nav-scroll">{''.join(nav)}</div>
  <div class="side-foot">
    证据：老师录音 80:15–83:30（抢救段）＋课本扫描页<br>
    <a href="index.html">← 返回复习计划</a> · <a href="kaochang.html">考场速写本</a>
  </div>
</aside>
<div class="main">
  <div class="topbar">
    <button class="burger" id="burger">☰ 目录</button>
    <span class="ttl">期末最终卷 · 全解</span>
    <span class="badge">按 1 / 2 / 3 切换详略</span>
    <div class="mob-modes"><button data-m="1">速记</button><button data-m="2">标准</button><button data-m="3">深入</button></div>
    <div class="search"><span>🔍</span><input id="q" placeholder="搜索：保つ、のに、湿っぽく…"></div>
  </div>
  <div class="wrap">
    <div class="hero">
      <h2>12/31 14:30–16:00 · 90 分钟 · 100 分</h2>
      <p>一 读音 5 ＋ 二 汉字 5 ＋ 三 语法 20 ＋ 四 中译日 30 ＋ 五 日译中 30 ＋ 六 课外読解 10。<br>
      每一题都能追到老师原话的时间戳与课本的印刷页（印刷页＝PDF 页−10）；翻译题给参考译文，并优先列出老师口述过的中文。</p>
      <div class="kpis">
        <div class="kpi"><b>60 分</b>四五题先写</div>
        <div class="kpi"><b>41 题</b>全题覆盖</div>
        <div class="kpi"><b>74 词</b>一/二题词池</div>
        <div class="kpi"><b>55 变体</b>语法挖空</div>
        <div class="kpi"><b>≈88 分</b>押题天花板</div>
      </div>
    </div>
    {''.join(cards)}
  </div>
  <div class="foot">
    本页为单文件自包含页面（无外部资源）。资料来源：老师复习课录音转写（含 80:15–83:30 降噪抢救段）、
    《日语泛读教程 1》实物扫描页、以及仓库内 19 份逐题溯源文档。<br>
    「老师原话」为降噪＋多语言交叉校正后的语句；标 🎙 的是老师讲授原话，标 💬 的是老师口述的中文对译。
  </div>
</div>
</div>
<script>{JS}</script>
</body></html>"""
    OUT.write_text(doc)
    print('wrote', OUT, len(doc.encode()), 'bytes; sections', len(sections))


if __name__ == '__main__':
    build()
