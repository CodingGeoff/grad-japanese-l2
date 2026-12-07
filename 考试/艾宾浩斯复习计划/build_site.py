# -*- coding: utf-8 -*-
"""站点构建：把 README_总览 + D01-D24 的 Markdown 渲染为 HTML，
打包成 docs/data.js（SPA 数据源）。依赖：pip install markdown
运行：python3 build_site.py
"""
import io, os, re, json, datetime
import markdown

BASE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(os.path.dirname(os.path.dirname(BASE)), 'docs')
os.makedirs(DOCS, exist_ok=True)

MD_EXT = ['tables', 'sane_lists']

def md2html(text):
    # 防御：段落/加粗行后直接跟列表项时补空行（否则整段被吞成一行）
    text = re.sub(r'([^\n])\n(?= *(- |\d+\. ))', r'\1\n\n', text)
    html = markdown.markdown(text, extensions=MD_EXT)
    return html

# ---------- 总览 ----------
readme = io.open(os.path.join(BASE, 'README_总览.md'), encoding='utf-8').read()
overview_html = md2html(readme)

# ---------- README 日程表（练习题数等） ----------
sched = {}
for m in re.finditer(r'\|\s*D(\d\d)\s*\|[^|]+\|([^|]+)\|([^|]+)\|([^|]+)\|([^|]+)\|([^|]+)\|', readme):
    d = int(m.group(1))
    sched[d] = dict(phase=m.group(2).strip(), new=m.group(3).strip(),
                    rev=m.group(4).strip(), text=m.group(5).strip(),
                    pairs=m.group(6).strip())

# ---------- 24天文档 ----------
days = []
for i in range(1, 25):
    dt = datetime.date(2026, 12, 7) + datetime.timedelta(days=i - 1)
    fn = f'D{i:02d}_{dt.strftime("%Y%m%d")}.md'
    path = os.path.join(BASE, fn)
    text = io.open(path, encoding='utf-8').read()
    html = md2html(text)
    head = text.splitlines()[0]  # # D01 · 12月7日（周一）艾宾浩斯复习
    title = re.sub(r'^#\s*', '', head).strip()
    hdr = '\n'.join(l[2:] for l in text.splitlines() if l.startswith('> '))
    m = re.search(r'\*\*(.+?)\*\*\s*｜', hdr)
    phase = m.group(1) if m else ''
    new = int(m.group(1)) if (m := re.search(r'今日新学 \*\*(\d+)\*\*', hdr)) else 0
    rev = int(m.group(1)) if (m := re.search(r'今日复习 \*\*(\d+)\*\*', hdr)) else 0
    late = int(m.group(1)) if (m := re.search(r'第五轮压缩终扫 \*\*(\d+)\*\*', hdr)) else 0
    mins = int(m.group(1)) if (m := re.search(r'约(\d+)分钟', hdr)) else 0
    txt = m.group(1) if (m := re.search(r'课文《([^》]+)》', hdr)) else ''
    sc = sched.get(i, {})
    days.append(dict(
        id=i, date=dt.isoformat(), md=dt.strftime('%m/%d'),
        wd='一二三四五六日'[dt.weekday()],
        title=title, phase=phase or sc.get('phase', ''),
        new=new, rev=rev, late=late, mins=mins, text=txt,
        pairs=sc.get('pairs', ''), html=html,
    ))

payload = dict(
    generated=datetime.datetime.now().isoformat(timespec='seconds'),
    planStart='2026-12-07', planEnd='2026-12-30',
    overview=dict(title='README_总览', html=overview_html),
    days=days,
)
js = 'window.PLAN = ' + json.dumps(payload, ensure_ascii=False) + ';\n'
out = os.path.join(DOCS, 'data.js')
io.open(out, 'w', encoding='utf-8').write(js)
print(f'docs/data.js written: {os.path.getsize(out)//1024} KB, days={len(days)}')
# 校验
body = js[js.index('=') + 1:].rstrip().rstrip(';')
json.loads(body)
print('JSON校验 ✓')
