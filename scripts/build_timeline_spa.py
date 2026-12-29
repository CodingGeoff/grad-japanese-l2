#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成「音频时间 → 哪一课 / 什么语法点」反查 SPA。

从三段拼接脚本的段表导出精确累计时间轴，保证与真实音频逐秒对齐：
  - 03 完整拼接（18.4h）：用 paced 73 段按各课原声在 03 中的偏移映射
  - 04 考点精华（16.1h）：用 exam 26 段顺序累计
  - 05 分级变速（14.5h）：用 paced 73 段按 (e-s)/speed 顺序累计

用法: python3 scripts/build_timeline_spa.py
产物: 考试/考前36小时_听觉复习包/音频时间反查_哪一课什么语法点.html
"""
from __future__ import annotations
import json, pathlib, subprocess, html as htmlmod
import build_exam_clips_pack as exam
import build_paced_pack as paced

ROOT = pathlib.Path(__file__).resolve().parent.parent
AUDIO = ROOT / "lecture" / "final-g1y1"
PACK = ROOT / "考试" / "考前36小时_听觉复习包"
OUT = PACK / "音频时间反查_哪一课什么语法点.html"
CN = {1:'一',2:'二',3:'三',4:'四',5:'五',6:'六',7:'七',8:'八',9:'九',10:'十',11:'十一',12:'十二'}


def dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True)
    return float(r.stdout.strip())


def lesson_name(key, part):
    if key == 'R':
        return '期末复习课'
    return f'第{CN[key]}次课' + (f'·P{part}' if part else '')


def mmss(t):
    return f'{int(t)//60:02d}:{int(t)%60:02d}'


def hhmmss(t):
    h = int(t) // 3600
    m = (int(t) % 3600) // 60
    s = int(t) % 60
    return f'{h:02d}:{m:02d}:{s:02d}'


def build_03_offsets():
    """03 = 15 个 slim 文件按文件名排序直接拼接，返回 (key,part)->起始秒。"""
    files = sorted(AUDIO.glob("*slim.mp3"))
    off = {}
    cur = 0.0
    for f in files:
        name = f.name
        if '复习' in name:
            key, part = 'R', None
        else:
            import re
            m = re.search(r'第([一二三四五六七八九十]+)次课(?:-([12]))?', name)
            rcn = {v: k for k, v in CN.items()}
            key = rcn[m.group(1)]
            part = int(m.group(2)) if m.group(2) else None
        off[(key, part)] = cur
        cur += dur(f)
    return off, cur


def timeline_03():
    off, total = build_03_offsets()
    segs = []
    for key, part, s, e, lv, label in paced.SEGMENTS:
        base = off[(key, part)]
        segs.append(dict(t0=round(base + s, 1), t1=round(base + e, 1),
                         lesson=lesson_name(key, part), src=f'{mmss(s)}–{mmss(e)}',
                         level=lv, speed=1.0, label=label))
    return dict(id='03', name='03 完整拼接（全原速·未删减）', total=round(total, 1), segs=segs)


def timeline_04():
    segs = []
    cur = 0.0
    for key, part, s, e, label in exam.SEGMENTS:
        d = e - s
        segs.append(dict(t0=round(cur, 1), t1=round(cur + d, 1),
                         lesson=lesson_name(key, part), src=f'{mmss(s)}–{mmss(e)}',
                         level='全原速', speed=1.0, label=label))
        cur += d
    return dict(id='04', name='04 考点精华（只留可考·原速）', total=round(cur, 1), segs=segs)


def timeline_05():
    segs = []
    cur = 0.0
    for key, part, s, e, lv, label in paced.SEGMENTS:
        spd = paced.SPEED[lv]
        d = (e - s) / spd
        segs.append(dict(t0=round(cur, 1), t1=round(cur + d, 1),
                         lesson=lesson_name(key, part), src=f'{mmss(s)}–{mmss(e)}',
                         level=lv, speed=spd, label=label))
        cur += d
    return dict(id='05', name='05 分级变速（★推荐）', total=round(cur, 1), segs=segs)


def timeline_06():
    import build_sprint_pack as sprint
    segs = []
    cur = 0.0
    for key, part, s, e, lv, label in paced.SEGMENTS:
        spd = sprint.SPEED[lv]
        d = (e - s) / spd
        segs.append(dict(t0=round(cur, 1), t1=round(cur + d, 1),
                         lesson=lesson_name(key, part), src=f'{mmss(s)}–{mmss(e)}',
                         level=lv, speed=spd, label=label))
        cur += d
    return dict(id='06', name='06 全速冲刺（1.5/1.6/1.8×）', total=round(cur, 1), segs=segs)


CSS = r"""
:root{color-scheme:light;--bg:#f4f6fb;--card:#fff;--ink:#1f2633;--muted:#667085;--line:#e6e8ef;
 --navy:#141a2e;--navy2:#1e2742;--accent:#4668e8;--accent-soft:#eef2ff;--A:#137a45;--B:#a85a00;--C:#5c6672}
html[data-theme=dark]{color-scheme:dark;--bg:#11151f;--card:#1a2030;--ink:#e5e9f2;--muted:#9aa4b8;
 --line:#2c3448;--navy:#0c1018;--navy2:#141a28;--accent:#7c9bff;--accent-soft:#1d2740;--A:#5fd49a;--B:#f0b566;--C:#9aa4b8}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"Noto Sans SC","Microsoft YaHei",system-ui,sans-serif;background:var(--bg);color:var(--ink);
 font-size:15px;line-height:1.7;-webkit-font-smoothing:antialiased}
.wrap{max-width:980px;margin:0 auto;padding:24px 18px 80px}
header{background:linear-gradient(120deg,var(--navy),var(--navy2));color:#fff;border-radius:16px;padding:24px 28px;
 box-shadow:0 8px 30px rgba(20,26,46,.18);position:relative;overflow:hidden}
header h1{font-size:22px;line-height:1.4;font-weight:700}
header .sub{font-size:13px;color:#aeb9d6;margin-top:6px}
header .theme{position:absolute;top:18px;right:18px;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.2);
 color:#fff;border-radius:9px;padding:6px 12px;font-size:12px;cursor:pointer}
.panel{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px 24px;margin-top:18px;
 box-shadow:0 2px 14px rgba(20,26,46,.04)}
.label{font-size:12.5px;font-weight:700;color:var(--muted);letter-spacing:.04em;margin-bottom:10px}
.tabs{display:flex;gap:8px;flex-wrap:wrap}
.tab{border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:10px;padding:9px 14px;
 font-size:13px;cursor:pointer;transition:.15s;font-family:inherit}
.tab:hover{border-color:var(--accent)}
.tab.on{background:var(--accent);color:#fff;border-color:var(--accent);font-weight:700}
.inputrow{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
input[type=text]{flex:1;min-width:220px;padding:12px 15px;font-size:18px;font-weight:700;border:2px solid var(--line);
 border-radius:10px;background:var(--card);color:var(--ink);outline:none;font-family:inherit}
input[type=text]:focus{border-color:var(--accent)}
.btn{border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:9px;padding:10px 15px;
 font-size:13px;cursor:pointer;font-family:inherit}
.btn:hover{border-color:var(--accent);color:var(--accent)}
.hint{font-size:12px;color:var(--muted);margin-top:8px}
.slider{width:100%;margin-top:14px;accent-color:var(--accent)}
.result{margin-top:18px;border:1px solid var(--line);border-radius:14px;padding:22px 24px;background:var(--card);
 border-left:5px solid var(--accent)}
.result .lesson{font-size:25px;font-weight:800;color:var(--accent);line-height:1.3}
.result .meta{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0 14px}
.pill{font-size:12px;font-weight:700;padding:3px 10px;border-radius:99px;border:1px solid var(--line)}
.p-A{background:rgba(19,122,69,.12);color:var(--A);border-color:var(--A)}
.p-B{background:rgba(168,90,0,.12);color:var(--B);border-color:var(--B)}
.p-C{background:rgba(92,102,114,.12);color:var(--C);border-color:var(--C)}
.result .desc{font-size:16px;line-height:1.75}
.result .nav{display:flex;gap:8px;margin-top:16px;flex-wrap:wrap}
.timeline{display:flex;height:26px;border-radius:8px;overflow:hidden;margin-top:8px;border:1px solid var(--line)}
.timeline .seg{height:100%;cursor:pointer;transition:.1s;position:relative}
.timeline .seg:hover{filter:brightness(1.15)}
.timeline .seg.A{background:var(--A)}
.timeline .seg.B{background:var(--B)}
.timeline .seg.C{background:var(--C)}
.timeline .seg.gap{background:var(--line)}
.timeline .cur{position:absolute;top:0;bottom:0;width:3px;background:#fff;box-shadow:0 0 0 1px #000;z-index:2}
.legend{display:flex;gap:16px;font-size:12px;color:var(--muted);margin-top:8px;flex-wrap:wrap}
.legend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px;vertical-align:middle}
input.search{width:100%;padding:10px 14px;border:1px solid var(--line);border-radius:9px;background:var(--card);
 color:var(--ink);font-size:14px;outline:none;font-family:inherit}
input.search:focus{border-color:var(--accent)}
.list{margin-top:12px;max-height:420px;overflow-y:auto}
.row{display:flex;gap:12px;align-items:baseline;padding:9px 12px;border-bottom:1px solid var(--line);cursor:pointer;
 border-radius:7px;font-size:13.5px}
.row:hover{background:var(--accent-soft)}
.row .t{font-family:Consolas,monospace;font-weight:700;color:var(--accent);white-space:nowrap}
.row .ls{font-weight:700;white-space:nowrap}
.row .d{color:var(--muted);flex:1}
mark{background:#ffe58a;color:#201a00;border-radius:2px;padding:0 1px}
html[data-theme=dark] mark{background:#7a5c00;color:#fff}
footer{text-align:center;color:var(--muted);font-size:12px;margin-top:26px}
@media(max-width:600px){header h1{font-size:18px}.result .lesson{font-size:20px}.wrap{padding:14px 11px 60px}}
"""


def main():
    data = [timeline_06(), timeline_05(), timeline_04(), timeline_03()]
    payload = json.dumps(data, ensure_ascii=False)
    doc = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>音频时间反查 · 哪一课 / 什么语法点</title>
<style>{CSS}</style></head><body>
<div class="wrap">
  <header>
    <h1>听到几小时几分 → 这是哪一课、什么语法点</h1>
    <div class="sub">输入正在听的音频时间点，立刻定位课次、原课时间段与讲解内容 · 三份拼接音频精确对齐</div>
    <button class="theme" id="themeBtn">🌙 深色</button>
  </header>

  <div class="panel">
    <div class="label">① 选择你在听哪一份音频</div>
    <div class="tabs" id="tabs"></div>
    <div class="hint" id="duration"></div>
  </div>

  <div class="panel">
    <div class="label">② 输入时间点（如 02:15:30、135分、2小时15分）</div>
    <div class="inputrow">
      <input type="text" id="timeInput" placeholder="例如 2小时15分 或 02:15:30 或 135:20" autocomplete="off">
      <button class="btn" id="goBtn">定位</button>
    </div>
    <div class="hint">支持「几小时几分」「几小时几分几秒」「HH:MM:SS」「MM:SS」「纯数字=分钟」；也可拖动下方进度条或点击色块。</div>
    <input type="range" class="slider" id="slider" min="0" max="1000" value="0">
    <div class="timeline" id="timeline"></div>
    <div class="legend" id="legend"></div>
  </div>

  <div class="result" id="result">
    <div class="lesson" id="rLesson">—</div>
    <div class="meta" id="rMeta"></div>
    <div class="desc" id="rDesc">输入时间后显示讲解内容。</div>
    <div class="nav">
      <button class="btn" id="prevBtn">← 上一段</button>
      <button class="btn" id="nextBtn">下一段 →</button>
    </div>
  </div>

  <div class="panel">
    <div class="label">③ 反查语法点 / 课次（输入关键词，点结果直达该时间点）</div>
    <input class="search" id="search" placeholder="例如：べき、つまり、偏黑、评分实训、第五次课、〜ばすむ…">
    <div class="list" id="list"></div>
  </div>

  <footer>音频时间反查 · 时间轴由各拼接脚本段表精确导出 · 本地离线可用</footer>
</div>
<script>
const DATA = {payload};
let cur = 0, idx = 0;
const $ = id => document.getElementById(id);

function fmt(t){{
  t=Math.max(0,Math.floor(t)); const h=Math.floor(t/3600), m=Math.floor(t%3600/60), s=t%60;
  return (h>0? String(h).padStart(2,'0')+':':'')+String(m).padStart(2,'0')+':'+String(s).padStart(2,'0');
}}
function parseTime(str){{
  str=str.trim().replace(/：/g,':').replace(/\s+/g,'');
  if(!str) return null;
  let m;
  if((m=str.match(/^(\d+):(\d+):(\d+)$/))) return +m[1]*3600+ +m[2]*60+ +m[3];
  if((m=str.match(/^(\d+):(\d+)$/))) return +m[1]*60+ +m[2];
  if((m=str.match(/^(\d+)小时(\d+)分(?:(\d+)秒)?$/))) return +m[1]*3600+ +m[2]*60+ +(m[3]||0);
  if((m=str.match(/^(\d+)小时(?:(\d+)分)?$/))) return +m[1]*3600+ +(m[2]||0)*60;
  if((m=str.match(/^(\d+)分(?:(\d+)秒)?$/))) return +m[1]*60+ +(m[2]||0);
  if((m=str.match(/^(\d+)秒$/))) return +m[1];
  if((m=str.match(/^(\d+(?:\.\d+)?)$/))) return Math.round(+m[1]*60);  // 纯数字按分钟
  return null;
}}
function audio(){{ return DATA[idx]; }}

function renderTabs(){{
  $('tabs').innerHTML = DATA.map((a,i)=>`<button class="tab ${{i===idx?'on':''}}" data-i="${{i}}">${{a.name}}</button>`).join('');
  $('tabs').querySelectorAll('.tab').forEach(b=>b.onclick=()=>{{ idx=+b.dataset.i; renderTabs(); renderTimeline(); renderSearch(); setTime(0); }});
  $('duration').textContent = `总时长 ${{fmt(audio().total)}}（${{audio().segs.length}} 个已标注考点段）`;
  const id=audio().id;
  $('legend').innerHTML = (id==='06')
    ? `<span><i style="background:var(--A)"></i>A 重点·1.50×</span><span><i style="background:var(--B)"></i>B 次重点·1.60×</span><span><i style="background:var(--C)"></i>C 基础/次要·1.80×</span>`
    : (id==='05')
    ? `<span><i style="background:var(--A)"></i>A 重点·原速</span><span><i style="background:var(--B)"></i>B 次重点·1.15×</span><span><i style="background:var(--C)"></i>C 基础·1.35×</span>`
    : (id==='04')
    ? `<span><i style="background:var(--A)"></i>考点段·全原速</span>`
    : `<span><i style="background:var(--A)"></i>A 重点</span><span><i style="background:var(--B)"></i>B 次重点</span><span><i style="background:var(--C)"></i>C 基础</span><span>（03 全原速·未删减）</span>`;
}}
function renderTimeline(){{
  const a=audio(), T=a.total, tl=$('timeline'); tl.innerHTML='';
  a.segs.forEach((s,i)=>{{
    const d=document.createElement('div');
    d.className='seg '+(s.level==='全原速'?'A':s.level);
    d.style.width=(100*(s.t1-s.t0)/T)+'%';
    d.title=`${{fmt(s.t0)}}–${{fmt(s.t1)}} ${{s.lesson}}｜${{s.label}}`;
    d.onclick=()=>setTime(s.t0+0.5);
    tl.appendChild(d);
  }});
  const c=document.createElement('div'); c.className='cur'; c.id='cur'; tl.appendChild(c);
}}
function locate(t){{
  const segs=audio().segs;
  for(let i=0;i<segs.length;i++) if(t>=segs[i].t0 && t<segs[i].t1) return {{i, s:segs[i], gap:false}};
  // 落在未收录间隙
  let i=segs.findIndex(s=>s.t0>t);
  if(i===-1) i=segs.length-1;
  return {{i, s:segs[i], gap:true}};
}}
function setTime(t){{
  const a=audio(); cur=Math.min(Math.max(0,t),a.total);
  const loc=locate(cur);
  $('slider').value=Math.round(cur/a.total*1000);
  const curEl=$('cur'); if(curEl) curEl.style.left=(100*cur/a.total)+'%';
  const s=loc.s;
  $('rLesson').textContent = loc.gap ? '未收录段（闲聊／心路／非考点）' : s.lesson;
  let pills=`<span class="pill">当前 ${{fmt(cur)}}</span>`;
  if(!loc.gap){{
    const grade = (audio().id==='03') ? '全原速·未删减'
      : (s.level==='全原速' ? '考点·原速' : ('等级 '+s.level+' · '+s.speed.toFixed(2)+'×'));
    pills+=`<span class="pill p-${{s.level==='全原速'?'A':s.level}}">${{grade}}</span>`;
    pills+=`<span class="pill">原课 ${{s.src}}</span>`;
    pills+=`<span class="pill">本音频 ${{fmt(s.t0)}}–${{fmt(s.t1)}}</span>`;
  }}
  $('rMeta').innerHTML=pills;
  $('rDesc').innerHTML = loc.gap
    ? `这一段在 <b>${{s.lesson}}</b>（原课 ${{s.src}} 附近）与下一个考点之间，是老师上课的寒暄、闲聊、学习心路或标注「今年不考」的内容——<b>04／05 已剪掉</b>，若不小心听到可直接跳过。下一个考点：<b>${{s.label}}</b>。`
    : s.label;
}}
function renderSearch(){{
  const q=$('search').value.trim().toLowerCase(), segs=audio().segs;
  const hits=segs.map((s,i)=>({{s,i}})).filter(({{s}})=>!q || (s.lesson+s.label+s.src).toLowerCase().includes(q));
  $('list').innerHTML = hits.slice(0,120).map(({{s,i}})=>{{
    const hl = q ? s.label.replace(new RegExp('('+q.replace(/[.*+?^\${{}}()|[\\]\\\\]/g,'\\\\$&')+')','ig'),'<mark>$1</mark>') : s.label;
    return `<div class="row" data-t="${{s.t0}}"><span class="t">${{fmt(s.t0)}}</span><span class="ls">${{s.lesson}}</span><span class="d">${{hl}}</span></div>`;
  }}).join('') || '<div class="hint">没有匹配的段，换个关键词试试。</div>';
  $('list').querySelectorAll('.row').forEach(r=>r.onclick=()=>{{ setTime(+r.dataset.t+0.5); window.scrollTo({{top:180,behavior:'smooth'}}); }});
}}
// 事件
$('goBtn').onclick=()=>{{ const t=parseTime($('timeInput').value); if(t===null){{ $('rDesc').innerHTML='<b>没看懂这个时间格式</b>，试试 02:15:30、2小时15分 或 135分。'; return; }} setTime(t); }};
$('timeInput').addEventListener('keydown',e=>{{ if(e.key==='Enter') $('goBtn').click(); }});
$('slider').oninput=e=>setTime(e.target.value/1000*audio().total);
$('search').oninput=renderSearch;
$('prevBtn').onclick=()=>{{ const loc=locate(cur); const i=loc.gap?loc.i:Math.max(0,loc.i-1); setTime(audio().segs[i].t0+0.5); }};
$('nextBtn').onclick=()=>{{ const loc=locate(cur); const i=Math.min(audio().segs.length-1,(loc.gap?loc.i:loc.i)+1); setTime(audio().segs[i].t0+0.5); }};
const themeBtn=$('themeBtn');
function setTheme(t){{document.documentElement.setAttribute('data-theme',t);themeBtn.textContent=t==='dark'?'☀ 浅色':'🌙 深色';
 try{{localStorage.setItem('tl-theme',t)}}catch(e){{}}}}
setTheme((()=>{{try{{return localStorage.getItem('tl-theme')||'light'}}catch(e){{return 'light'}}}})());
themeBtn.onclick=()=>setTheme(document.documentElement.getAttribute('data-theme')==='dark'?'light':'dark');
renderTabs(); renderTimeline(); renderSearch(); setTime(0);
</script></body></html>"""
    OUT.write_text(doc, encoding="utf-8")
    print("SPA ->", OUT, OUT.stat().st_size, "bytes")
    for a in data:
        print(f"  {a['id']}: {a['total']/3600:.2f}h, {len(a['segs'])} 段")


if __name__ == "__main__":
    main()
