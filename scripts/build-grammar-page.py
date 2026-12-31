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
/* ── 逐句：点日文看满分译文 ── */
.gm{margin:14px 0 20px;border:1px solid #e4eaf3;border-radius:12px;padding:10px 12px 4px;background:#fff}
.gm-h{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin:0 0 4px;font-size:12.3px;color:#6b7784}
.gm-s{background:#eaf0ff;color:#2f6fed;border-radius:6px;padding:1px 7px;font-weight:700;font-size:12px}
.gm-l{font-weight:600;color:#4c5872}
.gm-hint{color:#a9b3c1;font-size:11.8px}
.gm.done .gm-hint{color:#2e8b57}
.gm-jp{cursor:pointer;margin:6px 0 !important;background:#f5f8fb;border-left:3px solid #7fa6c8;border-radius:6px;
  padding:9px 12px !important;transition:background .15s,border-color .15s;position:relative}
.gm-jp:hover{background:#eaf2ff;border-left-color:var(--accent)}
.gm-jp:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.gm-jp::after{content:'👆 点我看译文';position:absolute;right:9px;bottom:3px;font-size:11px;color:#b3c0d2}
.gm.done .gm-jp::after{content:'✔ 已看译文';color:#7fae93}
.gm-tr{margin:6px 0 8px;background:#fffaf0;border:1px solid #f0dcae;border-left:4px solid #d8a94a;
  border-radius:8px;padding:8px 12px;animation:gmIn .18s ease-out}
@keyframes gmIn{from{opacity:0;transform:translateY(-3px)}to{opacity:1;transform:none}}
.gm-trtag{font-size:11.5px;font-weight:700;color:#97721f;margin-bottom:2px}
.gm-trtxt{color:#1f2735;line-height:1.85}
.gm-tools{margin:10px 0 4px;padding:9px 10px;border:1px solid #2c3a55;border-radius:10px;background:rgba(47,111,237,.1)}
.gm-tools .cnt{font-size:12.3px;color:#cfdaf0;margin-bottom:6px}
.gm-tools .cnt b{color:#ffd479}
.gm-tools .btns{display:flex;gap:6px;flex-wrap:wrap}
.gm-tools button{border:1px solid #3b4b6d;background:#182238;color:#cdd9f0;border-radius:8px;
  padding:6px 9px;font-size:12px;cursor:pointer;font-family:inherit}
.gm-tools button:hover{border-color:var(--accent);color:#fff}
@media (max-width:900px){
  .gm-jp::after{position:static;display:block;text-align:right;margin-top:2px}
}
@media print{
  #side,.top{display:none} #main{margin:0;box-shadow:none;max-width:none;padding:0}
  .gm-tr[hidden]{display:block !important}   /* 打印时译文一定要出来 */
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
/* ── 逐句：点日文句子 → 展开/收起「标准满分译文」（进度存本地，修复缓存时保留） ── */
const GM_KEY = 'gj_gm_seen';
let gmSeen = new Set();
try{ gmSeen = new Set(JSON.parse(localStorage.getItem(GM_KEY)||'[]')); }catch(e){ gmSeen = new Set(); }
const gmBoxes = [...document.querySelectorAll('.gm')];
function gmSave(){ try{ localStorage.setItem(GM_KEY, JSON.stringify([...gmSeen])); }catch(e){} }
function gmCount(){
  const el = document.getElementById('gmSeen');
  if(el) el.textContent = gmSeen.size + ' / ' + gmBoxes.length;
}
function gmApply(box, show, remember){
  const tr = box.querySelector('.gm-tr'), jp = box.querySelector('.gm-jp');
  if(!tr || !jp) return;
  tr.hidden = !show;
  box.classList.toggle('done', show);
  jp.setAttribute('aria-expanded', show ? 'true' : 'false');
  jp.setAttribute('aria-label', show ? '收起这一句的满分译文' : '展开这一句的满分译文');
  if(remember){ if(show) gmSeen.add(box.dataset.key); else gmSeen.delete(box.dataset.key); gmSave(); gmCount(); }
}
gmBoxes.forEach(box=>{
  const jp = box.querySelector('.gm-jp');
  if(!jp) return;
  const toggle = ()=>{ const tr = box.querySelector('.gm-tr'); gmApply(box, tr.hidden, true); };
  jp.addEventListener('click', toggle);
  jp.addEventListener('keydown', e=>{ if(e.key==='Enter' || e.key===' '){ e.preventDefault(); toggle(); } });
  if(gmSeen.has(box.dataset.key)) gmApply(box, true, false);   /* 上次看过 → 自动展开 */
});
gmCount();
document.getElementById('gmAll').onclick=()=>{ gmBoxes.forEach(b=>{ gmApply(b,true,false);
  const tr=b.querySelector('.gm-tr'); if(tr) gmSeen.add(b.dataset.key); }); gmSave(); gmCount(); };
document.getElementById('gmNone').onclick=()=>{ gmBoxes.forEach(b=>{ gmApply(b,false,false); gmSeen.delete(b.dataset.key); });
  gmSave(); gmCount(); };
document.getElementById('gmReset').onclick=()=>{ if(!confirm('清空「已看译文」进度？译文本身不会删除。')) return;
  gmSeen.clear(); gmSave(); gmBoxes.forEach(b=>gmApply(b,false,false)); gmCount(); };
/* 深链：grammar.html?gm=S12 → 滚到该句并展开（找不到就忽略） */
const qgm = new URLSearchParams(location.search).get('gm');
if(qgm){
  const box = gmBoxes.find(b=>(b.dataset.key||'').toUpperCase().endsWith('#'+qgm.toUpperCase()));
  if(box){ gmApply(box,true,true); box.scrollIntoView({block:'center'}); }
}
document.getElementById('printBtn').onclick=()=>window.print();
"""


# ---- 逐句「点句子看满分译文」：把 <blockquote>日文</blockquote> + <li>译文</li>
#      合成一个可点击的句子块（译文默认收起，做自测；内容一字不删，只是换个位置放） ----
SENT_BLOCK = re.compile(
    r'<p><strong>S(\d+)</strong>　（(.+?) 第 (\d+) 句）</p>\s*'
    r'<blockquote>\s*<p>(.*?)</p>\s*</blockquote>\s*<ul>(.*?)</ul>', re.S)
TR_LI = re.compile(r'<li><strong>译文</strong>：(.*?)</li>\s*', re.S)
n_click = 0
def _mk_sent(m):
    global n_click
    no, label, idx, jp, ul = m.group(1), m.group(2).strip(), m.group(3), m.group(4), m.group(5)
    tr = TR_LI.search(ul)
    if not tr:                                   # 没有译文就原样返回（不制造空面板）
        return m.group(0)
    trtxt = tr.group(1).strip()
    ul2 = TR_LI.sub('', ul)                      # 译文从列表里挪走，其余（切块/心路）保留
    n_click += 1
    key = f'{label}#S{no}'
    return (f'<div class="gm" data-key="{html.escape(key)}" data-lbl="{html.escape(label)} 第 {idx} 句">'
            f'<div class="gm-h"><span class="gm-s">S{no}</span>'
            f'<span class="gm-l">{html.escape(label)} 第 {idx} 句</span>'
            f'<span class="gm-hint">点句子看满分译文</span></div>'
            f'<blockquote class="gm-jp" role="button" tabindex="0" aria-expanded="false" '
            f'aria-label="展开这一句的满分译文">{jp}</blockquote>'
            f'<div class="gm-tr" hidden><div class="gm-trtag">✅ 标准满分译文</div>'
            f'<div class="gm-trtxt">{trtxt}</div></div>'
            f'<ul>{ul2}</ul></div>')
body = SENT_BLOCK.sub(_mk_sent, body)
print('可点句子块：', n_click)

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
  <div class="gm-tools">
    <div class="cnt">满分译文自测：已看 <b id="gmSeen">0 / 195</b> 句</div>
    <div class="btns">
      <button id="gmAll">全部展开</button>
      <button id="gmNone">全部收起</button>
      <button id="gmReset">重置进度</button>
    </div>
  </div>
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
