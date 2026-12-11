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
