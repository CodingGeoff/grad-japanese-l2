#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把《考场速写本_五题全答案.md》预渲染成 docs/kaochang.html
—— 单文件、零外部依赖（GitHub Pages / 沙箱预览均可用）：
  ① 全文 12 章 52 节（一个字都不删）
  ② 顶部六张「答案速览卡」＋一键复制
  ③ 音频朗读区（10 段：日语原文用日语声，译文＋清单用中文声）
  ④ 🎯 只显示要抄的（自动隐藏「为什么／对照／拆解／预案」等深挖段落）
  ⑤ 🙈 遮答案自测（模糊答案列，点一下揭开）
  ⑥ 全文搜索（章节过滤）＋目录抽屉＋阅读进度＋考试倒计时
"""
import json, pathlib, re
import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "考试" / "考场速写本_五题全答案.md"
OUT = ROOT / "docs" / "kaochang.html"

md_text = SRC.read_text(encoding="utf-8")

# ---------------------------------------------------------------- 1. MD → HTML
md = markdown.Markdown(
    extensions=["tables", "fenced_code", "sane_lists", "attr_list", "toc"],
    extension_configs={"toc": {"toc_depth": "2-3", "permalink": False}},
)
body = md.convert(md_text)

# 去掉第一个 h1（改用 hero 呈现）
body = re.sub(r"<h1[^>]*>.*?</h1>", "", body, count=1, flags=re.S)

# 章节 id 化：h2 → chN，h3 → chN-M
chs = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', body, re.S)
toc = []
n = 0
for sid, title in chs:
    n += 1
    toc.append({"id": f"ch{n}", "raw": sid, "t": re.sub(r"<[^>]+>", "", title)})
    body = body.replace(f'<h2 id="{sid}">', f'<h2 id="ch{n}">', 1)

# h3 编号
sec_map = []
for item in toc:
    m = re.findall(rf'<h3 id="([^"]+)">(.*?)</h3>', body, re.S)
    break
# 逐个替换 h3 id：按出现顺序编号，归属最近的 h2
parts = re.split(r'(<h[23][^>]*>)', body)
cur_ch = None
sec_no = 0
out = []
for p in parts:
    m2 = re.match(r'<h2 id="(ch\d+)"', p)
    m3 = re.match(r'<h3 id="([^"]+)"', p)
    if m2:
        cur_ch = m2.group(1)
        sec_no = 0
    elif m3:
        sec_no += 1
        newid = f"{cur_ch}-{sec_no}"
        sec_map.append({"id": newid, "ch": cur_ch, "raw": m3.group(1)})
        p = f'<h3 id="{newid}">'
    out.append(p)
body = "".join(out)
for s in sec_map:
    body = body.replace(f'<h3 id="{s["raw"]}">', f'<h3 id="{s["id"]}">', 1)

# h3 标题文字表
sec_titles = {}
for s in sec_map:
    mm = re.search(rf'<h3 id="{re.escape(s["id"])}">(.*?)</h3>', body, re.S)
    if mm:
        sec_titles[s["id"]] = re.sub(r"<[^>]+>", "", mm.group(1)).strip()

# ---------------------------------------------------------------- 2. 标注「深挖段落」
DEEP_KEYS = [
    "为什么", "逐题展开", "对照", "拆解", "速查", "规则", "自测", "预案",
    "边界", "节奏", "二译法", "兜底", "三不写", "保命", "怎么用", "边界说明",
    "检查清单", "考点分布", "坑", "易错", "辨析", "书写", "扩展", "10 分钟", "变化",
]
DEEP_KEYS += ["判断依据", "定位依据", "边界", "资料", "答题卡", "附带"]
deep_ids = []
for sid, t in sec_titles.items():
    if any(k in t for k in DEEP_KEYS) and not re.search(r"^(1\.2|1\.3|2\.2|3\.1|4\.2|5\.\d) ", t):
        deep_ids.append(sid)

# 用 <section class="sec deep"> 包裹每个 h3 块（便于精简模式隐藏）
chunks = re.split(r'(?=<h3 id=")', body)
new_chunks = [chunks[0]]
for c in chunks[1:]:
    m = re.match(r'<h3 id="([^"]+)"', c)
    sid = m.group(1) if m else ""
    cls = "sec deep" if sid in deep_ids else "sec"
    # 该块到下一个 h3 / h2 为止（split 已保证下个 h3 起新块；块尾可能带 h2）
    idx = c.find("<h2 ")
    head, tail = (c, "") if idx < 0 else (c[:idx], c[idx:])
    new_chunks.append(f'<section class="{cls}" id="sec-{sid}">{head}</section>{tail}')
body = "".join(new_chunks)

body = body.replace("<table>", '<div class="tw"><table>').replace("</table>", "</table></div>")
body = re.sub(r"<h2 ", '<h2 class="chh" ', body)

# ---------------------------------------------------------------- 3. 音频清单
AUDIO = [
    ("01", "一题 · 汉字读音 5 个（听写用）", "ja", "01-ichi-kana.mp3"),
    ("02", "二题 · 假名写汉字 5 个（听写用）", "ja", "02-ni-kanji.mp3"),
    ("03", "三题 · 20 个空的答案（题号＋答案）", "ja", "03-san-bunpou.mp3"),
    ("04", "四题 · 中译日 6 句标准答案", "ja", "04-yon-6ku.mp3"),
    ("05", "四题 · 备用 9 句（換題保険）", "ja", "05-yon-9ku.mp3"),
    ("06", "五题 · 第 1–3 段满分译文", "zh", "06-go-1to3.mp3"),
    ("07", "五题 · 第 4–6 段满分译文", "zh", "07-go-4to6.mp3"),
    ("08", "考前 10 分钟 · 一页速览", "zh", "08-sokuran.mp3"),
    ("09", "交卷前 · 检查清单 10 条", "zh", "09-check.mp3"),
    ("10", "考场节奏 · 90 分钟分配＋三条铁律", "zh", "10-rhythm.mp3"),
]

# ---------------------------------------------------------------- 4. 速览卡
CARDS = [
    ("①", "漢字の発音", "けんめい｜あざやか｜はんのう｜しょっき｜せいざ",
     "若四选一：B D A D C", "ch2"),
    ("②", "漢字を書く", "遮る｜満ちる｜憎む｜焦げる｜組む",
     "若四选一：A B C D A", "ch3"),
    ("③", "語法 20 空", "に｜たり·たり｜常に｜なくては｜代わりに｜て｜週｜に｜傍ら｜おり｜くれる｜のに｜見せる｜われ｜によって｜でなければならない｜やすい｜まい｜ても｜まま",
     "字母版：AABB｜ABCDCC｜BADAD｜DDDBCC", "ch4"),
    ("④", "中訳日 30 分", "①昨日、人民大会堂において盛大な歓迎パーティーが開かれた。 ②この計画には検討すべきところがある。 ③停電したのは、設備が故障したためです。",
     "全部 6 句见第 5 章", "ch5"),
    ("⑤", "日訳中 30 分", "6 段译文，一句一行；每段 5 个采分点（信号词先落）",
     "保底策略：每段保 3 句＝18 分", "ch6"),
    ("⑥", "読解 10 分", "1 A｜2 B｜3 C｜4 B｜5 C",
     "方法：回原文找同义表达", "ch7"),
]

audio_js = json.dumps([{"no": a[0], "title": a[1], "lang": a[2], "src": "audio/" + a[3]} for a in AUDIO],
                      ensure_ascii=False)

card_html = "\n".join(f"""
  <article class="card" data-go="{go}">
    <div class="cno">{no}</div>
    <h3>{title}</h3>
    <p class="cans">{ans}</p>
    <p class="csub">{sub}</p>
    <button class="mini copy" data-copy="{ans.replace(chr(34), '')}">复制</button>
  </article>""" for no, title, ans, sub, go in CARDS)

audio_html = "\n".join(f"""
    <li class="track" data-i="{i}">
      <button class="tplay" aria-label="播放">▶</button>
      <span class="tno">{no}</span>
      <span class="tt">{t}</span>
      <span class="tlang">{'日语' if lang == 'ja' else '中文'}</span>
      <span class="tlen" data-src="audio/{f}">--:--</span>
    </li>""" for i, (no, t, lang, f) in enumerate(AUDIO))

_secs_by_ch = {}
for _s in sec_map:
    _secs_by_ch.setdefault(_s["ch"], []).append(_s)
toc_html = "\n".join(
    f'<a href="#{c["id"]}" class="toc-ch">{c["t"]}</a>'
    + "".join(f'<a href="#sec-{x["id"]}" class="toc-sec">{sec_titles.get(x["id"], "")}</a>'
              for x in _secs_by_ch.get(c["id"], []))
    for c in toc)

STATS = {
    "章": len(toc),
    "节": len(sec_map),
    "汉字": len(re.findall(r"[\u4e00-\u9fff]", md_text)),
    "音频": len(AUDIO),
}

HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>考场速写本 · 五题全答案｜2026-12-31 期末</title>
<style>
:root{
  --navy:#1b3a5c; --navy2:#12283d; --gold:#c8a45c; --paper:#fbf9f4;
  --ink:#1b1b1b; --mut:#5c6b7a; --line:#e2e6ea; --soft:#f4f7fa; --ok:#2e7d5b; --warn:#b3541e;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{
  margin:0; background:var(--paper); color:var(--ink);
  font-family:"Noto Serif CJK SC","Songti SC","Hiragino Mincho ProN",serif;
  font-size:16px; line-height:1.85; -webkit-text-size-adjust:100%;
}
a{color:#2f6fb0}
/* ---------- 顶栏 ---------- */
.top{
  position:sticky; top:0; z-index:60; background:rgba(27,58,92,.97); color:#fff;
  display:flex; align-items:center; gap:10px; padding:9px 14px;
  box-shadow:0 2px 10px rgba(0,0,0,.18); backdrop-filter:blur(6px);
}
.top .brand{font-weight:700; letter-spacing:.04em; font-size:15px; white-space:nowrap}
.top .brand small{display:block; font-weight:400; font-size:11px; opacity:.78; letter-spacing:.02em}
.top .spacer{flex:1}
.btn{
  border:1px solid rgba(255,255,255,.35); background:rgba(255,255,255,.10); color:#fff;
  border-radius:999px; padding:6px 13px; font-size:13px; cursor:pointer; white-space:nowrap;
  font-family:inherit; transition:.15s;
}
.btn:hover{background:rgba(255,255,255,.24)}
.btn.on{background:var(--gold); border-color:var(--gold); color:#2a1f06; font-weight:700}
.countdown{font-variant-numeric:tabular-nums; font-size:13px; background:rgba(200,164,92,.22);
  border:1px solid rgba(200,164,92,.6); border-radius:8px; padding:4px 9px; white-space:nowrap}
#prog{position:fixed; top:0; left:0; height:3px; width:0; background:var(--gold); z-index:70}
/* ---------- 布局 ---------- */
.wrap{max-width:1180px; margin:0 auto; padding:0 18px 80px; display:grid;
  grid-template-columns:250px minmax(0,1fr); gap:26px; align-items:start}
aside.toc{
  position:sticky; top:62px; max-height:calc(100vh - 78px); overflow:auto;
  padding:14px 10px 20px; font-size:13.4px; border-right:1px solid var(--line);
}
aside.toc h4{margin:14px 0 6px; font-size:11.5px; letter-spacing:.12em; color:var(--mut);
  text-transform:uppercase}
aside.toc a{display:block; padding:4px 8px; border-radius:6px; color:#33465c; text-decoration:none;
  border-left:3px solid transparent}
aside.toc a:hover{background:var(--soft)}
aside.toc a.active{background:#eaf1f8; border-left-color:var(--navy); font-weight:700; color:var(--navy2)}
aside.toc a.toc-sec{font-size:12.2px; color:#6b7c8d; padding:3px 8px 3px 20px; border-left-width:3px;
  overflow:hidden; text-overflow:ellipsis; white-space:nowrap}
aside.toc a.toc-sec.active{color:var(--navy2); background:#f2f7fb}
main{min-width:0; padding-top:18px}
/* ---------- hero ---------- */
.hero{background:linear-gradient(160deg,#1b3a5c,#2c567f 60%,#3a6b99); color:#fff;
  border-radius:16px; padding:26px 26px 22px; box-shadow:0 10px 30px rgba(18,40,61,.22)}
.hero h1{margin:0 0 6px; font-size:26px; letter-spacing:.03em; line-height:1.4}
.hero p{margin:0 0 14px; opacity:.9; font-size:14px}
.hero .stats{display:flex; gap:10px; flex-wrap:wrap}
.hero .stat{background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.22);
  border-radius:10px; padding:7px 12px; font-size:12.5px}
.hero .stat b{font-size:17px; margin-right:3px; font-variant-numeric:tabular-nums}
/* ---------- 卡片 ---------- */
.cards{display:grid; grid-template-columns:repeat(auto-fill,minmax(238px,1fr)); gap:12px; margin:18px 0 10px}
.card{position:relative; background:#fff; border:1px solid var(--line); border-left:5px solid var(--navy);
  border-radius:12px; padding:13px 14px 12px; box-shadow:0 2px 8px rgba(18,40,61,.06); cursor:pointer;
  transition:.18s; display:flex; flex-direction:column}
.card:hover{transform:translateY(-2px); box-shadow:0 8px 20px rgba(18,40,61,.13); border-left-color:var(--gold)}
.card .cno{position:absolute; right:11px; top:7px; font-size:20px; color:#dfe6ee; font-weight:700}
.card h3{margin:0 0 6px; font-size:14px; color:var(--navy2); letter-spacing:.02em}
.card .cans{margin:0 0 8px; font-size:14.2px; line-height:1.7; color:#16324b; font-weight:600; word-break:break-word}
.card .csub{margin:0 0 8px; font-size:12px; color:var(--mut)}
.card .copy{margin-top:auto; align-self:flex-start}
.mini{border:1px solid var(--line); background:#fff; color:var(--mut); border-radius:6px;
  font-size:11.5px; padding:2px 9px; cursor:pointer; font-family:inherit}
.mini:hover{border-color:var(--navy); color:var(--navy)}
/* ---------- 播放器 ---------- */
.player{margin:20px 0 8px; background:#fff; border:1px solid var(--line); border-radius:14px;
  overflow:hidden; box-shadow:0 3px 12px rgba(18,40,61,.07)}
.player .ph{display:flex; align-items:center; gap:10px; padding:11px 14px; background:var(--navy); color:#fff}
.player .ph b{font-size:14px; letter-spacing:.03em}
.player .ph span{font-size:11.5px; opacity:.8}
.player .pbar{display:flex; align-items:center; gap:8px; padding:10px 14px; border-bottom:1px dashed var(--line);
  background:var(--soft); flex-wrap:wrap}
.player .pbar .now{font-size:12.5px; color:var(--navy2); font-weight:600; flex:1; min-width:160px}
.player .pbar button{border:1px solid var(--line); background:#fff; border-radius:8px; padding:5px 10px;
  cursor:pointer; font-size:13px; font-family:inherit}
.player .pbar button:hover{border-color:var(--navy); color:var(--navy)}
.player .seek{flex:1 0 100%; height:5px; background:#dde4ec; border-radius:3px; overflow:hidden}
.player .seek i{display:block; height:100%; width:0; background:var(--gold)}
#tracks{list-style:none; margin:0; padding:6px 0}
.track{display:flex; align-items:center; gap:9px; padding:7px 14px; font-size:13.5px; cursor:pointer;
  border-bottom:1px solid #f0f3f6}
.track:hover{background:var(--soft)}
.track.playing{background:#eef4fa; box-shadow:inset 3px 0 0 var(--gold)}
.tplay{width:26px; height:26px; border-radius:50%; border:1px solid var(--navy); background:#fff;
  color:var(--navy); cursor:pointer; font-size:11px; line-height:1; flex:0 0 auto}
.track.playing .tplay{background:var(--navy); color:#fff}
.tno{font-variant-numeric:tabular-nums; color:var(--mut); font-size:12px; width:20px}
.tt{flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap}
.tlang{font-size:11px; color:#fff; background:#9fb3c8; border-radius:4px; padding:1px 6px}
.tlen{font-size:11.5px; color:var(--mut); font-variant-numeric:tabular-nums}
/* ---------- 正文 ---------- */
.ch{margin:34px 0 0; padding:12px 16px; font-size:20px; color:#fff; background:var(--navy);
  border-radius:10px; letter-spacing:.03em; scroll-margin-top:70px}
h3{font-size:16.5px; color:var(--navy2); margin:24px 0 8px; padding-left:10px;
  border-left:4px solid var(--gold); scroll-margin-top:70px}
h3 .anchor{font-size:11px; color:#b9c4cf; margin-left:8px; text-decoration:none; opacity:0; transition:.15s}
h3:hover .anchor{opacity:1}
.sec{margin:0 0 6px; min-width:0}
main,main>*{min-width:0; max-width:100%}
p{margin:0 0 9px}
ul,ol{margin:0 0 12px; padding-left:22px}
li{margin:0 0 4px}
strong{color:#0f3557}
blockquote{margin:10px 0; padding:9px 14px; background:var(--soft); border-left:4px solid #7fa6c8;
  border-radius:0 8px 8px 0; color:#17324a}
blockquote p:last-child{margin:0}
code{background:#eef2f6; padding:1px 5px; border-radius:4px; font-size:13px}
pre{min-width:0; max-width:100%; background:#12283d; color:#e8eef5; padding:13px 15px; border-radius:10px; overflow:auto;
  font-size:12.6px; line-height:1.72; font-family:"SF Mono",Menlo,Consolas,monospace}
pre code{background:none; color:inherit; padding:0}
.tw{overflow-x:auto; -webkit-overflow-scrolling:touch; margin:10px 0 16px}
.tw table{min-width:min(100%,480px)}
table{border-collapse:collapse; width:100%; margin:10px 0 16px; font-size:13.6px;
  background:#fff; box-shadow:0 1px 4px rgba(18,40,61,.06); border-radius:8px; overflow:hidden}
th{background:#eef3f8; color:var(--navy2); font-weight:700; text-align:left; padding:8px 10px;
  border-bottom:2px solid #d5e0ea; font-size:13px; letter-spacing:.02em}
td{padding:7px 10px; border-bottom:1px solid #eef1f5; vertical-align:top; line-height:1.72}
tr:hover td{background:#fafcfe}
td strong{color:#8a4a12}
hr{border:0; border-top:1px dashed var(--line); margin:26px 0}
/* ---------- 模式 ---------- */
body.slim .sec.deep{display:none}
body.quiz table td strong,body.quiz table td:nth-child(3){filter:blur(5px); transition:filter .12s}
body.quiz table td:hover strong,body.quiz table td:nth-child(3):hover,body.quiz table td strong:hover{filter:none}
body.quiz .card .cans{filter:blur(6px)}
body.quiz .card:hover .cans{filter:none}
body.quiz .sec.deep{display:none}
body.searching main .sec,body.searching main .note{opacity:1}
.hit{background:#fff3bf; box-shadow:0 0 0 1px #f0d97a inset}
.hide{display:none!important}
/* 搜索条 */
.searchbar{display:flex; gap:8px; margin:14px 0 4px}
.searchbar input{flex:1; border:1px solid var(--line); border-radius:10px; padding:9px 13px;
  font-size:14px; font-family:inherit; background:#fff}
.searchbar input:focus{outline:2px solid #bcd3e8; border-color:var(--navy)}
#sres{font-size:12.5px; color:var(--mut); padding:2px 2px 0}
/* 底部 */
footer{margin-top:44px; padding:22px; text-align:center; font-size:12.5px; color:var(--mut);
  border-top:1px solid var(--line)}
footer a{color:var(--navy)}
.toast{position:fixed; left:50%; bottom:26px; transform:translateX(-50%) translateY(20px);
  background:#12283d; color:#fff; padding:9px 18px; border-radius:999px; font-size:13px;
  opacity:0; pointer-events:none; transition:.25s; z-index:99}
.toast.on{opacity:1; transform:translateX(-50%) translateY(0)}
/* 手机 */
@media (max-width:900px){
  .top{gap:6px; padding:8px 10px}
  .btn{padding:6px 9px; font-size:13px}
  .countdown{font-size:12px; padding:3px 7px}
  .wrap{grid-template-columns:1fr; padding:0 12px 70px}
  aside.toc{position:static; max-height:none; border-right:0; border-bottom:1px solid var(--line);
    display:none; order:-1}
  aside.toc.open{display:block}
  .hero h1{font-size:21px}
  .hero{padding:20px 17px}
  .top .brand small{display:none}
  body{font-size:15.2px}
  table{font-size:12.6px}
  th,td{padding:6px 7px}
}
@media (max-width:760px){
  .btxt{display:none}
  .top{gap:6px; padding:7px 9px; flex-wrap:nowrap}
  .top .brand{font-size:13px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; max-width:38vw}
  .countdown{font-size:11.5px; padding:3px 6px}
  .btn{padding:5px 8px; font-size:13px}
  .ch{margin-top:24px; font-size:16.5px; padding:10px 12px}
  h3{font-size:15px; margin-top:18px}
  .card .cans{font-size:13px}
}
@media print{
  .top,aside.toc,.player,.searchbar,.card .copy,.toast{display:none!important}
  body{background:#fff; font-size:10.5pt}
  .wrap{display:block; max-width:none; padding:0}
  .ch{background:#fff; color:#12283d; border-bottom:2px solid #12283d; border-radius:0; break-after:avoid}
  .sec{break-inside:auto}
  table{box-shadow:none; border:1px solid #ccc}
}
</style>
</head>
<body>
<div id="prog"></div>

<header class="top">
  <div class="brand">考场速写本 · 五题全答案<small>2026-12-31 14:30｜90 分钟｜100 分</small></div>
  <div class="spacer"></div>
  <span class="countdown" id="cd">距考试 —</span>
  <button class="btn" id="btnToc">☰<span class="btxt"> 目录</span></button>
  <button class="btn" id="btnSlim" title="只显示要抄的内容（隐藏深挖段落）">🎯<span class="btxt"> 只看要抄的</span></button>
  <button class="btn" id="btnQuiz" title="模糊答案，自测用">🙈<span class="btxt"> 遮答案</span></button>
  <button class="btn" id="btnAudio">🔊<span class="btxt"> 朗读</span></button>
</header>

<div class="wrap">
  <aside class="toc" id="toc">
    <h4>目录</h4>
    __TOC__
  </aside>

  <main>
    <div class="hero">
      <h1>卷面上要写的，全在这里</h1>
      <p>一、二题给假名／汉字，三题给每一空填什么，四题直接给日语句子，五题直接给中文译文。<br>
      🎯 <b>只看要抄的</b>＝隐藏所有「为什么／对照／拆解」；🙈 <b>遮答案</b>＝模糊答案列，点一下揭开。</p>
      <div class="stats">
        <div class="stat"><b>__N_CH__</b>章</div>
        <div class="stat"><b>__N_SEC__</b>节</div>
        <div class="stat"><b>__N_HZ__</b>汉字</div>
        <div class="stat"><b>__N_AU__</b>段朗读</div>
        <div class="stat"><b>100</b>分满分结构</div>
      </div>
    </div>

    <div class="cards">
__CARDS__
    </div>

    <section class="player" id="player">
      <div class="ph"><b>🔊 朗读区</b><span>日语句子用日语声，译文与清单用中文声；只读要背的，不读解析</span></div>
      <div class="pbar">
        <button id="prev" title="上一段">⏮</button>
        <button id="pp" title="播放/暂停">▶</button>
        <button id="next" title="下一段">⏭</button>
        <span class="now" id="now">未选择 · 点下面任意一条开始</span>
        <button id="rate">1.0×</button>
        <button id="loop" title="单段循环">🔁</button>
        <div class="seek"><i id="seek"></i></div>
      </div>
      <ul id="tracks">
__TRACKS__
      </ul>
    </section>

    <div class="searchbar">
      <input id="q" type="search" placeholder="搜：満ちる／てある／において／采分点…（回车跳到第一条）">
      <button class="mini" id="qclr">清空</button>
    </div>
    <div id="sres"></div>

__BODY__

    <footer>
      同体系资料：<a href="yakuchu.html">《日译中心路 · 老师点名五段》＋ 134 题智能测验</a> ·
      <a href="grammar.html">《语法考点深度精讲》</a> ·
      <a href="index.html">学习总站</a><br>
      本页由 <code>scripts/build-kaochang-page.py</code> 从 <code>考试/考场速写本_五题全答案.md</code> 生成 ·
      MD 是唯一真源，PDF 是打印版
    </footer>
  </main>
</div>

<div class="toast" id="toast"></div>

<script>
const TRACKS = __AUDIO_JS__;
const $ = (s,r=document)=>r.querySelector(s);
const $$ = (s,r=document)=>[...r.querySelectorAll(s)];
const toast=(m)=>{const t=$('#toast');t.textContent=m;t.classList.add('on');clearTimeout(t._h);t._h=setTimeout(()=>t.classList.remove('on'),1500)};

/* ---------- 倒计时 ---------- */
(function(){
  const end=new Date('2026-12-31T14:30:00+09:00').getTime();
  const el=$('#cd');
  const tick=()=>{
    let d=end-Date.now();
    if(d<=0){el.textContent='考试已开始';return}
    const day=Math.floor(d/864e5); d-=day*864e5;
    const h=Math.floor(d/36e5); d-=h*36e5;
    const m=Math.floor(d/6e4);
    el.textContent=(day>0?day+' 天 ':'')+String(h).padStart(2,'0')+':'+String(m).padStart(2,'0');
    setTimeout(tick,20000);
  };
  tick();
})();

/* ---------- 进度条 ---------- */
const prog=$('#prog');
addEventListener('scroll',()=>{
  const h=document.documentElement;
  const p=h.scrollTop/(h.scrollHeight-h.clientHeight||1)*100;
  prog.style.width=p.toFixed(1)+'%';
},{passive:true});

/* ---------- 目录 / 模式 ---------- */
$('#btnToc').onclick=()=>{$('#toc').classList.toggle('open')};
const late=(k,v)=>{try{localStorage.setItem(k,v)}catch(e){}};
const early=(k)=>{try{return localStorage.getItem(k)}catch(e){return null}};
function setMode(btn,cls,key){
  const on=()=>{document.body.classList.add(cls);btn.classList.add('on');late(key,'1')};
  const off=()=>{document.body.classList.remove(cls);btn.classList.remove('on');late(key,'0')};
  btn.onclick=()=>document.body.classList.contains(cls)?off():on();
  if(early(key)==='1')on();
}
setMode($('#btnSlim'),'slim','kc_slim');
setMode($('#btnQuiz'),'quiz','kc_quiz');
$('#btnAudio').onclick=()=>{ $('#player').scrollIntoView({behavior:'smooth',block:'start'}); };

/* ---------- 目录高亮 ---------- */
const obs=new IntersectionObserver(es=>{
  es.forEach(e=>{
    if(!e.isIntersecting)return;
    $$('#toc a').forEach(a=>a.classList.remove('active'));
    const a=$('#toc a[href="#'+e.target.id+'"]'); if(a)a.classList.add('active');
  });
},{rootMargin:'-70px 0px -70% 0px'});
$$('main h2.chh').forEach(h=>obs.observe(h));
$$('main h3[id]').forEach(h=>obs.observe(h));
const obs2=new IntersectionObserver(es=>{
  es.forEach(e=>{
    if(!e.isIntersecting)return;
    $$('#toc a.toc-sec').forEach(a=>a.classList.remove('active'));
    const a=$('#toc a[href="#sec-'+e.target.id+'"]'); if(a)a.classList.add('active');
  });
},{rootMargin:'-70px 0px -80% 0px'});
$$('main h3[id]').forEach(h=>obs2.observe(h));

/* ---------- 搜索 ---------- */
const qEl=$('#q'), sres=$('#sres');
let hits=[],hi=0;
function clearHit(){$$('.hit').forEach(n=>{n.classList.remove('hit')});}
function runSearch(){
  const q=qEl.value.trim(); clearHit(); sres.textContent='';
  if(!q){document.body.classList.remove('searching');$$('.sec').forEach(s=>s.classList.remove('hide'));return}
  document.body.classList.add('searching');
  hits=[]; hi=0;
  $$('.sec').forEach(sec=>{
    const t=sec.textContent;
    if(t.includes(q)){
      sec.classList.remove('hide'); hits.push(sec);
      const walk=document.createTreeWalker(sec,NodeFilter.SHOW_TEXT);
      let n;
      while(n=walk.nextNode()){
        if(n.nodeValue.includes(q)&&n.parentElement&&!n.parentElement.classList.contains('hit')){
          n.parentElement.classList.add('hit');
        }
      }
    }else sec.classList.add('hide');
  });
  $$('main h2.chh').forEach(h=>{ // 章节整体无命中则隐藏
    let s=h.nextElementSibling, visible=false;
    while(s&&!(s.matches&&s.matches('h2.chh'))){
      if(s.classList&&s.classList.contains('sec')&&!s.classList.contains('hide')){visible=true;break}
      s=s.nextElementSibling;
    }
    h.classList.toggle('hide',!visible);
  });
  sres.textContent=hits.length?('命中 '+hits.length+' 节 · 回车跳下一条'):'没有找到「'+q+'」';
  if(hits[0])hits[0].querySelector('h3').scrollIntoView({behavior:'smooth',block:'center'});
}
let qt=null;
qEl.addEventListener('input',()=>{clearTimeout(qt);qt=setTimeout(runSearch,180)});
qEl.addEventListener('keydown',e=>{
  if(e.key!=='Enter')return;
  if(!hits.length)return;
  hi=(hi+1)%hits.length;
  const h=hits[hi].querySelector('h3');
  if(h)h.scrollIntoView({behavior:'smooth',block:'center'});
  sres.textContent='第 '+(hi+1)+' / '+hits.length+' 条';
});
$('#qclr').onclick=()=>{qEl.value='';runSearch();qEl.focus()};

/* ---------- 复制 ---------- */
$$('.copy').forEach(b=>{
  b.onclick=async(ev)=>{
    ev.stopPropagation();
    const txt=b.dataset.copy||'';
    try{ await navigator.clipboard.writeText(txt); toast('已复制'); }
    catch(e){
      const ta=document.createElement('textarea'); ta.value=txt; document.body.appendChild(ta);
      ta.select(); try{document.execCommand('copy');toast('已复制')}catch(_){toast('长按可手动复制')}
      ta.remove();
    }
  };
});
$$('.card').forEach(c=>{
  c.addEventListener('click',e=>{
    if(e.target.classList.contains('copy'))return;
    const go=c.dataset.go; const el=document.getElementById(go);
    if(el)el.scrollIntoView({behavior:'smooth',block:'start'});
  });
});

/* ---------- 章节锚点 ---------- */
$$('main h3[id]').forEach(h=>{
  const a=document.createElement('a');
  a.className='anchor'; a.href='#'+h.id; a.textContent='¶'; a.title='复制本小节链接';
  h.appendChild(a);
});

/* ---------- 音频播放器 ---------- */
const au=new Audio();
au.preload='none';
let cur=-1, rate=1, loopOne=false;
const tracks=$$('#tracks .track');
function paint(){
  tracks.forEach((t,i)=>{
    t.classList.toggle('playing',i===cur);
    t.querySelector('.tplay').textContent = (i===cur&&!au.paused)?'❚❚':'▶';
  });
  const playing = cur>=0 && !au.paused;
  const pp=document.getElementById('pp');
  if(pp) pp.textContent = playing ? '❚❚' : '▶';
}
function play(i){
  if(i<0||i>=TRACKS.length)return;
  cur=i; const tr=TRACKS[i];
  au.src=tr.src; au.playbackRate=rate;
  $('#now').textContent=tr.no+' · '+tr.title;
  paint();
  au.play().catch(()=>{toast('音频还没生成好，稍后再试');});
}
tracks.forEach((t,i)=>{
  t.addEventListener('click',()=>{ if(cur===i){ au.paused?au.play():au.pause(); } else play(i); });
});
$('#pp').onclick=()=>{ if(cur<0){play(0);return} au.paused?au.play():au.pause(); };
$('#next').onclick=()=>play((cur+1)%TRACKS.length);
$('#prev').onclick=()=>play((cur-1+TRACKS.length)%TRACKS.length);
$('#rate').onclick=()=>{
  const steps=[1,1.25,1.5,0.8]; rate=steps[(steps.indexOf(rate)+1)%steps.length];
  au.playbackRate=rate; $('#rate').textContent=rate.toFixed(2).replace(/0$/,'')+'×';
};
$('#loop').onclick=()=>{ loopOne=!loopOne; $('#loop').classList.toggle('on',loopOne); };
au.addEventListener('play',paint); au.addEventListener('pause',paint);
au.addEventListener('timeupdate',()=>{
  if(au.duration) $('#seek').style.width=(au.currentTime/au.duration*100).toFixed(1)+'%';
});
au.addEventListener('ended',()=>{ loopOne?au.play():play((cur+1)%TRACKS.length); });

/* 时长探测（有文件才显示） */
$$('.tlen').forEach(el=>{
  const a=new Audio(); a.preload='metadata'; a.src=el.dataset.src;
  a.addEventListener('loadedmetadata',()=>{
    const s=Math.round(a.duration);
    el.textContent=String(Math.floor(s/60)).padStart(2,'0')+':'+String(s%60).padStart(2,'0');
  });
  a.addEventListener('error',()=>{ el.textContent='—'; });
});
</script>
</body>
</html>
"""

HTML = (HTML.replace("__TOC__", toc_html)
            .replace("__CARDS__", card_html)
            .replace("__TRACKS__", audio_html)
            .replace("__AUDIO_JS__", audio_js)
            .replace("__BODY__", body)
            .replace("__N_CH__", str(STATS["章"]))
            .replace("__N_SEC__", str(STATS["节"]))
            .replace("__N_HZ__", f'{STATS["汉字"]:,}')
            .replace("__N_AU__", str(STATS["音频"])))

OUT.write_text(HTML, encoding="utf-8")
print("wrote", OUT, len(HTML.encode()), "bytes")
print("章节", len(toc), "小节", len(sec_map), "深挖段", len(deep_ids), "汉字", STATS["汉字"])
