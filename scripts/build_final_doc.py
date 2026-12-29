#!/usr/bin/env python3
"""把「复习课最终定稿」Markdown 生成一份美观的 HTML SPA 和一份 A4 PDF。
用法: python3 scripts/build_final_doc.py <输入.md> <输出.html> <输出.pdf>
"""
import sys, pathlib, re, html as htmlmod
import markdown
from markdown.extensions.toc import TocExtension
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

BADGE_CSS = """
/* ===== 三件套语义高亮 ===== */
.q-card { position: relative; }
.tag { display:inline-block; font-size:.78em; font-weight:700; padding:.08em .5em;
  border-radius:4px; margin-right:.4em; vertical-align:baseline; letter-spacing:.02em; }
.t-why  { background:#eef3ff; color:#2b52b0; border:1px solid #c9d8ff; }
.t-ans  { background:#eaf7ef; color:#137a45; border:1px solid #bfe6cf; }
.t-exp  { background:#fff5e8; color:#a85a00; border:1px solid #f6d8ad; }
.t-q    { background:#f2f0ff; color:#5b3fc4; border:1px solid #dcd4ff; }
.t-pick { background:#fdeef0; color:#b4233b; border:1px solid #f6ccd3; }
.grade { display:inline-block; font-size:.74em; font-weight:700; padding:.06em .45em;
  border-radius:99px; vertical-align:middle; }
.g-A { background:#e6f5ec; color:#137a45; }
.g-B { background:#fff3e0; color:#a85a00; }
.g-C { background:#eceff3; color:#5c6672; }
"""

SPA_CSS = r"""
:root{
  color-scheme: light;
  --bg:#f5f6fa; --card:#ffffff; --ink:#1f2633; --muted:#667085; --line:#e6e8ef;
  --navy:#141a2e; --navy2:#1e2742; --accent:#4668e8; --accent-soft:#eef2ff;
  --why:#2b52b0; --ans:#137a45; --exp:#a85a00; --gold:#c99a3a;
  --side-w:310px; --top-h:58px;
}
html[data-theme="dark"]{
  color-scheme: dark;
  --bg:#11151f; --card:#1a2030; --ink:#e5e9f2; --muted:#9aa4b8; --line:#2c3448;
  --navy:#0c1018; --navy2:#141a28; --accent:#7c9bff; --accent-soft:#1d2740;
  --why:#93b0ff; --ans:#5fd49a; --exp:#f0b566; --gold:#e0b45e;
}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth;scroll-padding-top:calc(var(--top-h) + 14px)}
body{font-family:"Noto Sans SC","Noto Sans CJK SC","Microsoft YaHei","Hiragino Sans GB",system-ui,sans-serif;
  background:var(--bg);color:var(--ink);font-size:15.5px;line-height:1.8;-webkit-font-smoothing:antialiased}
.app{display:flex;min-height:100vh}

/* ---------- 侧栏 ---------- */
.sidebar{width:var(--side-w);background:linear-gradient(180deg,var(--navy),var(--navy2));
  color:#cdd4e6;position:fixed;inset:0 auto 0 0;display:flex;flex-direction:column;z-index:40;
  border-right:1px solid rgba(255,255,255,.06)}
.brand{padding:20px 20px 15px;border-bottom:1px solid rgba(255,255,255,.08)}
.brand h1{font-size:16px;color:#fff;font-weight:700;line-height:1.45;letter-spacing:.3px}
.brand .sub{font-size:11.5px;color:#8b95b4;margin-top:6px;line-height:1.5}
.brand .stats{display:flex;gap:6px;margin-top:11px;flex-wrap:wrap}
.brand .stats span{font-size:10.5px;background:rgba(255,255,255,.09);border:1px solid rgba(255,255,255,.1);
  padding:2px 8px;border-radius:99px;color:#c8d1ea}
.nav-tools{padding:11px 14px 8px;border-bottom:1px solid rgba(255,255,255,.07)}
.nav-tools input{width:100%;padding:8px 11px;border-radius:9px;border:1px solid rgba(255,255,255,.14);
  background:rgba(255,255,255,.07);color:#fff;font-size:13px;outline:none}
.nav-tools input::placeholder{color:#8b95b4}
.nav-tools input:focus{border-color:#7c9bff;background:rgba(255,255,255,.11)}
.nav-scroll{flex:1;overflow-y:auto;padding:10px 10px 26px;scrollbar-width:thin}
.nav-scroll::-webkit-scrollbar{width:6px}
.nav-scroll::-webkit-scrollbar-thumb{background:rgba(255,255,255,.16);border-radius:99px}
.toc a{display:block;color:#bcc5dd;text-decoration:none;padding:6px 10px;border-radius:8px;
  font-size:13px;line-height:1.45;margin:1px 0;transition:.15s;border-left:2px solid transparent}
.toc a:hover{background:rgba(255,255,255,.07);color:#fff}
.toc a.active{background:rgba(124,155,255,.2);color:#fff;border-left-color:#7c9bff;font-weight:600}
.toc a.lv1{font-weight:700;color:#fff;margin-top:8px;font-size:13.5px;
  background:rgba(255,255,255,.05);padding:8px 10px}
.toc a.lv1:first-child{margin-top:0}
.toc a.lv2{padding-left:20px;font-size:12.8px;color:#aeb9d6}
.toc a.lv3{padding-left:32px;font-size:12.2px;color:#8f9bbd}
.toc a.hide{display:none}

/* ---------- 顶栏 ---------- */
.topbar{position:fixed;top:0;left:var(--side-w);right:0;height:var(--top-h);z-index:30;
  background:color-mix(in srgb,var(--card) 92%,transparent);backdrop-filter:blur(10px);
  border-bottom:1px solid var(--line);display:flex;align-items:center;gap:10px;padding:0 22px}
.topbar .crumb{font-size:13px;color:var(--muted);flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.btn{border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:8px;
  padding:6px 12px;font-size:12.5px;cursor:pointer;transition:.15s;font-family:inherit;white-space:nowrap}
.btn:hover{border-color:var(--accent);color:var(--accent)}
.btn.primary{background:var(--accent);color:#fff;border-color:var(--accent)}
.btn.primary:hover{filter:brightness(1.08);color:#fff}
.progress{position:fixed;top:0;left:var(--side-w);right:0;height:3px;z-index:35;background:transparent}
.progress i{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--accent),#8aa2ff);transition:width .1s}
.menu-btn{display:none}

/* ---------- 主内容 ---------- */
main{margin-left:var(--side-w);padding:calc(var(--top-h) + 24px) 36px 80px;flex:1;min-width:0}
.wrap{max-width:920px;margin:0 auto}
.content{background:var(--card);border:1px solid var(--line);border-radius:14px;
  padding:30px 38px 46px;box-shadow:0 2px 18px rgba(20,26,46,.04)}
.content h1{font-size:23px;line-height:1.4;color:var(--navy);margin:34px 0 14px;
  padding:12px 16px;border-left:4px solid var(--accent);background:var(--accent-soft);border-radius:0 8px 8px 0;
  scroll-margin-top:calc(var(--top-h) + 14px)}
html[data-theme="dark"] .content h1{color:#e9eeff}
.content h1:first-child{margin-top:0}
.content h2{font-size:18px;color:#fff;background:linear-gradient(90deg,var(--navy),var(--navy2));
  padding:9px 15px;border-radius:8px;margin:26px 0 14px;scroll-margin-top:calc(var(--top-h) + 14px)}
.content h3{font-size:15.8px;color:var(--ink);margin:20px 0 10px;padding:8px 14px;
  background:color-mix(in srgb,var(--accent-soft) 65%,var(--card));
  border:1px solid var(--line);border-left:3.5px solid var(--gold);border-radius:8px;
  scroll-margin-top:calc(var(--top-h) + 14px);font-weight:700}
.content p{margin:0 0 11px;text-align:justify}
.content ul,.content ol{margin:0 0 12px;padding-left:24px}
.content li{margin:0 0 6px}
.content li::marker{color:var(--accent)}
.content strong{color:#c0392b;font-weight:700}
html[data-theme="dark"] .content strong{color:#ff8f80}
.content code{font-family:"Noto Sans Mono CJK SC",Consolas,monospace;font-size:.9em;
  background:color-mix(in srgb,var(--accent-soft) 80%,var(--card));padding:1px 5px;border-radius:4px;
  color:var(--why);border:1px solid var(--line)}
.content blockquote{margin:12px 0;padding:11px 16px;background:color-mix(in srgb,var(--accent-soft) 55%,var(--card));
  border-left:3px solid var(--accent);border-radius:0 8px 8px 0;color:var(--ink);font-size:14.2px}
.content blockquote p{margin:0 0 6px}
.content blockquote p:last-child{margin-bottom:0}
.content hr{border:0;border-top:1px solid var(--line);margin:26px 0}
.content table{width:100%;border-collapse:collapse;margin:12px 0 18px;font-size:13.2px;line-height:1.55}
.content th,.content td{border:1px solid var(--line);padding:7px 10px;vertical-align:top;text-align:left}
.content th{background:var(--accent-soft);color:var(--ink);font-weight:700}
.content tbody tr:nth-child(even){background:color-mix(in srgb,var(--bg) 55%,var(--card))}
.content a{color:var(--accent);text-decoration:none}
.content a:hover{text-decoration:underline}
.table-scroll{overflow-x:auto;margin:0}
mark{background:#ffe58a;color:#201a00;border-radius:2px;padding:0 1px}
html[data-theme="dark"] mark{background:#7a5c00;color:#fff}

/* 三件套列表项卡片化 */
.li-why,.li-ans,.li-exp,.li-q{list-style:none;margin-left:-24px;padding:9px 14px;border-radius:8px;margin-bottom:7px;
  border:1px solid var(--line)}
.li-why{background:color-mix(in srgb,#eef3ff 55%,var(--card));border-left:3px solid var(--why)}
.li-ans{background:color-mix(in srgb,#eaf7ef 55%,var(--card));border-left:3px solid var(--ans)}
.li-exp{background:color-mix(in srgb,#fff5e8 55%,var(--card));border-left:3px solid var(--exp)}
.li-q{background:color-mix(in srgb,#f2f0ff 55%,var(--card));border-left:3px solid #6b4fd0}
html[data-theme="dark"] .li-why{background:rgba(43,82,176,.14)}
html[data-theme="dark"] .li-ans{background:rgba(19,122,69,.14)}
html[data-theme="dark"] .li-exp{background:rgba(168,90,0,.14)}
html[data-theme="dark"] .li-q{background:rgba(107,79,208,.14)}

/* 回到顶部 */
.to-top{position:fixed;right:26px;bottom:26px;width:42px;height:42px;border-radius:50%;
  background:var(--accent);color:#fff;border:none;font-size:19px;cursor:pointer;z-index:25;
  box-shadow:0 4px 14px rgba(70,104,232,.35);opacity:0;pointer-events:none;transition:.2s}
.to-top.show{opacity:1;pointer-events:auto}
.to-top:hover{filter:brightness(1.08)}

@media(max-width:900px){
  .sidebar{transform:translateX(-100%);transition:transform .25s;box-shadow:4px 0 24px rgba(0,0,0,.3)}
  .sidebar.open{transform:translateX(0)}
  .topbar,.progress{left:0}
  main{margin-left:0;padding:calc(var(--top-h) + 16px) 14px 60px}
  .menu-btn{display:inline-block}
  .content{padding:20px 18px 34px}
  .content h1{font-size:19px}
  .content h2{font-size:16px}
  .content h3{font-size:14.5px}
  .backdrop{position:fixed;inset:0;background:rgba(0,0,0,.45);z-index:35;display:none}
  .backdrop.show{display:block}
}
@media print{
  .sidebar,.topbar,.progress,.to-top,.backdrop{display:none!important}
  main{margin:0;padding:0}
  .content{border:0;box-shadow:none;padding:0}
}
"""

SPA_JS = r"""
const html=document.documentElement;
const tocLinks=[...document.querySelectorAll('.toc a')];
const heads=[...document.querySelectorAll('.content h1,.content h2,.content h3')];
const crumb=document.getElementById('crumb');
const prog=document.getElementById('prog');
const toTop=document.getElementById('toTop');
const side=document.getElementById('sidebar');
const backdrop=document.getElementById('backdrop');

// 主题
const themeBtn=document.getElementById('themeBtn');
function setTheme(t){html.setAttribute('data-theme',t);themeBtn.textContent=t==='dark'?'☀ 浅色':'🌙 深色';
  try{localStorage.setItem('finaldoc-theme',t)}catch(e){}}
setTheme((()=>{try{return localStorage.getItem('finaldoc-theme')||'light'}catch(e){return 'light'}})());
themeBtn.onclick=()=>setTheme(html.getAttribute('data-theme')==='dark'?'light':'dark');

// 目录点击
tocLinks.forEach(a=>a.onclick=()=>{closeSide();});
function closeSide(){side.classList.remove('open');backdrop.classList.remove('show');}
document.getElementById('menuBtn').onclick=()=>{side.classList.add('open');backdrop.classList.add('show');};
backdrop.onclick=closeSide;

// 目录搜索
const navSearch=document.getElementById('navSearch');
navSearch.oninput=()=>{
  const q=navSearch.value.trim().toLowerCase();
  tocLinks.forEach(a=>{
    const t=a.textContent.toLowerCase();
    a.classList.toggle('hide', q!=='' && !t.includes(q));
  });
};

// 正文搜索高亮
const searchInput=document.getElementById('searchInput');
let hits=[],hitIdx=-1;
function clearMarks(){document.querySelectorAll('.content mark').forEach(m=>{m.replaceWith(document.createTextNode(m.textContent))});}
function doSearch(){
  clearMarks();hits=[];hitIdx=-1;
  const q=searchInput.value.trim();
  if(q.length<1)return;
  const walker=document.createTreeWalker(document.querySelector('.content'),NodeFilter.SHOW_TEXT,{
    acceptNode:n=>{const p=n.parentElement;if(!p)return NodeFilter.FILTER_REJECT;
      if(['MARK','SCRIPT','STYLE'].includes(p.tagName))return NodeFilter.FILTER_REJECT;
      return n.nodeValue.toLowerCase().includes(q.toLowerCase())?NodeFilter.FILTER_ACCEPT:NodeFilter.FILTER_REJECT;}
  });
  const nodes=[];while(walker.nextNode())nodes.push(walker.currentNode);
  nodes.forEach(n=>{
    const txt=n.nodeValue,low=txt.toLowerCase(),ql=q.toLowerCase();
    let i=0,frag=document.createDocumentFragment(),last=0;
    while((i=low.indexOf(ql,i))!==-1){
      frag.appendChild(document.createTextNode(txt.slice(last,i)));
      const m=document.createElement('mark');m.textContent=txt.slice(i,i+q.length);frag.appendChild(m);
      last=i+q.length;i+=q.length;
    }
    frag.appendChild(document.createTextNode(txt.slice(last)));
    n.parentNode.replaceChild(frag,n);
  });
  hits=[...document.querySelectorAll('.content mark')];
}
function nextHit(){if(!hits.length)return;hitIdx=(hitIdx+1)%hits.length;
  hits.forEach((m,i)=>m.style.outline=i===hitIdx?'2px solid #ff9f1c':'none');
  hits[hitIdx].scrollIntoView({behavior:'smooth',block:'center'});}
searchInput.addEventListener('input',doSearch);
searchInput.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();nextHit();}});
document.getElementById('searchBtn').onclick=nextHit;

// 滚动高亮 + 进度
function onScroll(){
  const st=window.scrollY,h=document.documentElement.scrollHeight-window.innerHeight;
  prog.style.width=(h>0?st/h*100:0)+'%';
  toTop.classList.toggle('show',st>400);
  let cur=heads[0];
  for(const el of heads){if(el.getBoundingClientRect().top<=130)cur=el;else break;}
  if(cur){
    tocLinks.forEach(a=>a.classList.toggle('active',a.getAttribute('href')==='#'+cur.id));
    crumb.textContent=cur.textContent.trim();
    const act=document.querySelector('.toc a.active');
    if(act){const ns=document.querySelector('.nav-scroll');
      const r=act.getBoundingClientRect(),nr=ns.getBoundingClientRect();
      if(r.top<nr.top+20||r.bottom>nr.bottom-20)act.scrollIntoView({block:'center'});}
  }
}
window.addEventListener('scroll',onScroll,{passive:true});onScroll();
toTop.onclick=()=>window.scrollTo({top:0,behavior:'smooth'});
document.getElementById('printBtn').onclick=()=>window.print();
"""

PRINT_CSS = r"""
@page { size: A4; margin: 15mm 14mm 16mm 14mm; }
* { box-sizing: border-box; }
body {
  font-family: "Noto Sans CJK SC", "Noto Sans SC", "Microsoft YaHei", sans-serif;
  font-size: 9.6pt; line-height: 1.68; color: #1b1b1b; margin: 0; text-align: justify;
}
h1 {
  font-size: 17pt; color: #fff; background: linear-gradient(90deg,#12283d,#1b3a5c);
  padding: 3mm 4mm; margin: 0 0 4mm; border-radius: 1.5mm;
  page-break-before: always; page-break-after: avoid; letter-spacing: .02em;
}
h1:first-of-type { page-break-before: avoid; margin-top: 0; }
h2 {
  font-size: 12.6pt; color: #12283d; margin: 6mm 0 3mm; padding: 1.6mm 3mm;
  background: #eef3f9; border-left: 3.4pt solid #c8a45c; border-radius: 0 1mm 1mm 0;
  page-break-after: avoid;
}
h3 {
  font-size: 10.8pt; color: #14283e; margin: 4.5mm 0 2mm; padding: 1.4mm 2.6mm;
  background: #f7f9fc; border: .5pt solid #d5dde6; border-left: 3pt solid #4668e8;
  border-radius: 1mm; page-break-after: avoid;
}
p { margin: 0 0 1.8mm; }
ul, ol { margin: 0 0 2mm; padding-left: 5mm; }
li { margin: 0 0 1mm; }
li.li-why, li.li-ans, li.li-exp, li.li-q {
  list-style: none; margin-left: -5mm; padding: 1.4mm 2.4mm; border-radius: 1mm;
  border: .5pt solid #d9e0e8; margin-bottom: 1.2mm;
}
li.li-why { background: #f2f6ff; border-left: 2.6pt solid #2b52b0; }
li.li-ans { background: #f0faf4; border-left: 2.6pt solid #137a45; }
li.li-exp { background: #fff8ee; border-left: 2.6pt solid #a85a00; }
li.li-q   { background: #f6f4ff; border-left: 2.6pt solid #6b4fd0; }
blockquote {
  margin: 2mm 0; padding: 1.6mm 3mm; background: #f4f7fa;
  border-left: 2.6pt solid #7fa6c8; color: #223; font-size: 9pt; page-break-inside: avoid;
}
blockquote p { margin: 0 0 1mm; }
blockquote p:last-child { margin-bottom: 0; }
strong { color: #a01c10; font-weight: 700; }
code { font-family: "Noto Sans Mono CJK SC", monospace; font-size: 8.8pt;
  background: #eef1f4; padding: .2mm 1mm; border-radius: .8mm; color: #16324f; }
hr { border: 0; border-top: .7pt solid #cfd6dd; margin: 4mm 0; }
table { width: 100%; border-collapse: collapse; margin: 2mm 0 3mm;
  font-size: 8.1pt; line-height: 1.4; page-break-inside: auto; }
thead { display: table-header-group; }
tr { page-break-inside: avoid; }
th, td { border: .5pt solid #b9c2cb; padding: 1mm 1.4mm; vertical-align: top; text-align: left; }
th { background: #e3ebf2; color: #12283d; font-weight: 700; }
tbody tr:nth-child(even) { background: #fafbfc; }
a { color: #1b3a5c; text-decoration: none; }
.tag { display:inline-block; font-size:7.6pt; font-weight:700; padding:.05em .4em;
  border-radius:3px; margin-right:.3em; }
.t-why{background:#eef3ff;color:#2b52b0}.t-ans{background:#eaf7ef;color:#137a45}
.t-exp{background:#fff5e8;color:#a85a00}.t-q{background:#f2f0ff;color:#5b3fc4}
.t-pick{background:#fdeef0;color:#b4233b}
"""


def slugify(text, separator="-"):
    t = re.sub(r"<[^>]+>", "", text)
    t = re.sub(r"[^\w\u4e00-\u9fff\u3040-\u30ff]+", separator, t).strip(separator)
    return t or "sec"


def process(md_path):
    text = md_path.read_text(encoding="utf-8")
    body = markdown.markdown(
        text,
        extensions=["tables", "fenced_code", "sane_lists", "attr_list", "md_in_html",
                    TocExtension(slugify=slugify, toc_depth="1-3")],
        output_format="html5",
    )
    soup = BeautifulSoup(body, "html.parser")

    # 三件套语义标签 + 卡片化
    label_map = [
        ("为什么出这题", "t-why", "li-why"),
        ("完整答案", "t-ans", "li-ans"),
        ("老师完整解释", "t-exp", "li-exp"),
        ("题目", "t-q", "li-q"),
        ("采分点", "t-pick", None),
        ("三个坑", "t-pick", None),
    ]
    for li in soup.find_all("li"):
        strong = li.find("strong")
        if not strong:
            continue
        st = strong.get_text()
        for key, tag_cls, li_cls in label_map:
            if st.startswith(key) and (st == key or st[len(key):len(key)+1] in ("：", ":", "（", "(", " ", "｜", "·")):
                # 插入 badge（仅顶层 li，避免嵌套列表误伤）
                if li.parent and li.parent.name in ("ul", "ol"):
                    badge = soup.new_tag("span", **{"class": f"tag {tag_cls}"})
                    badge.string = key
                    strong.replace_with(badge)
                    rest = st[len(key):]
                    rest = re.sub(r"^[：:]\s*", "", rest)
                    if rest:
                        badge.insert_after(soup.new_string(rest))
                    # 去掉紧随 badge 之后的独立冒号文本节点
                    nxt = badge.next_sibling
                    if nxt is not None and isinstance(nxt, str):
                        cleaned = re.sub(r"^\s*[：:]\s*", "", nxt)
                        nxt.replace_with(cleaned)
                    if li_cls:
                        li["class"] = li.get("class", []) + [li_cls]
                break

    # 证据等级着色
    for m in soup.find_all(string=re.compile(r"〔(A|B/C·老师未点|A/B|A/C|B|C)〕")):
        pass  # 用 CSS 无法直接，保留原样即可

    # 构建目录（先给所有标题赋 id）
    toc_items = []
    for h in soup.find_all(["h1", "h2", "h3"]):
        if not h.get("id"):
            h["id"] = slugify(h.get_text())
        toc_items.append((int(h.name[1]), h["id"], h.get_text(" ", strip=True)))

    # 修正文内手工目录锚点（按链接文字匹配真实标题 id）
    text_to_id = {txt: id_ for _, id_, txt in toc_items}
    for a in soup.find_all("a", href=re.compile(r"^#")):
        label = a.get_text(" ", strip=True)
        if label in text_to_id:
            a["href"] = "#" + text_to_id[label]

    # 表格加横向滚动容器
    for tbl in soup.find_all("table"):
        wrap = soup.new_tag("div", **{"class": "table-scroll"})
        tbl.wrap(wrap)

    return str(soup), toc_items


def build_spa(body_html, toc_items, out_path, title):
    toc_html = "\n".join(
        f'<a class="lv{lv}" href="#{htmlmod.escape(id_)}">{htmlmod.escape(txt)}</a>'
        for lv, id_, txt in toc_items
    )
    n_q = sum(1 for _, _, t in toc_items if re.match(r"^[一二三四五六]-\d", t))
    doc = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{htmlmod.escape(title)}</title>
<style>{SPA_CSS}{BADGE_CSS}</style></head><body>
<div class="progress"><i id="prog"></i></div>
<aside class="sidebar" id="sidebar">
  <div class="brand">
    <h1>复习课最终定稿<br>逐题「为什么出 ＋ 完整答案 ＋ 老师完整解释」</h1>
    <div class="sub">以老师复习课录音 ＋ 实物课本 ＋ 前 12 次课讲解为据</div>
    <div class="stats"><span>正卷 41 题</span><span>逐题详解 {n_q}</span><span>8 篇课文中文兜底</span></div>
  </div>
  <div class="nav-tools"><input id="navSearch" placeholder="筛选目录…"></div>
  <nav class="nav-scroll"><div class="toc">{toc_html}</div></nav>
</aside>
<div class="backdrop" id="backdrop"></div>
<header class="topbar">
  <button class="btn menu-btn" id="menuBtn">☰ 目录</button>
  <div class="crumb" id="crumb">复习课最终定稿</div>
  <input class="btn" id="searchInput" placeholder="全文搜索…（回车跳下一处）" style="width:220px">
  <button class="btn" id="searchBtn">查找</button>
  <button class="btn" id="themeBtn">🌙 深色</button>
  <button class="btn primary" id="printBtn">打印 / 存 PDF</button>
</header>
<main><div class="wrap"><article class="content">{body_html}</article></div></main>
<button class="to-top" id="toTop" title="回到顶部">↑</button>
<script>{SPA_JS}</script>
</body></html>"""
    out_path.write_text(doc, encoding="utf-8")
    print("HTML SPA ->", out_path, out_path.stat().st_size, "bytes")


def build_pdf(body_html, out_path, title, header):
    full = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<title>{htmlmod.escape(title)}</title><style>{PRINT_CSS}{BADGE_CSS}</style></head>
<body>{body_html}</body></html>"""
    out_path = out_path.resolve()
    tmp = out_path.with_suffix(".print.html")
    tmp.write_text(full, encoding="utf-8")
    out_path = out_path.resolve()
    hdr = ('<div style="font-size:7pt;color:#98a4b0;width:100%;text-align:center;">'
           + header + '</div>')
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
    title = "复习课最终定稿 · 逐题为什么出 ＋ 完整答案 ＋ 老师完整解释"
    body, toc = process(md)
    print("headings:", len(toc))
    build_spa(body, toc, html_out, title)
    build_pdf(body, pdf_out, title, "复习课最终定稿 · 逐题「为什么出 ＋ 完整答案 ＋ 老师完整解释」")
