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

try:
    from conjize import annotate as _conj_annotate, strip_markers as _vf_strip
    HAVE_CONJ = True
except Exception as _e:  # fugashi/unidic-lite 未安装时退化为不注入变位标注
    HAVE_CONJ = False
    def _conj_annotate(h):
        return h
    def _vf_strip(h):
        return None  # 无 conjize 时无法安全移除变位标记：调用方应跳过 memorize 注入
    print('warn: conjize unavailable:', _e)

JP_KANA = re.compile(r'[ぁ-んァ-ヶ]')
JP_PARTICLE = re.compile(r'[がをにでとへはのもやか]')

def _looks_japanese(t):
    return bool(JP_KANA.search(t)) and bool(JP_PARTICLE.search(t))

def _load_zen_index():
    """从 KAOSHI_ZEN.json（＋generate_plan.py 中的 GAP/SUPP 字典）建立 jp→条目 索引。"""
    import ast
    zen_path = os.path.join(BASE, '..', '..', 'handwriting_3-2', 'data', 'KAOSHI_ZEN.json')
    index = {}
    try:
        zen = json.load(open(zen_path, encoding='utf-8'))
        for s2 in zen['segments']:
            index.setdefault(s2['jp'].strip(), s2)
    except Exception as e:
        print('warn: KAOSHI_ZEN.json unavailable:', e)
    try:
        gp = io.open(os.path.join(BASE, 'generate_plan.py'), encoding='utf-8').read()

        def _tok_str(text, i):
            m = re.match(r"'((?:[^'\\]|\\.)*)'", text[i:])
            return (m.group(1), i + m.end()) if m else (None, i)

        def _parse_dicts(body):
            items = []
            for dm in re.finditer(r'dict\((.*?)\)', body, re.S):
                d = dict(jp=None, cn=None, notes=[])
                blk = dm.group(1)
                for mm in re.finditer(r"(jp|cn)=", blk):
                    val, _ = _tok_str(blk, mm.end())
                    if val is not None:
                        d[mm.group(1)] = val
                nm = re.search(r"notes=\[(.*?)\]", blk, re.S)
                if nm:
                    d['notes'] = [m_.group(1) for m_ in re.finditer(r"'((?:[^'\\]|\\.)*)'", nm.group(1))]
                if d['jp']:
                    items.append(d)
            return items

        for var in ('GAP', 'SUPP'):
            m = re.search(r'^' + var + r'\s*=\s*\[(.*?)\n\]\n', gp, re.S | re.M)
            if m:
                for it in _parse_dicts(m.group(1)):
                    index.setdefault(it['jp'].strip(), it)
    except Exception as e:
        print('warn: GAP/SUPP extract failed:', e)
    for k in list(index):  # ＝ 反向登记，兼容「读音＝汉字」与「汉字＝读音」两种书写方向
        sep = '＝' if '＝' in k else ('=' if '=' in k else None)
        if sep:
            parts = k.split(sep)
            if len(parts) == 2:
                index.setdefault(parts[1].strip() + sep + parts[0].strip(), index[k])
    return index

_ZEN_INDEX = None
JP_RUN = re.compile(r'[ぁ-んァ-ヶ一-龯々][ぁ-んァ-ヶ一-龯々ー〜-]{3,}')

def _lesson_pairs_plain_ruby():
    global _LESSON_PAIRS
    if _LESSON_PAIRS is None:
        here = os.path.dirname(os.path.abspath(__file__))
        lessons_js = os.path.normpath(os.path.join(here, '..', '..', 'docs', 'lessons.js'))
        try:
            _LESSON_PAIRS = _load_lesson_ruby(lessons_js)
        except Exception as e:
            print('warn: lessons.js ruby map unavailable:', e)
            _LESSON_PAIRS = []
    return _LESSON_PAIRS

def find_lesson_ruby_for(fragment, lek):
    """在课文原文中找到包含 fragment（或其日文片段）的课文句，返回带注音的完整句。"""
    pairs = _lesson_pairs_plain_ruby()
    frag = re.sub(r'\?.*$', '', fragment.split('＝')[0]).strip()
    if frag:
        for plain, ruby in pairs:
            if frag in plain:
                return ruby
    runs = JP_RUN.findall(fragment)
    for r in sorted(set(runs), key=len, reverse=True):
        if len(r) < 5:
            continue
        for plain, ruby in pairs:
            if r in plain:
                return ruby
    return None

REVIEW_LINE = re.compile(r'^([ \t]*[-*][ \t]*\[P[0-9]\][ \t]+)(.+?)([ \t]+→[ \t]+)(.*)$')

def expand_review_lines(md_text):
    """把「- [P1] 条目 → 释义」形式的精简进度行，展开为带完整考法／课文原句的嵌套列表。"""
    out = []
    stats = [0, 0]  # hit, miss
    global _ZEN_INDEX
    if _ZEN_INDEX is None:
        _ZEN_INDEX = _load_zen_index()
    for line in md_text.splitlines():
        # 结构归一：紧跟在非空行后的块级标记（**…**／##…）前插入空行，避免被并入上一个列表项
        if line and re.match(r'^(?:#{1,6}\s|\*\*)', line) and out and out[-1].strip():
            out.append('')
        m = REVIEW_LINE.match(line)
        if not m:
            out.append(line)
            continue
        prefix, jp, _arrow, cn = m.groups()
        entry = _ZEN_INDEX.get(jp.strip())
        if not entry:
            stats[1] += 1
            out.append(line)
            continue
        stats[0] += 1
        notes = entry.get('notes') or []
        notes_txt = '；'.join(notes)
        out.append(line)
        out.append(f'    - **答案・考法**：{notes_txt}')
    print(f'expand_review_lines: hit={stats[0]} miss={stats[1]}')
    return '\n'.join(out)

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
    # memorize 句 = 中译日题目母本：日文同样需要注音
    i = s.find('window.PLAN.memorize')
    if i != -1:
        if _vf_strip('x') is None:
            print('warn: conjize 不可用，memorize（中译日母本）跳过注音注入')
        else:
            j = s.find('[', i)
            depth, in_str, esc, k = 0, False, False, j
            while k < len(s):
                c = s[k]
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
                            break
                k += 1
            n_memo = 0
            try:
                memo = json.loads(s[j:k + 1])
            except json.JSONDecodeError as e:
                memo = []
                print('warn: memorize JSON 解析失败:', e)
            for item in memo:
                ruby = item.get('ruby') or ''
                if not ruby:
                    continue
                clean = _vf_strip(ruby)  # 去掉已注入的变位标记，恢复纯 ruby 句
                if clean is None:
                    clean = ruby
                plain = re.sub(r'<rt>.*?</rt>', '', clean, flags=re.S)
                plain = plain.replace('<ruby>', '').replace('</ruby>', '')
                pairs.append((plain, clean))
                n_memo += 1
            print(f'lesson ruby pairs: {len(pairs) - n_memo}（课文）+ {n_memo}（memorize/中译日）')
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
overview_html = _conj_annotate(md2html(readme))
print('动词变位标注（overview）：', overview_html.count('class="vf"'), '处')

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
    text = expand_review_lines(text)
    html = _conj_annotate(add_ruby(md2html(text)))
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
    print('D%02d 动词变位标注：%d 处' % (i, html.count('class="vf"')))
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
