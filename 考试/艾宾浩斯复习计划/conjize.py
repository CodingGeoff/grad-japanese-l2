# -*- coding: utf-8 -*-
"""动词变位标注器（页面可关闭的标注层）
================================================================
在日文文本中识别动词活用，注入：

  <span class="vf" tabindex="0" data-vtip="…">満<rt>…</rt>ち<i class="vf-chip">た形</i><span class="vf-full">満ちる→満ち｜连用形＋て</span></span>

页面级三档开关（body 类名；index.html 中由 #vfBtn 循环切换，默认 chip）：
  vf-mode-off   关闭：不显示徽章 / 完整详情，tooltip 亦不出现
  vf-mode-chip  开（默认）：动词右上角小徽章（形名），悬停/点击看完整详情
  vf-mode-full  全：徽章 + 完整变形信息常显

注入点：
  build_site.py → overview / 24 天文档（add_ruby 之后）
  conjize.py CLI → docs/lessons.js（课文 sents/titleHtml、必背句 ruby，幂等重注入）

幂等：annotate() 先 strip 自己曾注入的 <span class="vf">，再重新注入，重复运行稳定。
依赖：fugashi + unidic-lite；缺失时退化为"剥掉已注入标记、不再注入"，不会报错。
"""
import re

try:
    import fugashi
    _TAGGER = fugashi.Tagger()
    HAVE = True
except Exception as _e:  # 缺 fugashi：退化为仅剥离
    HAVE = False
    _err = _e

TAG = re.compile(r'<[^>]+>')
# 本模块注入的完整 span.vf 结构（内外共两层 span，中间无其它 span.vf 嵌套）
VF_BLOCK = re.compile(r'<span class="vf"[^>]*>(.*?)<i class="vf-chip">.*?</i><span class="vf-full">.*?</span></span>', re.S)

# ------------------------------------------------------------------ 基础
def strip_markers(html: str) -> str:
    """解除已注入的 <span class="vf"> 包裹层（保留内部原内容），可重复运行。"""
    prev = None
    while prev != html:
        prev = html
        html = VF_BLOCK.sub(lambda m: m.group(1), html)
    return html

def _plain_map(h: str):
    """纯文本 +「每个字符 → 原文 html 中的位置」映射；<rt> 内注音不计入纯文本。
    另返回 groups：[(plain_start, plain_end, html_start, html_end)]——每个 <ruby> 元素为一个原子块，
    动词 token 与 ruby 相交时整体扩到 <ruby> 外侧（不允许 span 切进 ruby/rt 内）。"""
    out, mapping, groups = [], [], []
    i, n = 0, len(h)
    while i < n:
        if h.startswith('<ruby>', i):
            j = h.find('</ruby>', i)
            if j == -1:
                j = n
            inner = h[i + 6:j]
            rtj = inner.find('<rt>')
            rte = inner.find('</rt>', rtj) if rtj != -1 else -1
            if rtj != -1 and rte != -1:
                base = inner[:rtj]
                ps = len(out)
                for k, ch in enumerate(base):
                    out.append(ch)
                    mapping.append(i + 6 + k)
                groups.append((ps, len(out), i, j + 7))
                i = j + 7
                continue
            # 结构异常：把内层按无标签文本取出兜底
            txt = TAG.sub('', inner)
            for k, ch in enumerate(txt):
                out.append(ch)
                mapping.append(min(i + 6 + k, j))
            i = j + 7
            continue
        if h[i] == '<':
            j = h.find('>', i)
            i = (j + 1) if j != -1 else n
            continue
        out.append(h[i])
        mapping.append(i)
        i += 1
    return ''.join(out), mapping, groups

# ---------------------------------------------------------------- 词类 ↔ 动词大类
def _major(ctype: str):
    ctype = ctype or ''
    if 'サ行変格' in ctype:
        sub = 'サ行変格·感ず型' if '感ず' in ctype else 'サ行変格'
        return 'サ变动词', 'する'
    if 'カ行変格' in ctype:
        return 'カ变动词', '来る'
    if '上一段' in ctype:
        return '一段动词', '上一段'
    if '下一段' in ctype:
        return '一段动词', '下一段'
    if ctype.startswith(('五段', '文語四段')):
        row = ctype.split('-')[-1] if '-' in ctype else ctype
        return '五段动词', row
    return '动词', ctype or '其他'

# 各段位变化（五段）
_A = {'う': 'わ', 'く': 'か', 'ぐ': 'が', 'す': 'さ', 'つ': 'た', 'ぬ': 'な', 'ぶ': 'ば', 'む': 'ま', 'る': 'ら'}
_I = {'う': 'い', 'く': 'き', 'ぐ': 'ぎ', 'す': 'し', 'つ': 'ち', 'ぬ': 'に', 'ぶ': 'び', 'む': 'み', 'る': 'り'}
_E = {'う': 'え', 'く': 'け', 'ぐ': 'げ', 'す': 'せ', 'つ': 'て', 'ぬ': 'ね', 'ぶ': 'べ', 'む': 'め', 'る': 'れ'}
_O = {'う': 'お', 'く': 'こ', 'ぐ': 'ご', 'す': 'そ', 'つ': 'と', 'ぬ': 'の', 'ぶ': 'ぼ', 'む': 'も', 'る': 'ろ'}

def _last_kana(dict_form: str):
    for ch in reversed(dict_form or ''):
        if 'ぁ' <= ch <= 'ん' or 'ァ' <= ch <= 'ン':
            return ch.lower()
    return ''

# ---------------------------------------------------------------- 形态命名
def _form_label(cform, n1, n2):
    """→ (chip 短标签, 完整形名, 含义说明)"""
    n1, n2 = n1 or '', n2 or ''
    cform = cform or ''
    is_renyou = cform.startswith('連用形')
    if cform == '連用形-促音便':
        renyou_base = '连用形（促音便）'
    elif cform == '連用形-イ音便':
        renyou_base = '连用形（イ音便）'
    elif cform == '連用形-撥音便':
        renyou_base = '连用形（拨音便）'
    else:  # 連用形-一般 / 連用形-省略 等口语缩略
        renyou_base = '连用形'

    if is_renyou:
        base = renyou_base
        # ました形：连用 + まし/ませ/ます + た/だ
        if n1 in ('ました', 'ましょう', 'ましょうか'):
            if n1 == 'ました':
                return 'ました形', '連用形＋ました', '一般过去肯定（ます形の过去·礼貌）'
            return 'ましょう形', '連用形＋ましょう', '意志·劝诱（……吧·我来做吧）'
        if n1 in ('まし', 'ませ', 'ます'):
            if n2 in ('た', 'だ'):
                return 'ました形', '連用形＋ました', '一般过去肯定（ます形の过去·礼貌）'
            if n2 == 'たり':
                return 'ました形', '連用形＋ましたり', 'ます＋たり（礼貌体·列举：又…又…）'
            if n2 == 'たら':
                return 'ましたら形', '連用形＋ましたら', 'ます＋たら（礼貌体·完了条件）'
            return 'ます形', '連用形＋ます', '现在肯定（礼貌体·ます形）'
        if n1 == 'たい':
            return 'たい形', base + '＋たい', '希望（想～）'
        if n1 == 'ながら':
            return 'ながら形', base + '＋ながら', '连用形＋ながら（边～边～，同时进行）'
        if n1 in ('て', 'で'):
            return 'て形', base + ('＋て' if n1 == 'て' else '＋で'), '连接·请求·中顿·补助动词（て形）'
        if n1 in ('た', 'だ'):
            if n2 == 'り' or n1 + n2 in ('たり', 'だり') or n2 == 'り':
                return 'たり形', base + '＋たり', '列举（又…又…）'
            return 'た形', base + '＋た', '一般过去肯定（た形）'
        if n1 in ('たり', 'だり'):
            return 'たり形', base + '＋たり', '列举（又…又…）'
        if n1 in ('たら', 'だら'):
            return 'たら形', base + '＋たら', '完了条件（如果～的话）'
        if n1 in ('かた', '方'):
            return '连用・名词化', base, '连用形名词化（与“方”同构，如 読み＝读法）'
        # 下接补助动词・名词等 → 中顿（連用形中顿法）
        return '连用形', base, '连用形中顿（句中连接·中顿法）'

    if cform == '連体形-一般' or cform == '連体':
        return '连体形', '連体形', '连体形（修饰名词·作定语）'

    if cform in ('終止形-一般', '終止形'):
        if n1 in ('でしょう', 'だろう'):
            return '推量形', '辞書形＋でしょう／だろう', '推量（……吧·我想应该）'
        if n1 == 'まい':
            return 'まい形', '辞書形＋まい', '否定推量（不会吧）'
        return '辞书形', '辞书形（終止形）', '普通体终止（句末·辞书形）'

    if cform == '未然形-一般':
        if n1 in ('ない', 'ず', 'なく', 'なけれ', 'なかっ'):
            return 'ない形', '未然形＋ない／ず', '否定（不～）'
        if n1 in ('れ', 'られ', 'れる', 'られる'):
            return '受身/可能', '未然形＋れる／られる', '被动（受身）或可能（依语境）'
        if n1 in ('せる', 'させる', 'させ', 'ささ'):
            return '使役', '未然形＋させる', '使役（让～·使～）'
        if n1 in ('う', 'よう'):
            return '意志形', '未然形＋う／よう', '意志·劝诱（想～吧）'
        return '未然形', '未然形', '未然形（否定/受身/使役的活用基）'

    if cform == '未然形-サ':
        return '使役', '未然形（サ变）＋させる', 'する 的不定形（さ）＋せる／させる（使役）'

    if cform == '仮定形-一般':
        return 'ば形', '仮定形＋ば', '假定（如果～就～）'

    if cform == '命令形':
        return '命令形', '命令形', '命令语气（……せよ／……え）'

    if cform == '意志推量形':
        return '意志形', '意志推量形（～よう）', '意志·劝诱（想～吧）'

    return cform.replace('-', '·'), cform, ''

# ---------------------------------------------------------------- 变化规则
def _change_rule(ctype, cform, surf, dict_form):
    ctype = ctype or ''
    maj, sub = _major(ctype)
    if maj == 'サ变动词':
        m = {'連用形-一般': 'する→し（ます／て 前）', '未然形-一般': 'する→し（ない 前）',
             '未然形-サ': 'する→さ（せる／させる 前）', '終止形-一般': 'する 无变化（句末）',
             '終止形': 'する 无变化（句末）', '連体形-一般': 'する 无变化（修饰名词）',
             '仮定形-一般': 'する→すれ（すれば）', '命令形': 'する→せよ',
             '意志推量形': 'する→しよう'}
        return m.get(cform, 'サ变' + cform)
    if maj == 'カ变动词':
        m = {'連用形-一般': '来る→き（きます／て 前）', '未然形-一般': '来る→こ（ない 前）',
             '終止形-一般': '来る 无变化（句末）', '終止形': '来る 无变化（句末）',
             '連体形-一般': '来る 无变化（修饰名词）', '仮定形-一般': '来る→くれ（くれば）',
             '命令形': '来る→こい', '意志推量形': '来る→こよう'}
        return m.get(cform, 'カ变' + cform)
    if maj == '一段动词':
        stem = dict_form[:-1] if dict_form.endswith('る') else dict_form
        if cform.startswith('連用形'):
            return f'一段动词词干不变（{stem}）＋連用形'
        if cform.startswith('未然形'):
            return f'一段动词词干不变（{stem}）＋ない／れる／られる'
        if cform in ('終止形-一般', '終止形', '連体形-一般'):
            return '辞书形 无变化'
        if cform == '命令形':
            return f'词干＋よ（{stem}よ）'
        if cform == '意志推量形':
            return f'词干＋よう（{stem}よう）'
        return f'一段动词 · {cform}'
    # 五段 / 文語四段
    last = _last_kana(dict_form)
    if cform == '連用形-一般':
        return f'连用形·う段→い段：{last}→{_I.get(last, "い段")}'
    if cform == '連用形-促音便':
        return f'促音便·う段→っ：{last}→っ（＋て／た）'
    if cform == '連用形-イ音便':
        return f'イ音便：く→い／ぐ→い（＋て／た；ぐ接过去为だ）'
    if cform == '連用形-撥音便':
        return f'拨音便：む・ぬ・ぶ→ん（＋で／だ）'
    if cform == '未然形-一般':
        dst = _A.get(last)
        if dst == 'わ':
            return '未然形·う段→わ（ワア行特例：う→わ）'
        return f'未然形·う段→あ段：{last}→{dst or "あ段"}'
    if cform == '仮定形-一般':
        return f'ば形·う段→え段：{last}→{_E.get(last, "え段")}（＋ば）'
    if cform == '命令形':
        return f'命令形·う段→え段：{last}→{_E.get(last, "え段")}'
    if cform == '意志推量形':
        return f'意志形·う段→お＋う：{last}→{_O.get(last, "お")}おう'
    if cform in ('終止形-一般', '終止形', '連体形-一般'):
        return '辞书形 无变化'
    return f'五段{sub} · {cform}'

# ---------------------------------------------------------------- HTML 构件
def _esc(s: str) -> str:
    return (s.replace('&', '&amp;').replace('"', '&quot;')
             .replace('<', '&lt;').replace('>', '&gt;'))

def _esc_text(s: str) -> str:
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def _tip(dict_form, maj_sub, surface, n1, n2, chip, full_name, meaning, rule):
    combos = {('まし', 'た'): 'ました', ('ませ', 'た'): 'ました', ('ます', 'た'): 'ました',
              ('まし', 'たり'): 'ましたり', ('まし', 'たら'): 'ましたら',
              ('た', 'り'): 'たり', ('だ', 'り'): 'だり', ('た', 'ら'): 'たら', ('だ', 'ら'): 'だら'}
    p1, p2 = n1 or '', n2 or ''
    combo = combos.get((p1, p2))
    if combo:
        nxt = combo
    else:
        nxt = p1 if p1 and p1 not in '。、，．,！!？?」』）)〉》］]……~' else ''
    lines = [f'原形　{dict_form}（{maj_sub}）',
             f'变形　{dict_form} → {surface}' + (f'＋{nxt}' if nxt else ''),
             f'变成　{full_name}']
    if meaning:
        lines.append(f'意味　{meaning}')
    lines.append(f'规则　{rule}')
    return '\n'.join(lines)

# N5 级别“过于简单”的变位：整个标注不注入（按用户 2026-12-11 确认）
# て形（含 で）/ ます形 • ました形 • ましょう形 / た形 / 連体形 / 連用形（中顿）/ 辞書形（終止・連体）/ ない形
SUPPRESS_CHIPS = {'て形', 'ます形', 'ました形', 'ましょう形', 'た形', 'ない形', '连用形', '连体形', '辞书形'}

# ---------------------------------------------------------------- 主入口
def annotate(html: str) -> str:
    html = strip_markers(html)
    if not HAVE:
        return html
    try:
        plain, mapping, atomics = _plain_map(html)
        if not plain:
            return html
        toks = list(_TAGGER(plain))

        pieces, cursor = [], 0
        for w in toks:
            surf = w.surface
            idx = plain.find(surf, cursor)
            if idx < 0:
                pieces.append(None)
                continue
            pieces.append((idx, idx + len(surf)))
            cursor = idx + len(surf)

        spans = []
        for j, (w, loc) in enumerate(zip(toks, pieces)):
            if loc is None or w.feature.pos1 != '動詞':
                continue
            a, b = loc
            surf = w.surface
            dict_form = (w.feature.orthBase if w.feature.orthBase and w.feature.orthBase != '*' else surf)
            n1 = toks[j + 1].surface if j + 1 < len(toks) else ''
            n2 = toks[j + 2].surface if j + 2 < len(toks) else ''
            maj, sub = _major(w.feature.cType or '')
            maj_sub = f'{maj}·{sub}' if sub and sub != maj else maj
            chip, full_name, meaning = _form_label(w.feature.cForm or '', n1, n2)
            if chip in SUPPRESS_CHIPS:
                continue  # N5 简单形：不注入任何标记
            rule = _change_rule(w.feature.cType or '', w.feature.cForm or '', surf, dict_form)
            vtip = _tip(dict_form, maj_sub, surf, n1, n2, chip, full_name, meaning, rule)
            full_txt = f'{dict_form}→{surf}｜{full_name}'
            spans.append((a, b, chip, full_txt, vtip))

        if not spans:
            return html
        spans.sort(key=lambda s: s[0])
        # 动词区间与 <ruby> 原子块相交时，扩到整个 <ruby> 外侧
        def expand(a, b):
            ha, hb = mapping[a], mapping[b - 1] + 1
            for ps, pe, hs, he in atomics:
                if a < pe and b > ps:   # 与该 ruby 相交
                    if ha > hs:
                        ha = hs
                    if hb < he:
                        hb = he
            return ha, hb

        out, pos2 = [], 0
        for a, b, chip, full_txt, vtip in spans:
            ha, hb = expand(a, b)
            out.append(html[pos2:ha])
            out.append(f'<span class="vf" tabindex="0" data-vform="{_esc(chip)}"'
                       f' data-vtip="{_esc(vtip)}">')
            out.append(html[ha:hb])
            out.append(f'<i class="vf-chip">{_esc_text(chip)}</i>'
                       f'<span class="vf-full">{_esc_text(full_txt)}</span></span>')
            pos2 = hb
        out.append(html[pos2:])
        return ''.join(out)
    except Exception as e:
        # 不阻塞构建，但必须留下痕迹便于定位数据异常
        import sys as _sys, traceback as _tb
        print('[conjize] annotate 失败，已退回无标注：', e, file=_sys.stderr)
        _tb.print_exc()
        return strip_markers(html)

# ---------------------------------------------------------------- CLI（lessons.js）
if __name__ == '__main__':
    import io, sys, json
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else src
    s = io.open(src, encoding='utf-8').read()
    sec_re = re.compile(r'(window\.PLAN\.(?:lessons|memorize) = )(\[.*?\])(;\s*\n)', re.S)

    def _walk(obj):
        if isinstance(obj, dict):
            for k, v in list(obj.items()):
                if k == 'sents' and isinstance(v, list):
                    obj[k] = [annotate(x) if isinstance(x, str) else x for x in v]
                elif k in ('titleHtml', 'ruby') and isinstance(v, str):
                    obj[k] = annotate(v)
                else:
                    _walk(v)
        elif isinstance(obj, list):
            for it in obj:
                _walk(it)

    def _section(mo):
        pre, body, post = mo.groups()
        try:
            arr = json.loads(body)
        except json.JSONDecodeError:
            return mo.group(0)
        _walk(arr)
        return pre + json.dumps(arr, ensure_ascii=False) + post

    s2 = sec_re.sub(_section, s)
    io.open(dst, 'w', encoding='utf-8').write(s2)
    print('conjize 注入完成:', dst)
