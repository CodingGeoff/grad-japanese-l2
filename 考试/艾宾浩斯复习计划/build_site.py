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

try:
    from rubyize import annotate as _ruby_annotate
    HAVE_RUBY = True
except Exception as _e:  # pykakasi 未安装时退化为不注音
    HAVE_RUBY = False
    print('warn: rubyize unavailable:', _e)

JP_KANA = re.compile(r'[ぁ-んァ-ヶ]')
JP_PARTICLE = re.compile(r'[がをにでとへはのもやか]')

def _looks_japanese(t):
    return bool(JP_KANA.search(t)) and bool(JP_PARTICLE.search(t))

def _load_lesson_ruby(lessons_js):
    """从 docs/lessons.js 提取 8 篇课文的 sentence plain->ruby 映射（人工核校版）。"""
    s = open(lessons_js, encoding='utf-8').read()
    pairs = []
    for m in re.finditer(r'"sents":\s*\[', s):
        depth = 0
        i = m.end() - 1
        start = i
        in_str = False
        esc = False
        while True:
            c = s[i]
            if in_str:
                if esc:
                    esc = False
                elif c == '\\':
                    esc = True
                elif c == '"':
                    in_str = False
            else:
                if c == '"':
                    in_str = True
                elif c == '[':
                    depth += 1
                elif c == ']':
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        break
            i += 1
        for sent in json.loads(s[start:end]):
            plain = re.sub(r'<rt>.*?</rt>', '', sent, flags=re.S)
            plain = plain.replace('<ruby>', '').replace('</ruby>', '')
            pairs.append((plain, sent))
    pairs.sort(key=lambda x: len(x[0]), reverse=True)
    return pairs

_LESSON_PAIRS = None
SHORT_MIN_LEN = 5  # 全文替换的最短句长；更短的签名式行仅用于「课文精读」段内兜底

def add_ruby(html, lessons_js=None):
    """给艾宾浩斯每日文档里的课文原句加注音。

    1) 从 docs/lessons.js 取人工核校的 plain→ruby 映射，按长度降序、全文仅替换可嵌入文本中
       的原文句（长度 >= SHORT_MIN_LEN，避免在中文解析文字里误配）——命中《课文精读》句、
       今日练习的课文口译题、参考答案里的回译答案等（含非 <strong> 位置）。
    2) 「课文精读」段内的 <strong> 项：若仍未被标注且含假名，用 rubyize（pykakasi）兜底；
       对纯汉字的签名式行（如「敬具」「孫敏」），按人工注音映射兜底。
    ruby 规范/样式参考 kanji-tool（双引擎校验注音）；表格与中文说明文字不注音。
    """
    global _LESSON_PAIRS
    if _LESSON_PAIRS is None:
        if lessons_js is None:
            here = os.path.dirname(os.path.abspath(__file__))
            lessons_js = os.path.normpath(os.path.join(here, '..', '..', 'docs', 'lessons.js'))
        try:
            _LESSON_PAIRS = _load_lesson_ruby(lessons_js)
        except Exception as e:
            print('warn: lessons.js ruby map unavailable:', e)
            _LESSON_PAIRS = []
    for plain, ruby in _LESSON_PAIRS:
        if len(plain) < SHORT_MIN_LEN or ruby == plain:
            continue
        if plain in html:
            html = html.replace(plain, ruby)
    short_pairs = {p: r for p, r in _LESSON_PAIRS if len(p) < SHORT_MIN_LEN}

    if not HAVE_RUBY:
        return html
    sec_pat = re.compile(r'(<h2[^>]*>[^<]*课文精读[^<]*</h2>)(.*?)(?=<h2[^>]*>|<h1[^>]*>|$)', re.S)
    num_pat = re.compile(r'^(\s*\d+[.、]?\s*)')

    def _sec(m):
        head, body = m.group(1), m.group(2)

        def _anno(sm):
            inner = sm.group(1)
            if '<ruby>' in inner:
                return sm.group(0)
            nm = num_pat.match(inner)
            prefix = nm.group(1) if nm else ''
            core = inner[len(prefix):] if nm else inner
            if core in short_pairs:  # 纯汉字签名式行（如「28. 敬具」）按人工映射兜底
                return '<strong>' + prefix + short_pairs[core] + '</strong>'
            if not _looks_japanese(inner):
                return sm.group(0)
            return '<strong>' + prefix + _ruby_annotate(core) + '</strong>'

        return head + re.sub(r'<strong>(.*?)</strong>', _anno, body, flags=re.S)

    return sec_pat.sub(_sec, html)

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
    html = add_ruby(md2html(text))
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
