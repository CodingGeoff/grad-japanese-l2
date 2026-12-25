#!/usr/bin/env python3
"""把《期末日语满分全书》Markdown 预渲染成可离线使用的独立网页 docs/grammar.html
（左侧可折叠目录 + 全文搜索 + 打印）——不依赖任何外部 CDN，沙箱预览亦可用。
"""
import json, re, pathlib, html
import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "考试" / "期末日语满分全书_语法+日译中.md"
OUT = ROOT / "docs" / "grammar.html"

md_text = SRC.read_text(encoding="utf-8")
md = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists", "attr_list", "md_in_html", "toc"],
                       extension_configs={"toc": {"toc_depth": "2-3", "permalink": False}})
body = md.convert(md_text)
toc_items = md.toc_tokens

# ---- 章节索引：按 h1/h2 切块，供全文搜索 ----
chunks = []
parts = re.split(r'(?=<h[12] )', body)
for p in parts:
    m = re.match(r'<h([12]) id="([^"]+)"[^>]*>(.*?)</h\1>', p, re.S)
    if not m:
        if chunks:
            chunks[-1]["text"] += " " + re.sub(r"<[^>]+>", " ", p)
        continue
    lvl, hid, title = m.group(1), m.group(2), re.sub(r"<[^>]+>", "", m.group(3))
    chunks.append({"id": hid, "t": title.strip(), "lvl": int(lvl), "text": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", p))})
# 句级索引（S1..S195）：把每句映射到它所在的章（h2），点结果即可跳到该章
h2s = [(t["id"], t["name"]) for t in toc_items if t["level"] == 2]
def chapter_of(label):
    for hid, name in h2s:
        if label.strip() and label.strip() in name:
            return hid
    return h2s[0][0]
sent_idx = []
for m in re.finditer(r'\*\*S(\d+)\*\*\s*（(.+?)第 (\d+) 句）\s*\n+>\s*(.+)', md_text):
    n, label, _, jp = m.group(1), m.group(2), m.group(3), m.group(4).strip()
    sent_idx.append({"id": chapter_of(label), "t": f"S{n} {jp[:44]}", "label": label.strip()})
for i, c in enumerate(chunks):
    c["i"] = i

CSS = """
:root{--bg:#0f1420;--side:#161d2c;--card:#fff;--ink:#1b2230;--muted:#6b7784;--accent:#2f6fed;--line:#dde3ea}
*{box-sizing:border-box}
body{margin:0;background:#eef1f5;color:var(--ink);font-family:"Noto Serif CJK SC","Noto Serif SC",serif;font-size:15.5px;line-height:1.85}
a{color:var(--accent);text-decoration:none}
#side{position:fixed;top:0;left:0;width:310px;height:100vh;background:var(--side);color:#cdd6ea;overflow-y:auto;padding:18px 14px 60px;z-index:20}
#side h1{font-size:15px;margin:0 0 4px;color:#fff;letter-spacing:.02em;line-height:1.5}
#side .sub{font-size:12px;color:#8b9ab5;margin-bottom:14px}
#q{width:100%;padding:9px 11px;border-radius:10px;border:1px solid #2c3a55;background:#0d1320;color:#e6ecf7;font-size:13.5px;outline:none}
#q:focus{border-color:var(--accent)}
#res{margin:8px 0 14px}
.res{display:block;padding:7px 9px;border-radius:9px;font-size:12.5px;color:#b9c6e0;cursor:pointer;border:1px solid transparent;line-height:1.5}
.res:hover{background:#1e2946;border-color:#31456b;color:#fff}
.res b{color:#ffd479;font-weight:700}
.toc a{display:block;padding:6px 9px;border-radius:8px;font-size:13px;color:#b8c4dc;line-height:1.45}
.toc a.l1{margin-top:10px;font-weight:700;color:#fff;background:rgba(47,111,237,.22);border:1px solid rgba(47,111,237,.45)}
.toc a.l2{padding-left:16px;font-size:12.5px;color:#a7b4cd}
.toc a:hover{background:#1e2946;color:#fff}
.toc a.on{background:rgba(47,111,237,.4);color:#fff}
.foot{margin-top:16px;border-top:1px solid rgba(255,255,255,.1);padding-top:12px;display:flex;flex-direction:column;gap:6px}
.foot a{font-size:12.2px;color:#9db2d6;padding:6px 9px;border-radius:8px;background:rgba(255,255,255,.04)}
.foot a:hover{background:#1e2946;color:#fff}
#main{margin-left:310px;padding:34px 40px 90px;max-width:1000px;background:var(--card);min-height:100vh;box-shadow:0 0 40px rgba(20,30,50,.08)}
#main h1{font-size:25px;border-bottom:3px solid var(--accent);padding-bottom:10px;margin:34px 0 18px}
#main h2{font-size:19px;margin:34px 0 14px;padding:8px 12px;background:#f2f6fc;border-left:5px solid var(--accent);border-radius:4px;scroll-margin-top:16px}
#main h3{font-size:16.5px;margin:24px 0 10px;color:#1c3d6e;border-left:4px solid #c8a45c;padding-left:10px;scroll-margin-top:16px}
#main blockquote{margin:10px 0;padding:10px 14px;background:#f5f8fb;border-left:3px solid #7fa6c8;color:#25303f;border-radius:4px}
#main blockquote p{margin:4px 0}
#main table{border-collapse:collapse;width:100%;margin:12px 0 18px;font-size:13.2px;line-height:1.6}
#main th,#main td{border:1px solid #c9d2dc;padding:6px 9px;vertical-align:top}
#main th{background:#e7eef7;color:#16294a;font-weight:700}
#main tbody tr:nth-child(even){background:#fafbfd}
#main code{background:#eef1f5;padding:1px 5px;border-radius:4px;font-size:13px;color:#16324f}
#main strong{color:#a3231a}
#main hr{border:0;border-top:1px solid var(--line);margin:26px 0}
.top{position:fixed;right:18px;bottom:18px;display:flex;gap:8px;z-index:30}
.top button{border:0;background:var(--accent);color:#fff;padding:10px 13px;border-radius:99px;font-size:13px;cursor:pointer;box-shadow:0 8px 20px rgba(47,111,237,.35);font-family:inherit}
.hit{background:#fff2b8;transition:background .6s}
@media (max-width:900px){
  #side{position:static;width:auto;height:auto}
  #main{margin-left:0;padding:18px 14px 70px;box-shadow:none}
  body{font-size:15px}
}
@media print{
  #side,.top{display:none} #main{margin:0;box-shadow:none;max-width:none;padding:0}
  #main h2{page-break-after:avoid} #main table{page-break-inside:auto}
}
"""

JS = """
const IDX = __IDX__;
const SENT = __SENT__;
const q = document.getElementById('q'), res = document.getElementById('res');
const tocLinks = [...document.querySelectorAll('.toc a')];
function snip(txt, pos){ const s = Math.max(0, pos-30); return txt.slice(s, s+90); }
function search(){
  const v = q.value.trim(); res.innerHTML='';
  if(!v) return;
  const out=[];
  // 句级优先（S12 / S45）
  const sv = v.toUpperCase();
  SENT.forEach(s=>{ if(s.t.toUpperCase().includes(sv)) out.push({id:s.id,t:s.t,kind:'句'}); });
  IDX.forEach(c=>{
    const i = c.text.indexOf(v);
    if(i>=0) out.push({id:c.id, t:c.t, kind:'节', snip:snip(c.text,i)});
  });
  out.slice(0,60).forEach(o=>{
    const a=document.createElement('a'); a.className='res'; a.href='#'+o.id;
    a.innerHTML = '<b>['+o.kind+']</b> '+o.t + (o.snip? '<br><span style="opacity:.8">'+o.snip+'</span>':'');
    a.onclick=()=>{ q.value=''; res.innerHTML=''; };
    res.appendChild(a);
  });
  if(!out.length) res.innerHTML='<div class="res">没有匹配（试试「のに」「てしまう」「S45」）</div>';
}
q.addEventListener('input', search);
// 深链：grammar.html?q=のに —— 从「日译中心路」页的语法延伸 chips 跳进来
const QP = new URLSearchParams(location.search).get('q');
if(QP){ q.value = QP; search(); }
// 滚动高亮当前章节
const obs = new IntersectionObserver(es=>{
  es.forEach(e=>{ if(e.isIntersecting){
    tocLinks.forEach(a=>a.classList.toggle('on', a.getAttribute('href')==='#'+e.target.id));
  }});
},{rootMargin:'-10% 0px -80% 0px'});
document.querySelectorAll('#main h1,#main h2').forEach(h=>obs.observe(h));
document.getElementById('toTop').onclick=()=>window.scrollTo({top:0,behavior:'smooth'});
document.getElementById('printBtn').onclick=()=>window.print();
"""


def toc_html():
    out = []
    for t in toc_items:
        name = t["name"]
        if t["level"] == 1:
            out.append(f'<a class="l1" href="#{t["id"]}">{name}</a>')
        else:
            out.append(f'<a class="l2" href="#{t["id"]}">{name}</a>')
    return "\n".join(out)


page = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>期末日语满分全书 · 语法＋日译中</title>
<style>{CSS}</style></head><body>
<aside id="side">
  <h1>📘 期末日语满分全书</h1>
  <div class="sub">语法 50 点 ＋ 日译中 195 句 · 2026-12-31 期末<br>句号 S1–S34 按篇内编号</div>
  <input id="q" placeholder="搜索：のに / てしまう / S12">
  <div id="res"></div>
  <nav class="toc">
  {toc_html()}
  </nav>
  <div class="foot">
    <a href="index.html">🏠 首页 · 24 天复习</a>
    <a href="yakuchu.html">🈶 日译中心路（老师点名五段）</a>
  </div>
</aside>
<main id="main">{body}</main>
<div class="top">
  <button id="toTop">↑ 顶部</button>
  <button id="printBtn">🖨 打印</button>
</div>
<script>{JS.replace("__IDX__", json.dumps(chunks, ensure_ascii=False)).replace("__SENT__", json.dumps(sent_idx, ensure_ascii=False))}</script>
</body></html>
"""
OUT.write_text(page, encoding="utf-8")
print("->", OUT, len(page), "bytes;", len(chunks), "节;", len(sent_idx), "句索引")
