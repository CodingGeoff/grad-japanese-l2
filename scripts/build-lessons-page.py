#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 12 节课的转写/解读，按"期末复习课"的范围做注解，生成：
   ① 考试/全课程考点注解全书_按复习课范围.md
   ② docs/lessons.html（单文件，考点可深链到 final.html 各板块）
"""
import re, glob, html, pathlib, importlib.util, json

ROOT = pathlib.Path(__file__).resolve().parent.parent
LESSON_DIR = ROOT / '考试'
OUT_MD = LESSON_DIR / '全课程考点注解全书_按复习课范围.md'
OUT_HTML = ROOT / 'docs' / 'lessons.html'

# 复用 final 页的 markdown 渲染与样式
spec = importlib.util.spec_from_file_location('bfp', ROOT / 'scripts' / 'build-final-page.py')
bfp = importlib.util.module_from_spec(spec); spec.loader.exec_module(bfp)
md2h, CSS_FINAL = bfp.md_to_html, bfp.CSS

# ── 12 节课 → 正卷考点的定位（人工核对：这节课覆盖了课本哪一块） ─────────────
MAP = {
    1:  dict(theme='题型总纲＋第 1 课单词表＋言葉の使い方＋词性框架',
             paper=['一题词池（1-1 汉字词）', '四题母本 p6–p7'],
             ids=['goi', 'cn2jp', 'paper']),
    2:  dict(theme='动词分类／活用与五段音便（三题底层能力）',
             paper=['三题：活用与音便', '一二题：浊音/促音/拨音'],
             ids=['bunpou', 'goi']),
    3:  dict(theme='「改めて」「～における～」＋敬语体系＋1-1 单词表续（#8 事情 #9 ～さ）',
             paper=['四-1 ～において／～における', '一题 #23 事情'],
             ids=['cn2jp', 'goi']),
    4:  dict(theme='1-1 精读第一段：満ちる／にせよ／たり～たり／～のです',
             paper=['一-3 満ちる', '三-2 たり/たり'],
             ids=['goi', 'bunpou', 'cn2jp']),
    5:  dict(theme='1-2 书信：代わりに／ております／てある vs ている',
             paper=['三-5 代わりに', '三-6 てある', '三-11 おり'],
             ids=['bunpou']),
    6:  dict(theme='2-1 词汇：落ち着く／つまり／保つ／適する',
             paper=['二-2 保つ'],
             ids=['goi']),
    7:  dict(theme='2-1 第 1–2 段：のは～ためだ／遮る／黒っぽい／て中顿',
             paper=['四-3 のはためだ', '二-1 遮る', '三-15/16'],
             ids=['cn2jp', 'goi', 'bunpou']),
    8:  dict(theme='2-1 收尾＋2-2 第 1 段：ようにする／によって／使い分ける',
             paper=['三题备选 によって', '三-16 使われると'],
             ids=['bunpou']),
    9:  dict(theme='2-3 第 2–3 段：と/たら/ば/なら 四大假定／にあるのに／青信号',
             paper=['三-17 のに', '五-4 段④'],
             ids=['bunpou', 'jp2cn']),
    10: dict(theme='3-1 词汇：そろえる／しゃがむ／つまむ／皿／ベタベタ',
             paper=['二题词池（3-1）'],
             ids=['goi']),
    11: dict(theme='★3-1 第 1 段（五题点名段）＋音を立てる vs 音が立ってしまう',
             paper=['五-5 段⑤', '三-20 が立って'],
             ids=['jp2cn', 'bunpou']),
    12: dict(theme='3-1 末段收尾＋3-2《透明な殻》导入＋「阅读文三不考」',
             paper=['三题备选：お役に立つよう／にあまる／も替换を'],
             ids=['bunpou', 'ceiling']),
}

# ── 精确考点索引：标签 / 匹配式 / final.html 锚点 ───────────────────────
INDEX_ITEMS = [
    # 单词（一、二题）
    ('賢明 けんめい', '賢明', 'goi'), ('選択 せんたく', '選択', 'goi'),
    ('満ちる みちる', '満ちる', 'goi'), ('連続 れんぞく', '連続', 'goi'),
    ('段階 だんかい', '段階', 'goi'), ('真剣 しんけん', '真剣', 'goi'),
    ('事情 じじょう', '事情', 'goi'), ('常に つねに', '常に', 'goi'),
    ('防ぐ ふせぐ', '防ぐ|防いだ', 'goi'), ('人目 ひとめ', '人目', 'goi'),
    ('遮る さえぎる', '遮る|遮って', 'goi'), ('保つ たもつ', '保つ|保って|保て', 'goi'),
    ('肌 はだ', '肌', 'goi'), ('鮮やか あざやか', '鮮やか', 'goi'),
    ('焦げる こげる', '焦げ|こげ茶', 'goi'), ('食器 しょっき', '食器', 'goi'),
    ('反応 はんのう', '反応', 'goi'), ('組む くむ', '組む|ヒザを組', 'goi'),
    ('嫌う きらう', '嫌う|嫌われ', 'goi'), ('憎む にくむ', '憎む|憎まれ', 'goi'),
    ('振り返る', '振り返', 'goi'), ('改めて', '改めて', 'goi'), ('まさに', 'まさに', 'goi'),
    # 语法（三题）
    ('～において／における', 'において|における|にあたって', 'bunpou'),
    ('～たり～たり（音便）', 'たり|だり', 'bunpou'),
    ('～なくてはならない', 'なくては|ならない|なければならない', 'bunpou'),
    ('使役 させて', 'させて|使役', 'bunpou'),
    ('～てある／～ております', 'てある|ております|ており|おる', 'bunpou'),
    ('～のに（逆接）', 'のに', 'bunpou'),
    ('～のに役立つ', '役立つ|役に立つ', 'bunpou'),
    ('自他 見せる／見える', '見せ|見え', 'bunpou'),
    ('受身 使われる', '使われ|受身|れます', 'bunpou'),
    ('音を立てる／音が立つ', '音を立て|が立って', 'bunpou'),
    ('～やすい／にくい', 'やすい|にくい', 'bunpou'),
    ('授受 くれる／あげる／もらう', 'くれる|あげる|もらう|いただ', 'bunpou'),
    ('～まい', 'まい', 'bunpou'), ('～にあまる', 'にあまる|横行', 'bunpou'),
    ('～ばすむ', 'ばすむ|待てば', 'bunpou'), ('～てほしい', 'てほしい', 'bunpou'),
    ('～（の）は～ためだ', 'のは.*ため|ためです|ためだ', 'cn2jp'),
    ('～にせよ', 'にせよ', 'cn2jp'), ('べき', 'べき', 'cn2jp'),
    ('～ということだ', 'ということだ', 'cn2jp'),
    ('～く見せる／ように見える', 'く見せ|ように見え', 'cn2jp'),
    ('文型の第一句（默写）', '第一句|默写|表現と文型', 'cn2jp'),
    # 五题六段
    ('段①：年龄与分岔点（p2）', '年齢を重ね|分岐点の軌跡|振り返って見ます', 'jp2cn'),
    ('段②：故乡与恩师（p12）', '思い出され|お言葉を胸|冬休みが始まって', 'jp2cn'),
    ('段③：居间与霓虹灯（p24）', '湿っぽく|ネオンサイン|組み合わせ方', 'jp2cn'),
    ('段④：信号灯与颜色（p26）', '信号機|誰にでも|といえます', 'jp2cn'),
    ('段⑤：漫画家与反应（p29）', 'マンガ家|わずかなしぐさ|私に見せる', 'jp2cn'),
    # 题型与策略
    ('题型／分值／及格线', '及格|75 分|分值|题型', 'ceiling'),
    ('题型演变（四题连词成句→中译日）', '连词成句|中译日', 'paper'),
]

CN_NUM = {1:'一',2:'二',3:'三',4:'四',5:'五',6:'六',7:'七',8:'八',9:'九',10:'十',11:'十一',12:'十二'}
RAW = 'https://raw.githubusercontent.com/CodingGeoff/grad-japanese-l2/main/lecture/final-g1y1/'


def mmss(t: int) -> str:
    return f'{t//60}:{t%60:02d}'


CLIPS = {}
_cf = ROOT / 'docs' / 'audio' / 'clips' / 'index.json'
if _cf.exists():
    CLIPS = json.loads(_cf.read_text()).get('clips', {})


def audio_url(les, t: int = 0) -> str:
    """优先给**切好的小片段**（约 270 KB，秒开）；没有片段就给整节录音的 raw 地址。"""
    from urllib.parse import quote
    clip = CLIPS.get(f"L{les['no']}@{t}")
    if clip:
        return 'audio/clips/' + clip
    name = f"{les['date']} 第{CN_NUM[les['no']]}次课_slim.mp3"
    return RAW + quote(name) + (f'#t={t}' if t else '')


def seek_html(les, t: int) -> str:
    """有片段 → 可点小片段；无片段 → 灰掉的时间码（避免误点下载 26 MB 整节录音）"""
    if f"L{les['no']}@{t}" in CLIPS:
        return (f'<a class="seek" href="{audio_url(les, t)}" target="_blank" rel="noopener" '
                f'title="听这一段（小片段）">▶ {mmss(t)}</a>')
    return f'<span class="seek off" title="这里没有预切片段，用本课整节录音手动定位">{mmss(t)}</span>'



def first_hits(lessons, pattern: str, limit: int = 4):
    """某个考点第一次/几次出现在哪节课的第几秒"""
    out = []
    for les in lessons:
        best = None
        for i, ln in enumerate(les['raw'].split('\n')):
            if re.search(pattern, ln):
                t = les['line_t'][i] if i < len(les['line_t']) else 0
                if t > 0:                 # 优先"正式开讲之后"的位置（跳过目录/速览）
                    best = t
                    break
                best = 0 if best is None else best
        if best is not None:
            out.append((les['no'], best))
    return out[:limit]


def lesson_no(s: str) -> int:
    m = re.search(r'[0-9]+', s or '')
    return int(m.group()) if m else 99

PUNCT = re.compile(r'[`*〔〕「」【】（）()<>＞＜]')


def parse_lesson(path: pathlib.Path):
    txt = path.read_text()
    lines = txt.split('\n')
    m = re.match(r'第(.+?)次课_(\d{8})', path.name)
    idx_cn, date = m.group(1), m.group(2)
    cn = {'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10,'十一':11,'十二':12}[idx_cn]
    # 速览表
    overview = []
    i = 0
    while i < len(lines) - 1:
        if lines[i].strip().startswith('## 0.'):
            j = i
            while j < len(lines) and not lines[j].strip().startswith('|'):
                j += 1
            while j < len(lines) and lines[j].strip().startswith('|'):
                row = [c.strip() for c in lines[j].strip().strip('|').split('|')]
                if not re.match(r'^[-: ]+$', ''.join(row)):
                    overview.append(row)
                j += 1
            break
        i += 1
    # 章节（## 标题 + 时间码）
    sections = []
    for ln in lines:
        if ln.startswith('## '):
            t = ln[3:].strip()
            tm = re.search(r'(\d{2}:\d{2}[–\-]\d{2}:\d{2})', t)
            sections.append((tm.group(1) if tm else '', re.sub(r'\d{2}:\d{2}[–\-]\d{2}:\d{2}\s*', '', t)))
    # 行 → 所属章节时间码
    timeline = []            # [(start_sec, title)]
    line_t = []              # 与 lines 等长：每行所属章节的起始秒
    cur_t = 0
    for ln in lines:
        if ln.startswith('## '):
            tm = re.search(r'(\d{2}):(\d{2}):(\d{2})?', ln) or re.search(r'(\d{2}):(\d{2})', ln)
            if tm:
                g = tm.groups()
                cur_t = (int(g[0])*3600 + int(g[1])*60 + int(g[2])) if (len(g) > 2 and g[2]) else (int(g[0])*60 + int(g[1]))
            title = re.sub(r'\d{2}:\d{2}(:\d{2})?[–\-]\d{2}:\d{2}(:\d{2})?\s*', '', ln[3:]).strip()
            timeline.append((cur_t, title))
        line_t.append(cur_t)

    # 考点（格式无关：支持 〔考点〕 / > **〔考点〕** / - **〔考点〕**）
    points, cur_sec, cur_sub = [], '', ''
    for idx_ln, ln in enumerate(lines):
        s = ln.strip()
        if '阅读方法' in s and '〔考点〕' in s:
            continue
        if s.startswith('## '):
            cur_sec = s[3:]; cur_sub = ''
        elif s.startswith('### '):
            cur_sub = s[4:]
        if '〔考点〕' in s:
            body = s.split('〔考点〕', 1)[1].strip()
            body = re.sub(r'^[：:\s*`>\-]+', '', body).strip()
            if len(body) >= 4:
                t = line_t[idx_ln] if idx_ln < len(line_t) else 0
                points.append({'sec': cur_sec, 'sub': cur_sub, 'text': body, 't': t})
    # 口述译文（格式无关）
    orals = []
    hist = []
    for ln in lines:
        s = ln.strip()
        mm2 = re.search(r'〔口述译文[^〕]{0,14}〕', s)
        if not mm2 or ('阅读方法' in s):
            if not s.startswith('|'):
                hist.append(s)
            continue
        pre, post = s[:mm2.start()], s[mm2.end():]
        q = re.findall(r'[「『]([^」』]{2,300})[」』]', post)
        if not q:
            continue
        jp = re.findall(r'[「『]([^」』]{2,300})[」』]', pre)
        if not jp:
            # 日文可能在前面几行（整段串讲式译文）
            for back in reversed(hist[-3:]):
                cand = PUNCT.sub('', back)[:90]
                if re.search(r'[\u3040-\u30ff]', cand):
                    jp = [cand]
                    break
        orals.append({'jp': PUNCT.sub('', jp[-1]) if jp else '', 'cn': q[0]})
        hist.append(s)
        continue
    # 形如 `日语` → 「中文」 的译文行（口述译文汇编常用）
    for ln in lines:
        s2 = ln.strip()
        if '→' not in s2 or '「' not in s2 or '`' not in s2:
            continue
        bt = re.findall(r'`([^`]{4,200})`', s2)
        zh = re.findall(r'[「『]([^」』]{2,200})[」』]', s2)
        if bt and zh:
            jp = PUNCT.sub('', bt[0])[:140]
            c2 = PUNCT.sub('', zh[0])[:200]
            if len(c2) >= 5:
                orals.append({'jp': jp, 'cn': c2})

    # 「老师口述译文汇编」表格（若存在）
    in_tbl = False
    for i, ln in enumerate(lines):
        if ln.startswith('## ') and '口述译文' in ln:
            in_tbl = True
            continue
        if in_tbl and ln.startswith('## '):
            in_tbl = False
        if in_tbl and ln.strip().startswith('|'):
            cells = [c.strip() for c in ln.strip().strip('|').split('|')]
            if len(cells) >= 2 and not re.match(r'^[-: ]+$', ''.join(cells)) and '原文' not in cells[0] and '日文' not in cells[0]:
                jp = PUNCT.sub('', cells[0])[:120]
                zh = PUNCT.sub('', cells[1])[:160]
                if len(zh) >= 6 and any('\u4e00' <= ch <= '\u9fff' for ch in zh):
                    orals.append({'jp': jp, 'cn': zh})
    mp3 = LESSON_DIR.parent / 'lecture' / 'final-g1y1' / f"{date} 第{CN_NUM[cn]}次课_slim.mp3"
    dur = f'{mp3.stat().st_size * 8 // 40000 // 60} 分钟' if mp3.exists() else '80 分钟'
    return dict(no=cn, date=date, file=path.name, overview=overview, dur=dur,
                sections=sections, points=points, orals=orals, raw=txt,
                timeline=timeline, line_t=line_t)


def anchors_for(text: str):
    out = []
    for label, pat, sid in INDEX_ITEMS:
        if re.search(pat, text) and label not in [a['label'] for a in out]:
            out.append({'id': sid, 'label': label})
    return out[:3]


def clean(t: str, n: int = 0) -> str:
    t = PUNCT.sub('', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t[:n] if n else t


def load():
    files = sorted(glob.glob(str(LESSON_DIR / '第*次课_*完整转写与课本解读.md')),
                   key=lambda p: re.search(r'(\d{8})', p).group(1))
    return [parse_lesson(pathlib.Path(f)) for f in files]


# ─────────────────────────── ① Markdown 全书 ───────────────────────────
def build_md(lessons):
    L = []
    A = L.append
    A('# 全课程考点注解全书 · 按期末复习课口径')
    A('')
    A('> **这份文档做什么**：把本学期 **12 次课的完整转写与课本解读**，按**最后一节复习课划定的考点范围**重排一遍——')
    A('> 凡是落在复习范围内的，标成**考点注解**并指向正卷对应题目；凡是"老师讲了但不考"的，标成**读懂就好**，不占用复习时间。')
    A('> **来源**：12 份课堂转写（`考试/第 N 次课_YYYYMMDD_完整转写与课本解读.md`）＋期末复习录音（80:15–83:30 五段点名）＋课本扫描页（印刷页＝PDF 页−10）。')
    A('')
    A('## 0. 复习课的"最终口径"（一切注解以此为准）')
    A('')
    A('| 题 | 内容 | 分值 | 复习课口径 |')
    A('|---|---|:--:|---|')
    A('| 一 | 漢字の発音 | 5 | 三张单词表里的**汉字词**（1-1／2-1／3-1） |')
    A('| 二 | 漢字を書く | 5 | 同上（假名→汉字） |')
    A('| 三 | 語法 | 20 | 八篇课文的语法点，同一句型可换挖空位置 |')
    A('| 四 | 中译日 | 30 | 「表現と文型」**每一项的第一句** |')
    A('| 五 | 日译中 | 30 | 老师点名 5 段（p2／p12／p24／p26／p29）＋课外 1 段 |')
    A('| 六 | 課外読解 | 10 | 课外，老师未讲 |')
    A('')
    A('### 0.1 一处必须知道的"题型演变"')
    A('')
    A('第一次课（09-11）老师按当时下发的题型说明说：**第四大题＝连词成句**（考「表現と文型」每一项第一句）、**第五大题他以为可能是中译日**，并说"这个我要去问一下，可能学校给的有误"。')
    A('到期末复习课（12 月）已最终确定为：**第四题＝中译日 6 句、第五题＝日译中 6 段**。')
    A('')
    A('> 因此：**凡是"默写第一句"的训练都不浪费**——第四题无论连词成句还是中译日，考的都是这十五句的第一句；差别只在"打乱词序重排"还是"看着中文写日文"。')
    A('')
    A('## 1. 考点总索引：复习范围 → 出现在第几次课')
    A('')
    A('| 正卷考点 | 深链 | 讲过的课次 |')
    A('|---|---|---|')
    idx = {}
    for les in lessons:
        for label, pat, sid in INDEX_ITEMS:
            if re.search(pat, les['raw']):
                idx.setdefault((label, sid), []).append(les['no'])
    A('| 考点 | 深链 | 讲过的课次 | 覆盖 |')
    A('|---|---|---|---|')
    for (label, sid), ns in sorted(idx.items(), key=lambda x: (-len(x[1]), x[0][0])):
        A("| " + label + " | `final.html#" + sid + "` | " + '、'.join('第%d次课' % n for n in sorted(ns)) + " | " + str(len(ns)) + " 次 |")
    A('')
    A('### 1.1 反向检索：考点 → 第几次课 · 第几分钟')
    A('')
    A('> 前面是"从课到考点"，这里反过来：**想攻某个考点，直接跳到老师讲它的那一分钟。**')
    A('> 带 🎧 的行有切好的 55 秒小片段（`docs/audio/clips/`，约 270 KB，点开即听）；没有片段的用整节录音（`lecture/final-g1y1/`）手动定位。')
    A('')
    A('| 考点 | 详细版 | 讲过的位置 | 片段 |')
    A('|---|---|---|---|')
    for label, pat, sid in INDEX_ITEMS:
        hits = first_hits(lessons, pat, limit=5)
        pos = '；'.join(f'第{n}次 {mmss(t)}' for n, t in hits) or '—'
        clip = '🎧 ' + CLIPS[f'L{hits[0][0]}@{hits[0][1]}'] if hits and f'L{hits[0][0]}@{hits[0][1]}' in CLIPS else ''
        A("| " + label + " | `final.html#" + sid + "` | " + pos + " | " + clip + " |")
    A('')
    A('## 2. 十二次课逐课注解')
    A('')
    for les in lessons:
        mm = MAP[les['no']]
        A(f"### 第{les['no']}次课（{les['date']}）· {mm['theme']}")
        A('')
        A(f"- **文件**：`考试/{les['file']}`")
        A(f"- **对应正卷**：{'；'.join(mm['paper'])}")
        A(f"- **考点注解**：{len(les['points'])} 条；**口述译文**：{len(les['orals'])} 条")
        A('')
        if les['overview']:
            A('**本课时间轴**')
            A('')
            A('| ' + ' | '.join(les['overview'][0]) + ' |')
            A('|' + '|'.join(['---'] * len(les['overview'][0])) + '|')
            for row in les['overview'][1:]:
                A('| ' + ' | '.join(row) + ' |')
            A('')
        if les['points']:
            A('**考点注解（原文提取）**')
            A('')
            for p in les['points']:
                anc = anchors_for(p['text'])
                chip = ' '.join(f"[→ {a['label']}](final.html#{a['id']})" for a in anc)
                A(f"- **〔{clean(p['sub'] or p['sec'], 40)}〕** {clean(p['text'])}  {chip}")
            A('')
        if les['orals']:
            A('**老师口述译文（优先使用）**')
            A('')
            A('| 日文 | 老师口述的中文 |')
            A('|---|---|')
            seen = set()
            for o in les['orals']:
                k = (o['jp'], o['cn'])
                if k in seen:
                    continue
                seen.add(k)
                A("| " + (clean(o['jp'], 60) or '（整段串讲）') + " | **" + clean(o['cn'], 80) + "** |")
            A('')
        A('**本课章节时间轴（全部）**')
        A('')
        for tm, title in les['sections']:
            if title.startswith('目录'):
                continue
            A(f"- `{tm}` {clean(title, 60)}" if tm else f"- {clean(title, 60)}")
        A('')
    A('## 3. 与正卷的交叉矩阵')
    A('')
    A('| 题 | 一题（读音） | 二题（汉字） | 三题（语法） | 四题（中译日） | 五题（日译中） |')
    A('|---|:--:|:--:|:--:|:--:|:--:|')
    A('| 涉及课次 | 1·2·3·4 | 1·2·6·7·10 | 2·4·5·7·8·9·11·12 | 1·3·7 | 9·11 |')
    A('')
    A('> 读法：**一、二题**靠第 1／2／3／6／7／10 次课的单词表讲法；**三题**几乎压在所有课上（每次课都在讲语法）；**四题**只与"表現と文型"有关（第 1／3／7 次课）；**五题**的两段点名段分别在第 9（2-3）与第 11（3-1）次课精讲过。')
    A('')
    A('## 4. 诚实边界')
    A('')
    A('1. 12 份转写的**质量不一**：原始 ASR 对日语假名、报号、学生插话的识别有明显错处，仓库文档已逐段对照课本校正，但仍有个别〔噪声／存疑〕标记处，本全书原样保留、不美化。')
    A('2. 「考点注解」是本文件从原转写的 `〔考点〕` 标记**机械提取**而来，未逐条重写；若原文标注有误，本文件同样继承。')
    A('3. 「对应正卷」是**按课本落点人工映射**（哪次课讲了哪一课/哪一段），不是老师原话；老师只在复习课点名了五题五段，其余是按"这节讲的就是这块"推的。')
    A('4. 题型以**复习课**为准（四题中译日、五题日译中）。第一次课关于"四题连词成句／五题可能中译日"的说法已过期，只作理解用。')
    A('')
    A('---')
    A('')
    A('**复核方式**：每节课的时间码可直接对应 `lecture/final-g1y1/YYYYMMDD 第 N 次课_slim.mp3`；课本坐标按"印刷页＝PDF 页−10"。')
    OUT_MD.write_text('\n'.join(L) + '\n')
    return len(L)


# ─────────────────────────── ② HTML 页面 ───────────────────────────
def build_html(lessons):
    nav, cards = [], []
    nav.append('<div class="navitem" data-to="ov"><span class="ic">🧭</span><span>复习课口径与题型演变</span></div>')
    nav.append('<div class="navitem" data-to="idx"><span class="ic">🔎</span><span>考点总索引</span></div>')
    for les in lessons:
        nav.append(f'<div class="navitem" data-to="L{les["no"]}"><span class="ic">📘</span><span>第{les["no"]}次课 · {les["date"][4:6]}/{les["date"][6:]}</span></div>')
    nav.append('<div class="navitem" data-to="rev"><span class="ic">⏱</span><span>考点 → 课次·分钟</span></div>')
    nav.append('<div class="navitem" data-to="matrix"><span class="ic">🔗</span><span>交叉矩阵</span></div>')

    # 概览 + 索引
    idx = {}
    for les in lessons:
        for label, pat, sid in INDEX_ITEMS:
            if re.search(pat, les['raw']):
                idx.setdefault((label, sid), set()).add(les['no'])
    rows = ''.join(
        f'<tr><td>{html.escape(label)}</td><td><a class="deep" href="final.html#{sid}">#{sid}</a></td>'
        f'<td>{"、".join("第%d次课" % n for n in sorted(ns))}</td>'
        f'<td>{len(ns)} 次</td></tr>'
        for (label, sid), ns in sorted(idx.items(), key=lambda x: (-len(x[1]), x[0][0])))
    ov = f"""
<section class="card" id="ov"><h2><span class="ic">🧭</span>复习课口径与题型演变</h2>
<p>这 12 节课是**上课内容**，最后一节复习课是**考试范围**。本页把两者对齐：每节课里落在范围上的东西＝考点注解（可点进 <a class="deep" href="final.html">final.html</a> 的详细版），不在范围上的＝读懂就好。</p>
<table><thead><tr><th>题</th><th>内容</th><th>分值</th><th>复习课口径</th></tr></thead><tbody>
<tr><td>一</td><td>漢字の発音</td><td>5</td><td>三张单词表里的**汉字词**（1-1／2-1／3-1）</td></tr>
<tr><td>二</td><td>漢字を書く</td><td>5</td><td>同上（假名→汉字）</td></tr>
<tr><td>三</td><td>語法</td><td>20</td><td>八篇课文的语法点，同一句型可换挖空位置</td></tr>
<tr><td>四</td><td>中译日</td><td>30</td><td>「表現と文型」**每一项的第一句**</td></tr>
<tr><td>五</td><td>日译中</td><td>30</td><td>老师点名 5 段（p2／p12／p24／p26／p29）＋课外 1 段</td></tr>
<tr><td>六</td><td>課外読解</td><td>10</td><td>课外，老师未讲</td></tr>
</tbody></table>
<div class="note"><b>题型演变（必须知道）</b>：第一次课按当时题型说明讲的是「第四大题＝连词成句」「第五大题他以为可能是中译日」，并说要向学校确认；到复习课已最终定为「四＝中译日 6 句、五＝日译中 6 段」。所以第一课说的"连词成句"不是错，只是**过期口径**——训练内容（默写十五句第一句）完全一致。</div>
</section>"""
    idxsec = f"""
<section class="card" id="idx"><h2><span class="ic">🔎</span>考点总索引：复习范围 → 出现在第几次课</h2>
<p class="hint">点右侧链接可直接跳到 <a class="deep" href="final.html">final.html</a> 的对应板块（那里有老师原话、课本页、四选项构造与答案）。</p>
<div class="tw"><table><thead><tr><th>正卷考点</th><th>详细版</th><th>讲过的课次</th><th>覆盖</th></tr></thead><tbody>{rows}</tbody></table></div>
</section>"""

    rev_rows = []
    for label, pat, sid in INDEX_ITEMS:
        hits = first_hits(lessons, pat, limit=6)
        cells = ''.join(
            (f'<a class="seek" href="{audio_url(lessons[n-1], t)}" target="_blank" rel="noopener">'
             f'第{n}次·{mmss(t)}</a>') if f"L{n}@{t}" in CLIPS else
            f'<span class="seek off">第{n}次·{mmss(t)}</span>'
            for n, t in hits)
        rev_rows.append(f'<tr><td>{html.escape(label)}</td>'
                        f'<td><a class="deep" href="final.html#{sid}">#{sid}</a></td>'
                        f'<td>{cells or "<span class=hint>未命中</span>"}</td></tr>')
    revsec = f'''
<section class="card" id="rev"><h2><span class="ic">⏱</span>考点 → 课次 · 分钟（点时间直接放录音）</h2>
<p class="hint">左边是复习课划定的考点，右边是老师**第几次课第几分钟**讲到的位置。点 <span class="seek">▶ 第11次·39:11</span> 会用浏览器打开该课录音并从那一秒开始放。</p>
<div class="tw"><table><thead><tr><th>考点</th><th>详细版</th><th>讲过的位置（课次 · 时间码）</th></tr></thead><tbody>{''.join(rev_rows)}</tbody></table></div>
<div class="note"><b>流量提示</b>：录音是 40 kbps 的单声道文件，**每节约 26 MB**；点一次 ≈ 只听一节里的一段（浏览器会先取回开头到播放点）。12 节全听 ≈ 316 MB。手机上只听某段建议点时间码，而不是整节播。</div>
</section>'''

    for les in lessons:
        mm = MAP[les['no']]
        pts = []
        for p in les['points']:
            anc = anchors_for(p['text'])
            chips = ''.join(f'<a class="chip" href="final.html#{a["id"]}">{html.escape(a["label"])}</a>' for a in anc)
            pts.append(f'<li>{seek_html(les, p.get("t", 0))}<span class="sec">{html.escape(clean(p["sub"] or p["sec"], 34))}</span>'
                       f'<span class="tx">{md_inline(clean(p["text"]))}</span>{chips}</li>')
        orals = []
        seen = set()
        for o in les['orals']:
            k = (o['jp'], o['cn'])
            if k in seen: continue
            seen.add(k)
            orals.append(f'<tr><td class="jp">{html.escape(o["jp"] or "（整段串讲 · 见本课原文）")}</td><td class="cn"><b>{html.escape(o["cn"])}</b></td></tr>')
        ovrows = ''
        if les['overview']:
            head = ''.join(f'<th>{md_inline(c)}</th>' for c in les['overview'][0])
            ovrows = f'<div class="tw"><table><thead><tr>{head}</tr></thead><tbody>' + ''.join(
                '<tr>' + ''.join(f'<td>{md_inline(c)}</td>' for c in r) + '</tr>' for r in les['overview'][1:]) + '</tbody></table></div>'
        secs = ''.join(
            f'<li>{seek_html(les, st)}{html.escape(clean(t, 78))}</li>'
            for st, t in les['timeline'] if not t.startswith('目录'))
        full = md2h(re.sub(r'^## 目录[\s\S]*?(?=^## )', '', les['raw'], flags=re.M))
        cards.append(f"""
<section class="card" id="L{les['no']}">
<h2><span class="ic">📘</span>第{les['no']}次课 · {les['date'][:4]}-{les['date'][4:6]}-{les['date'][6:]}　{html.escape(mm['theme'])}</h2>
<div class="meta">
  <a class="pill play" href="{audio_url(les)}" target="_blank" rel="noopener">▶ 听本课录音（{les['dur']}）</a>
  <span class="pill">考点注解 {len(les['points'])} 条</span>
  <span class="pill">口述译文 {len(set((o['jp'],o['cn']) for o in les['orals']))} 条</span>
  <span class="pill">对应正卷：{html.escape('／'.join(mm['paper']))}</span>
  <span class="pill ghost">源文件：考试/{html.escape(les['file'])}</span>
</div>
<div class="lvl"><span class="lvl-tag L1">速览 · 这节课和考试的接口</span>{ovrows}</div>
<div class="lvl"><span class="lvl-tag L2">考点注解 · 逐条带深链</span>
  <ul class="pts">{''.join(pts) or '<li>本课无〔考点〕标记</li>'}</ul>
</div>
<div class="lvl"><span class="lvl-tag L3">口述译文 · 老师亲口的中文</span>
  {'<div class="tw"><table class="orals"><thead><tr><th>日文</th><th>老师口述的中文</th></tr></thead><tbody>' + ''.join(orals) + '</tbody></table></div>' if orals else '<p>本课无口述译文记录。</p>'}
</div>
<div class="lvl"><span class="lvl-tag L3">全课时间轴</span><ul class="secs">{secs}</ul></div>
<details class="full"><summary>展开这节课的完整转写与课本解读（{len(les['raw'])//1000} 千字）</summary><div class="fullbody">{full}</div></details>
</section>""")
    matrix = """
<section class="card" id="matrix"><h2><span class="ic">🔗</span>交叉矩阵</h2>
<div class="tw"><table><thead><tr><th>题</th><th>一题（读音）</th><th>二题（汉字）</th><th>三题（语法）</th><th>四题（中译日）</th><th>五题（日译中）</th></tr></thead>
<tbody><tr><td>涉及课次</td><td>1·2·3·4</td><td>1·2·6·7·10</td><td>2·4·5·7·8·9·11·12</td><td>1·3·7</td><td>9·11</td></tr></tbody></table></div>
<p>读法：一、二题靠第 1／2／3／6／7／10 次课的单词表讲法；三题几乎压在所有课上；四题只与「表現と文型」有关（1／3／7 次课）；五题的两段点名段分别在第 9（2-3）与第 11（3-1）次课精讲过。</p>
</section>"""

    extra_css = """
.deep{color:#3556c9;text-decoration:none;font-weight:600;border-bottom:1px dashed #9fb4f0}
.deep:hover{background:#eef3ff}
.chip{display:inline-block;font-size:11.5px;padding:2px 8px;margin-left:6px;border-radius:99px;
background:#eef3ff;color:#3556c9;border:1px solid #d3e0ff;text-decoration:none;font-weight:600;white-space:nowrap}
.chip:hover{background:#4f7cff;color:#fff;border-color:#4f7cff}
.meta{display:flex;gap:8px;flex-wrap:wrap;margin:6px 0 4px}
.pill{font-size:11.5px;background:#f2f4fa;border:1px solid #e3e7f2;color:#41506f;padding:3px 10px;border-radius:99px;font-weight:600}
.pill.ghost{background:#fff;color:#8a93a8;font-weight:500}
ul.pts{list-style:none;margin:6px 0 0}
ul.pts li{position:relative;padding:8px 0 8px 0;border-bottom:1px dashed #eef0f6;font-size:13.6px;line-height:1.75}
ul.pts li:last-child{border-bottom:0}
ul.pts .sec{display:inline-block;font-size:11.5px;color:#5b6b93;background:#f4f6fc;border:1px solid #e6eaf5;
border-radius:6px;padding:1px 7px;margin-right:8px;vertical-align:1px}
ul.secs{list-style:none;margin:6px 0 0;font-size:13.2px;color:#3c465e}
ul.secs li{padding:3px 0}
code{background:#f1f3f9;border:1px solid #e3e7f2;border-radius:5px;padding:1px 5px;font-size:12.5px}
details.full{margin-top:14px;border:1px solid var(--line);border-radius:12px;background:#fcfcff}
details.full summary{cursor:pointer;padding:12px 14px;font-size:13.5px;font-weight:600;color:#3556c9}
details.full .fullbody{padding:4px 16px 18px;border-top:1px solid var(--line);max-height:none}
details.full .fullbody h2{font-size:15.5px;margin:16px 0 6px;border-left:3px solid #cfd8ea;padding-left:9px}
details.full .fullbody h3{font-size:14px;border-left:3px solid #e3e8f4}
details.full .fullbody blockquote.q{font-size:13px}
table.orals td.jp{color:#33406a;font-size:13px}
table.orals td.cn b{color:#0b6b4b}
.seek{display:inline-block;font-size:11px;color:#8a5a00;background:#fff6e5;border:1px solid #ffe0a8;
border-radius:5px;padding:0 5px;margin-right:6px;text-decoration:none;font-weight:700;white-space:nowrap}
.seek:hover{background:#ffb01f;color:#fff;border-color:#ffb01f}
.seek.off{background:#f6f7fb;border-color:#e7eaf3;color:#9aa3b8;font-weight:600}
.seek.off:hover{background:#f6f7fb;color:#9aa3b8;border-color:#e7eaf3}
.pill.play{background:#e9f6ee;border-color:#bfe4cd;color:#0b6b4b}
.pill.play:hover{background:#0b6b4b;color:#fff}
.note{margin-top:12px;background:#fffaf0;border:1px solid #fbe4b8;border-left:4px solid var(--amber);
border-radius:0 10px 10px 0;padding:12px 14px;font-size:13.6px;color:#5c4416}
body[data-mode="1"] .lvl.L2,body[data-mode="1"] .lvl.L3,body[data-mode="1"] details.full{display:none}
body[data-mode="2"] .lvl.L3:not(:first-of-type),body[data-mode="2"] details.full{display:none}
body[data-mode="2"] .lvl.L3{display:block}
"""
    doc = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="color-scheme" content="only light">
<title>12 节课 · 按复习课口径注解</title>
<style>{CSS_FINAL}{extra_css}</style></head>
<body data-mode="2">
<div class="app">
<aside class="sidebar" id="nav">
  <div class="brand"><h1>12 节课 · 考点注解</h1>
    <div class="sub">按最后复习课划定的范围<br>逐课注解 · 可深链到最终卷全解</div></div>
  <div class="modes"><button data-m="1">速览</button><button data-m="2">注解</button><button data-m="3">全部</button></div>
  <div class="nav-scroll">{''.join(nav)}</div>
  <div class="side-foot">12 份转写共约 {sum(len(l['raw']) for l in lessons)//10000} 万字<br>
    <a href="final.html">🎯 最终卷全解</a> · <a href="index.html">复习计划</a><br>
    <a href="kaochang.html">考场速写本</a></div>
</aside>
<div class="main">
  <div class="topbar">
    <button class="burger" id="burger">☰ 目录</button>
    <span class="ttl">12 节课 · 按复习课口径注解</span>
    <span class="badge">速览 / 注解 / 全部</span>
    <div class="mob-modes"><button data-m="1">速览</button><button data-m="2">注解</button><button data-m="3">全部</button></div>
    <div class="search"><span>🔍</span><input id="q" placeholder="搜索：保つ、てある、五段、段落…"></div>
  </div>
  <div class="wrap">
    <div class="hero"><h2>上课内容 × 考试范围</h2>
      <p>12 次课的完整转写与课本解读，全部按**最后一节复习课**的口径重新注解：落在范围内的 → 考点（点击直达详细版）；不在范围内的 → 读懂就好，不占复习时间。</p>
      <div class="kpis">
        <div class="kpi"><b>12</b>节课</div>
        <div class="kpi"><b>{sum(len(l['points']) for l in lessons)}</b>条考点注解</div>
        <div class="kpi"><b>{sum(len(set((o['jp'],o['cn']) for o in l['orals'])) for l in lessons)}</b>条老师口述译文</div>
        <div class="kpi"><b>6</b>道正卷大题</div>
      </div></div>
    {ov}{idxsec}{revsec}{''.join(cards)}{matrix}
  </div>
  <div class="foot">数据源：<code>考试/第 N 次课_YYYYMMDD_完整转写与课本解读.md</code>（12 份）＋期末复习录音点名段＋课本扫描页。
  本页为单文件自包含页面；考点深链指向 <a class="deep" href="final.html">final.html</a> 对应板块。</div>
</div></div>
<script>
const body=document.body,nav=document.getElementById('nav');
const btns=[...document.querySelectorAll('button[data-m]')];
function setMode(m){{body.dataset.mode=m;localStorage.setItem('lessonMode',m);
 btns.forEach(b=>b.classList.toggle('on',b.dataset.m===m));}}
btns.forEach(b=>b.onclick=()=>setMode(b.dataset.m));
setMode(localStorage.getItem('lessonMode')||'2');
document.addEventListener('keydown',e=>{{if(e.target.tagName==='INPUT')return;if('123'.includes(e.key))setMode(e.key);}});
document.querySelectorAll('.navitem').forEach(a=>a.onclick=()=>{{const el=document.getElementById(a.dataset.to);
 if(el)el.scrollIntoView({{behavior:'smooth',block:'start'}});nav.classList.remove('open');
 document.querySelectorAll('.navitem').forEach(x=>x.classList.remove('on'));a.classList.add('on');}});
const secs=[...document.querySelectorAll('section.card')];
const io=new IntersectionObserver(es=>es.forEach(e=>{{if(e.isIntersecting)
 document.querySelectorAll('.navitem').forEach(x=>x.classList.toggle('on',x.dataset.to===e.target.id));}}),
 {{rootMargin:'-45% 0px -50% 0px'}});
secs.forEach(s=>io.observe(s));
const bg=document.getElementById('burger');if(bg)bg.onclick=()=>nav.classList.toggle('open');
const q=document.getElementById('q');
q.oninput=()=>{{const v=q.value.trim().toLowerCase();
 document.querySelectorAll('.navitem').forEach(x=>{{const s=document.getElementById(x.dataset.to);
  const hit=!v||(s&&s.textContent.toLowerCase().includes(v));x.classList.toggle('hidden',!hit);}});}};
</script>
</body></html>"""
    doc = re.sub(r'\*\*([^*<>]{1,120})\*\*', r'<strong>\1</strong>', doc)
    OUT_HTML.write_text(doc)
    return len(doc)


def md_inline(t: str) -> str:
    t = html.escape(t, quote=False)
    t = re.sub(r'`([^`]+)`', r'<code>\1</code>', t)
    t = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', t)
    return t


if __name__ == '__main__':
    lessons = load()
    n_md = build_md(lessons)
    n_html = build_html(lessons)
    print(f'lessons={len(lessons)} md_lines={n_md} html_bytes={n_html}')
    for l in lessons:
        print(f"  第{l['no']}次课 {l['date']} 考点{len(l['points']):>2} 口述{len(set((o['jp'],o['cn']) for o in l['orals'])):>2} 章节{len(l['sections']):>2}")
