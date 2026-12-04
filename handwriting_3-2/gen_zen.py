#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_zen.py — 《必記必背・全量》数据生成器
从《期末考试全考点深度解读.md》逐节抽取考点 → data/KAOSHI_ZEN.json
  · 单词全量(§1.2+§2.2) / 句型全量(§3.1+§16) / 助词副词活用(§3.1 bullets)
  · Q5逐篇陷阱(§5.2) / 26词用法(§17) / 特殊动词+使役受身(§11.2手写)
  · 与现有86条(押题层)合并；KleeOne cmap 缺字校验；禁词扫描；去重
"""
import io, json, re, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
MD = '/home/user/期末考试全考点深度解读.md'

# ── KleeOne 覆盖 ──
from fontTools.ttLib import TTFont
_f = TTFont(os.path.join(BASE, 'fonts', 'KleeOne-Regular.ttf'))
CM = set()
for _t in _f['cmap'].tables:
    CM |= set(_t.cmap.keys())
def jp_ok(s):
    return all((ord(c) in CM or c.isspace()) for c in s)

FORBIDDEN = ['手抄','日中对译','考点核对','场景（电车）','不文明现象',
             '練1','練2','練3','練4','練5','答案','□','▍','批注覆盖自查']

LESSON_TITLES = {'1-1':'賢明な選択','1-2':'高校の恩師への手紙','1-3':'日本からのメール',
                 '2-1':'衣服と色','2-2':'部屋と色','2-3':'信号と色',
                 '3-1':'習慣とマナー','3-2':'透明な殻'}

lines = io.open(MD, encoding='utf-8').read().splitlines()
def sec(a, b): return lines[a-1:b]
def trows(ls): return [l for l in ls if l.startswith('|') and '---' not in l[:6]]
def cells(l): return [c.strip() for c in l.strip().strip('|').split('|')]
def smd(s): return s.replace('**','').strip()
def is_kana(s):
    return bool(s) and all(('぀' <= c <= 'ヿ') or ('ｦ' <= c <= 'ﾟ') or c.isascii() or c in '～〜·・' for c in s)
def norm(t): return re.sub(r'[\s～~、（）()「」＝=/／!！?？…·・→]', '', t)

PAT_TEXT = ['']          # 已出现句型模式（拼接串，子串去重）
def pat_dup(pat):
    k = norm(pat)
    if len(k) < 4:
        return False
    if k in PAT_TEXT[0]:
        return True
    PAT_TEXT[0] += k
    return False

JP_BREAK = set('（）()＝=→/／「」『』…—!?？、。：:；;★◎△％%')
def jp_fallback(text, minlen=2):
    best = cur = ''
    for ch in text:
        if ch.isspace() or ch in JP_BREAK or ord(ch) not in CM:
            if len(cur) > len(best):
                best = cur
            cur = ''
        else:
            cur += ch
    if len(cur) > len(best):
        best = cur
    return best if len(best) >= minlen else None

# ═══════ 0. 现有86条（押题层） ═══════
old = json.load(io.open(os.path.join(BASE, 'data', 'KAOSHI.json'), encoding='utf-8'))
REMAP = {
    '一、题型与模板':        '一、题型与模板',
    '二、汉字读音 TOP25':    '二、汉字读音 TOP25（押题层）',
    '三、形近字·同音字':      '四、形近字·同音字',
    '四、易混辨析 20 组':     '五、跨课易混辨析 20 组',
    '五、中译日 15 句':       '八、中译日 15 句',
    '六、活用速查':          '九、活用速查（13动词＋使役受身）',
    '七、翻译踩点':          '十、Q5 逐篇细节陷阱',
    '八、惯用与文体':        '十二、惯用与文体',
}
buckets = {}
for s in old['segments']:
    ns = REMAP[s['section']]
    buckets.setdefault(ns, []).append({'jp': s['jp'], 'cn': s['cn'],
                                       'notes': list(s['notes']), 'section': ns})
flat_old = ''
for s in old['segments']:
    flat_old += s['jp'] + s['cn'] + ''.join(s['notes'])
seen_keys = {norm(s['jp'][:14]) for s in old['segments']}
def dup(jp):
    k = norm(jp)[:14]
    if k and k in seen_keys:
        return True
    seen_keys.add(k)
    return False

def emit(section, jp, cn, note):
    if not jp_ok(jp):
        return 'JPFAIL'
    if any(w in (jp + cn + note) for w in FORBIDDEN):
        return 'FORBIDDEN'
    buckets.setdefault(section, []).append(
        {'jp': jp, 'cn': cn, 'notes': [note], 'section': section})
    return None

stats = {}
def tick(tag):
    stats[tag] = stats.get(tag, 0) + 1

# ═══════ 1. 单词全量补遗（§1.2 + §2.2） ═══════
SEC_W = '三、Q1/Q2 单词全量补遗'
def parse_words(rng, tag):
    lesson = ''
    for l in sec(*rng):
        m = re.match(r'####\s+(\d+-\d+)', l)
        if m:
            lesson = m.group(1)
            continue
        if not l.startswith('|') or '---' in l[:6]:
            continue
        c = cells(l)
        if len(c) < 4 or c[0] in ('单词','读音','单词（Q2反向）') or set(c[0]) <= set('-: '):
            continue
        w, r, trap, lv = c[0], c[1], c[2], c[3]
        if is_kana(w) and not is_kana(r):
            w, r = r, w                      # §2.2 读音在前
        for ww in re.split(r'[／/]', w):
            ww = ww.strip().split('（')[0]
            rr = r.strip().split('（')[0]
            if not ww or not rr:
                continue
            if ww in flat_old or dup(ww):
                continue
            jp = f'{ww}＝{rr}'
            cn = trap if trap and trap != lv else '单词表可考汉字词'
            note = f'{lv}｜{lesson or "单词表"}｜Q2反向自测'
            if emit(SEC_W, jp, cn, note) is None:
                tick('词')
    # 补充行
    for l in sec(*rng):
        if '补充' not in l:
            continue
        for ww, rr in re.findall(r'([一-龯々]+)（([ぁ-んァ-ヶー]+)）', l):
            if ww in flat_old or dup(ww):
                continue
            if emit(SEC_W, f'{ww}＝{rr}', '课文正文补充·可考', '◎｜正文补充｜Q2反向自测') is None:
                tick('词补')
parse_words((104, 310), 's12')
parse_words((354, 537), 's22')

# ═══════ 2. Q3 句型全量（§3.1 表格未命中 + §16 补遗） ═══════
SEC_P = '六、Q3 句型全量（逐课）'
def emit_pat(lesson, pat, example, point, lv, src):
    pat, example, point = smd(pat), smd(example), smd(point)
    if norm(pat) in norm(flat_old) or pat_dup(pat):
        return False                          # 押题层已覆盖/已收
    full = f'{pat}　{example}' if example else pat
    if jp_ok(full):
        jp, cn = full, point or pat
    elif jp_ok(pat):
        jp, cn = pat, point or pat
    elif example and jp_ok(example):
        jp, cn = example, f'{pat}｜{point}' if point else pat
    else:
        return False
    if dup(jp):
        return False
    note = f'{lesson}｜{src}｜{lv}' if lv else f'{lesson}｜{src}'
    if emit(SEC_P, jp, cn, note) is None:
        tick('句型')
        return True
    return False

lesson = ''
for l in sec(550, 763):
    m = re.match(r'####\s+(\d+-\d+)', l)
    if m:
        lesson = m.group(1); continue
    if not l.startswith('|'):
        continue
    c = cells(l)
    if len(c) < 4 or not (c[0].startswith('～') or c[0].startswith('~')):
        continue
    emit_pat(lesson, c[0], c[1], c[2], c[3], '§3.1')

# §16 补遗
lesson = ''
def handle16(l):
    global lesson
    m = re.match(r'###\s+16\.\d+\s+(\d+-\d+)', l)
    if m:
        lesson = m.group(1)
    m = re.match(r'####\s+(\d+-\d+)', l)
    if m:
        lesson = m.group(1)
    # 敬语四层表
    if l.startswith('|') and '敬语类型' in l:
        return 'keigo_hdr'
    return None

mode = None
for l in sec(3007, 3184):
    st = handle16(l)
    if st:
        mode = st; continue
    if l.startswith('### ') or l.startswith('#### '):
        mode = None
    # 通用表
    if l.startswith('|') and '---' not in l[:6]:
        c = cells(l)
        if len(c) >= 4 and c[0] not in ('#','敬语类型','敬语类型 ') and not c[0].startswith('句型'):
            if mode == 'keigo_hdr' or '敬语' in c[0]:
                jp, cn = smd(c[1]), f'{smd(c[0])}→{smd(c[2])}｜{smd(c[3])}'
                if jp_ok(jp) and not dup(jp) and emit('六、Q3 句型全量（逐课）', jp, cn, f'{lesson}｜敬语四层') is None:
                    tick('敬语')
            elif c[0].isdigit():
                # | # | 语法 | 课文实例 | 考点提示 |
                pat, ex, pt = smd(c[1]), smd(c[2]), smd(c[3])
                emit_pat(lesson, pat, ex, pt, '', '§16')
        continue
    # 编号列表 / bullet
    m = re.match(r'^(?:\d+\.\s+|-\s+)(.+)$', l)
    if m and not l.startswith('#'):
        body = smd(m.group(1))
        if not body:
            continue
        mp = re.match(r'^(.*?)(?:「([^」]+)」)(.*)$', body)
        if mp and mp.group(2):
            pat, ex, tail = mp.group(1).strip(), mp.group(2), mp.group(3)
            if pat and pat_dup(pat):
                continue
            expl = re.split(r'——|＝|=', tail)
            expl = expl[-1] if len(expl) > 1 else tail
            cand = f'{pat}　「{ex}」' if pat else f'「{ex}」'
            if jp_ok(cand):
                jp = cand
            elif jp_ok(f'「{ex}」'):
                jp = f'「{ex}」'
            else:
                jp = None
            if jp and not dup(jp):
                cn = expl.strip('　 ——–-') or pat or body
                note = f'{lesson}｜§16补遗'
                if emit(SEC_P, jp, cn, note) is None:
                    tick('句型16')
        else:
            # 无引例：取日文核心做jp
            runs = re.findall(r'[一-鿿ぁ-んァ-ヶー々〆ヶ〇〜～]+(?:[一-鿿ぁ-んァ-ヶー々〆ヶ〇〜～0-9A-Za-z]*)+', body)
            jp = next((r for r in runs if jp_ok(r) and len(r) >= 4), None)
            if jp and not dup(jp):
                cn = body if not jp_ok(body) else f'{lesson}·§16补遗要点'
                if emit(SEC_P, jp, cn, f'{lesson}｜§16补遗') is None:
                    tick('句型16b')

# ═══════ 3. 助词·副词·活用 bullets（§3.1） ═══════
SEC_A = '七、Q3 助词·副词·活用（逐课）'
lesson = ''
for l in sec(550, 763):
    m = re.match(r'####\s+(\d+-\d+)', l)
    if m:
        lesson = m.group(1); continue
    mb = re.match(r'^\*\*【(助词|副词|活用)】\*\*[：:]?(.*)$', l)
    if not mb:
        continue
    label, rest = mb.group(1), mb.group(2)
    for item in rest.split('｜'):
        item = smd(item).strip()
        if not item or item.startswith('——'):
            continue
        mi = re.match(r'^(.{1,6}?)（(.+)）$', item)
        if mi and len(mi.group(2)) >= 4 and jp_ok(mi.group(2)):
            jp = mi.group(2)
        else:
            jp = item
        if not jp_ok(jp):
            jp = jp_fallback(item)
            if jp is None:
                continue
        if dup(jp):
            continue
        cn = f'{lesson}《{LESSON_TITLES.get(lesson,"")}》{label}：原句挖空考点'
        note = f'{label}｜{lesson}｜{item}'
        if emit(SEC_A, jp, cn, note[:80]) is None:
            tick('助词')

# ═══════ 4. Q5 逐篇细节陷阱（§5.2） ═══════
SEC_T = '十、Q5 逐篇细节陷阱'
lesson = ''
for l in sec(1363, 1473):
    m = re.match(r'####\s+(\d+-\d+)', l)
    if m:
        lesson = m.group(1); continue
    if not l.startswith('|') or '---' in l[:6]:
        continue
    c = cells(l)
    if len(c) < 3 or c[0] == '陷阱类型' or set(c[0]) <= set('-: '):
        continue
    jp, cn, typ = smd(c[1]), smd(c[2]), smd(c[0])
    if not jp_ok(jp):
        fb = jp_fallback(jp, minlen=3)
        if fb is None:
            print('  陷阱纯中文跳过:', jp[:30]); continue
        cn = f'{cn}｜原文：{jp}'
        jp = fb
    if dup(jp):
        continue
    if emit(SEC_T, jp, cn, f'{lesson}｜{typ}') is None:
        tick('陷阱')

# ═══════ 5. §17 言葉の使い方 26词 ═══════
SEC_U = '十一、言葉の使い方 26 词用法'
lesson = ''
i = 0
s17 = sec(3185, len(lines))
while i < len(s17):
    l = s17[i]
    m = re.match(r'###\s+17\.\d+\s+第(\d)课', l)
    if m:
        lesson = f'第{m.group(1)}课'
    mh = re.match(r'^####\s+\d+\.\s+(.+)$', l)
    if mh:
        head = smd(mh.group(1))
        # 找要点行
        point = ''
        for j in range(i+1, min(i+8, len(s17))):
            t = s17[j]
            if t.startswith('####') or t.startswith('###'):
                break
            if t.startswith('|') and '---' not in t[:6] and '例句' not in t:
                cc = cells(t)
                if len(cc) >= 3 and cc[-1]:
                    point = smd(cc[-1]); break
            if t.startswith('**') and len(t) > 10:
                point = smd(t); break
            if t.startswith('- ') and len(t) > 10:
                point = smd(t[2:]); break
        mp = re.match(r'^(.+?)（(.+?)）\s*·\s*(.+?)——(.+)$', head)
        mp2 = re.match(r'^(.+?)\s*·\s*(.+?)——(.+)$', head)
        if mp:
            jp = f'{mp.group(1)}（{mp.group(2)}）'
            cn = f'{mp.group(3)}——{mp.group(4)}'
        elif mp2:
            jp, cn = mp2.group(1), f'{mp2.group(2)}——{mp2.group(3)}'
        else:
            jp, cn = head.split('·')[0].strip(), head
        if not jp_ok(jp):
            i += 1; continue
        k2 = norm(jp + cn)[:24]
        if k2 in seen_keys:
            i += 1; continue
        seen_keys.add(k2)
        note = f'{lesson}｜{(point or head)[:60]}'
        if emit(SEC_U, jp, cn, note) is None:
            tick('词用法')
    i += 1

# ═══════ 6. 特殊动词4行 + 使役受身（§11.2 / 押题） ═══════
SEC_V = '九、活用速查（13动词＋使役受身）'
extra = [
    ('ある：あって・あれば・ある／なければ（受身・使役なし）',
     '存在动词特殊：无被动无使役；なければ＝没有（但なければなりません例外常用）',
     '§11.2特殊动词'),
    ('いる：いて・いれば／てある（結果残存）・ている（継続）',
     '与てある/ている的区分＝Q3高频；贴ってある（贴在上面）',
     '§11.2特殊动词'),
    ('できる：できれば・できる／留学できたら（假定）',
     '可能形原形＝できる；できたら表愿望实现（押题15句型用例）',
     '§11.2特殊动词'),
    ('わかる：わかって・わかれば・わかれる（可能）／わかるようになる',
     '自动词可能形＝わかるれる；分かれる（分开）≠わかれる（能懂）形近陷阱',
     '§11.2特殊动词'),
    ('使役受身＝させられる：五段かせられる・一段させられる（書かせられる／感じさせられる）',
     '使役＋被动＝让别人…；押题第33、40题原题（思い出＿＿／感じ＿＿）',
     'Q3押题原题'),
]
for jp, cn, note in extra:
    if dup(jp):
        continue
    if emit(SEC_V, jp, cn, note) is None:
        tick('活用补')

# ═══════ 组装输出 ═══════
ORDER = ['一、题型与模板','二、汉字读音 TOP25（押题层）', SEC_W,
         '四、形近字·同音字','五、跨课易混辨析 20 组', SEC_P, SEC_A,
         '八、中译日 15 句', SEC_V, SEC_T, SEC_U, '十二、惯用与文体']
segs = []
n = 0
for sname in ORDER:
    for s in buckets.get(sname, []):
        n += 1
        segs.append({'seg': str(n), 'section': sname,
                     'jp': s['jp'], 'cn': s['cn'], 'notes': s['notes']})
# 兜底：未归入 ORDER 的
for sname, lst in buckets.items():
    if sname not in ORDER:
        print('!! 未归类分区:', sname, len(lst))
        for s in lst:
            n += 1
            segs.append({'seg': str(n), 'section': sname,
                         'jp': s['jp'], 'cn': s['cn'], 'notes': s['notes']})

out = {'meta': {'title_jp': '必記必背・全量', 'title_cn': '全考点速记',
                'name': '陈冠臻', 'student_id': '20261210050'},
       'segments': segs}
io.open(os.path.join(BASE, 'data', 'KAOSHI_ZEN.json'), 'w', encoding='utf-8').write(
    json.dumps(out, ensure_ascii=False, indent=1))

# ═══════ 校验报告 ═══════
print('分区统计：')
for sname in ORDER:
    print(f'  {sname}: {len(buckets.get(sname, []))}')
print('抽取计数:', stats)
print('总条数:', len(segs))
# 全量 jp 复检
fails = [s['seg'] for s in segs if not jp_ok(s['jp'])]
fors = [s['seg'] for s in segs if any(w in s['jp']+s['cn']+ ''.join(s['notes']) for w in FORBIDDEN)]
empt = [s['seg'] for s in segs if not s['cn'] or not s['notes']]
print('JP缺字:', fails or '无 ✓', '| 禁词:', fors or '无 ✓', '| 空项:', empt or '无 ✓')
