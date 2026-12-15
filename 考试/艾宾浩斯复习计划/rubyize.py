# -*- coding: utf-8 -*-
"""日文汉字注音（ruby furigana）生成器——pykakasi + 专名校正。"""
import re
import pykakasi

kks = pykakasi.kakasi()
KANJI = re.compile(r'[一-鿿]')
CIRCLED = re.compile('[①-⑳]')

# 专名校正（先于 pykakasi 切分）
OVERRIDES = [('孫敏', 'そんみん'), ('姜文', 'ジャン・ウェン'), ('王菲', 'ワン・フェイ'),
             ('四校', 'よんこう'), ('日本', 'にほん')]
OVERRIDE_RE = re.compile('|'.join(re.escape(k) for k, _ in OVERRIDES))

def _ruby(text, reading):
    return f'<ruby>{text}<rt>{reading}</rt></ruby>'

def annotate(text):
    text = CIRCLED.sub('', text)
    out, last = [], 0
    for m in OVERRIDE_RE.finditer(text):
        out.append(_annot_gap(text[last:m.start()]))
        out.append(_ruby(m.group(0), dict(OVERRIDES)[m.group(0)]))
        last = m.end()
    out.append(_annot_gap(text[last:]))
    return _post_fix(''.join(out))

def _annot_gap(s):
    if not s:
        return ''
    out = []
    for seg in kks.convert(s):
        orig, kana = seg['orig'], seg.get('hira', '')
        if not KANJI.search(orig):
            out.append(orig)
            continue
        runs = []
        for ch in orig:
            k = 'k' if KANJI.match(ch) else 'n'
            if runs and runs[-1][0] == k:
                runs[-1][1] += ch
            else:
                runs.append([k, ch])
        i = 0
        segs = []
        for idx, (k, txt) in enumerate(runs):
            if k == 'n':
                if kana.startswith(txt, i):
                    i += len(txt)
                    segs.append(txt)
                else:
                    j = kana.find(txt, i)
                    if j != -1:
                        if i < j:
                            segs.append(_ruby('?', kana[i:j]))
                        i = j + len(txt)
                        segs.append(txt)
                    else:
                        segs.append(txt)
                        i = min(len(kana), i + len(txt))
            else:
                if idx + 1 < len(runs):
                    nxt = runs[idx + 1][1]
                    j = kana.find(nxt, i)
                    if j != -1:
                        segs.append(_ruby(txt, kana[i:j]))
                        i = j
                    else:
                        segs.append(_ruby(txt, kana[i:]))
                        i = len(kana)
                else:
                    segs.append(_ruby(txt, kana[i:]))
                    i = len(kana)
        out.append(''.join(segs))
    return ''.join(out)

# ===== 词库校对（针对语料人工核对）=====
STR_FIXES = [
    ('<ruby>日本<rt>にほん</rt></ruby><ruby>人<rt>にん</rt></ruby>', '<ruby>日本人<rt>にほんじん</rt></ruby>'),
    ('<ruby>専攻科<rt>せんこうか</rt></ruby><ruby>目<rt>め</rt></ruby>', '<ruby>専攻科目<rt>せんこうかもく</rt></ruby>'),
    ('マンガ<ruby>家<rt>いえ</rt></ruby>', 'マンガ<ruby>家<rt>か</rt></ruby>'),
    ('<ruby>一<rt>いち</rt></ruby>か<ruby>月<rt>がつ</rt></ruby>', '<ruby>一<rt>いっ</rt></ruby>か<ruby>月<rt>げつ</rt></ruby>'),
    # 上下文校验：迭字须整体注音；多音字只在对应搭配中修正。
    ('した<ruby>後<rt>のち</rt></ruby>は', 'した<ruby>後<rt>あと</rt></ruby>は'),
    ('<ruby>時<rt>ときどき</rt></ruby>々', '<ruby>時々<rt>ときどき</rt></ruby>'),
    ('<ruby>少<rt>しょうしょう</rt></ruby>々', '<ruby>少々<rt>しょうしょう</rt></ruby>'),
    ('<ruby>様<rt>さまざまな</rt></ruby>々な', '<ruby>様々<rt>さまざま</rt></ruby>な'),
    ('<ruby>国<rt>くにぐに</rt></ruby>々', '<ruby>国々<rt>くにぐに</rt></ruby>'),
    ('<ruby>人<rt>ひとびと</rt></ruby>々', '<ruby>人々<rt>ひとびと</rt></ruby>'),
    ('<ruby>悠<rt>ゆうゆう</rt></ruby>々', '<ruby>悠々<rt>ゆうゆう</rt></ruby>'),
    ('<ruby>片<rt>へん</rt></ruby>ひざ', '<ruby>片<rt>かた</rt></ruby>ひざ'),
    ('<ruby>絶<rt>ぜ</rt></ruby>って', '<ruby>絶<rt>た</rt></ruby>って'),
    ('<ruby>遮<rt>しゃ</rt></ruby>って', '<ruby>遮<rt>さえぎ</rt></ruby>って'),
    ('<ruby>各国語<rt>かくこくご</rt></ruby><ruby>訳<rt>わけ</rt></ruby>', '<ruby>各国語<rt>かっこくご</rt></ruby><ruby>訳<rt>やく</rt></ruby>'),
    ('<ruby>鮮<rt>せん</rt></ruby>やか', '<ruby>鮮<rt>あざ</rt></ruby>やか'),
    ('<ruby>今年<rt>こんねん</rt></ruby>の<ruby>初<rt>はじ</rt></ruby>め', '<ruby>今年<rt>ことし</rt></ruby>の<ruby>初<rt>はじ</rt></ruby>め'),
    ('<ruby>二年<rt>にねん</rt></ruby><ruby>生<rt>なま</rt></ruby>', '<ruby>二年<rt>にねん</rt></ruby><ruby>生<rt>せい</rt></ruby>'),
    ('<ruby>着<rt>ちゃく</rt></ruby>、<ruby>反対', '<ruby>着<rt>き</rt></ruby>、<ruby>反対'),
    ('<ruby>着<rt>ちゃく</rt></ruby>ます', '<ruby>着<rt>き</rt></ruby>ます'),
    ('<ruby>故郷<rt>こきょう</rt></ruby>が', '<ruby>故郷<rt>ふるさと</rt></ruby>が'),
    ('<ruby>風<rt>かぜ</rt></ruby>があった', '<ruby>風<rt>ふう</rt></ruby>があった'),
]
PAIR_FIXES = {
    ('人', 'にん'): 'ひと',
    ('小', 'ちー'): 'ちい',
    ('並', 'な'): 'なら',
    ('彼', 'か'): 'かれ',
    ('種', 'たね'): 'しゅ',
    ('役立', 'やくた'): 'やくだ',
    ('最', ''): 'もっと',
    ('数', 'かず'): 'すう',
    ('寒', ''): 'さむ',
    ('色合', ''): 'いろあ',
    ('示', ''): 'しめ',
    ('急', ''): 'いそ',
}

def _post_fix(s):
    for a, b in STR_FIXES:
        s = s.replace(a, b)
    def repl(m):
        k, r = m.group(1), m.group(2)
        new = PAIR_FIXES.get((k, r))
        return f'<ruby>{k}<rt>{new}</rt></ruby>' if new else m.group(0)
    return re.sub(r'<ruby>([^<]+)<rt>([^<]*)</rt></ruby>', repl, s)
