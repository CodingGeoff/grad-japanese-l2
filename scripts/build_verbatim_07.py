#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""由 06 逐字稿生成「07 重点加粗版」MD ＋ A4 PDF。

在 06 逐字稿原文一字不改的基础上，为「每一部分」（每个引文段落）加粗
最重要的词或句子，便于考前快速扫读：
  1. 含考试预警信号（考试／一定要／必须／要背／默写／扣分／点名／易错／考点／注意…）
     的句子优先整句加粗（过长时只取含信号的关键分句）；
  2. 否则加粗该段标题点名的核心语法／词条（べき／見える／〜てほしい…）；
  3. 再否则加粗段内 〔〕『』 中的日文关键词或定义句。

只加粗、不改写老师原话；PDF 复用 build_final_doc 的渲染（strong 为红色加粗）。

用法:
  python3 scripts/build_verbatim_07.py
"""
from __future__ import annotations
import pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_final_doc as finaldoc

ROOT = pathlib.Path(__file__).resolve().parent.parent
PACK = ROOT / "考试" / "考前36小时_听觉复习包"
SRC = PACK / "06_对应老师逐字稿_校正版.md"
MD_OUT = PACK / "07_对应老师逐字稿_重点加粗版.md"
PDF_OUT = PACK / "07_对应老师逐字稿_重点加粗版.pdf"

# 考试预警信号 → 权重
SIGNAL = {
    '一定要': 10, '必须': 10, '要背': 10, '默写': 10, '必考': 10, '锁定': 10,
    '不要写错': 10, '别写错': 10, '扣分': 9, '不扣分': 9, '得分': 8, '评分': 8,
    '考过': 9, '常考': 9, '会考': 9, '要考': 8, '点名': 9, '考点': 8,
    '考试': 7, '题型': 7, '出题': 7, '及格': 8, '75': 7, '五分': 7, '5 分': 7,
    '易错': 8, '容易错': 8, '抠出来': 8, '下划线': 8, '阅卷': 8, '重点': 7,
    '关键': 7, '核心': 6, '注意': 6, '记住': 7, '要记': 7, '以学校最终通知': 9,
    '为准': 6, '不要错': 9, '不能丢分': 9,
}
JP = re.compile(r'[\u3040-\u30ff]')
WAVE = r'[〜～]'
GENERIC = ('表現と文型', '言葉の使い方', '読む前に', '単語リスト')


def norm(s: str) -> str:
    """统一浪纹线，便于标签与正文匹配。"""
    return s.replace('～', '〜')


def term_re(t: str) -> str:
    """构造可匹配两种浪纹线的正则。"""
    return re.escape(norm(t)).replace('〜', WAVE)


def has_term(text: str, t: str) -> bool:
    return re.search(term_re(t), norm(text)) is not None


def label_terms(label: str) -> list[str]:
    """从段标题（｜之后）提取核心词／句型，长词优先。"""
    terms = set()
    label = norm(label)
    # 「…」『…』中的日文
    for m in re.findall(r'[「『]([^」』]+)[」』]', label):
        m = m.strip()
        if len(m) >= 2 and JP.search(m):
            terms.add(m)
    # 含波浪线的句型：整体 + 每个「〜xxx」片段 + 去掉波浪线后的裸词形
    for m in re.findall(r'〜[^＋/（）()\s、，,｜]+', label):
        m = m.rstrip('。')
        if len(m) >= 2:
            terms.add(m)
            if len(m) >= 3:
                terms.add(m[1:])
            for frag in re.split(r'(?=〜)', m):
                if len(frag) >= 3 and frag.startswith('〜'):
                    terms.add(frag)
    # 斜杠／＋／vs 分隔的日文词
    for part in re.split(r'[/／＋+vs\s]+', label):
        p = part.strip('（）()「」『』  ')
        if len(p) >= 2 and JP.search(p) and not any(c in p for c in '第段前后续讲全解'):
            terms.add(p)
    # 显式高频核心词
    for w in ['べき', 'らしい', '見える', '見せる', '見られる', 'まい', '青信号',
              '今こそ', 'お役に立つよう', '人目にあまる', '偏黑', '黒っぽい',
              '湿っぽく', 'ばすむ', 'てほしい', 'ためだ', 'において', 'における',
              'ということだ', 'にせよ', 'たり', 'かなわない', '着たまま', '音を立てる']:
        if w in label:
            terms.add(w)
    # 去掉过短、纯符号、以及泛化栏目标题
    terms = {t for t in terms
             if len(t) >= 2 and not re.fullmatch(r'[〜\s]+', t)
             and t not in GENERIC}
    return sorted(terms, key=len, reverse=True)


def split_sentences(text: str) -> list[str]:
    parts = re.split(r'(?<=[。！？])', text)
    return [p for p in parts if p.strip()]


def score_sentence(s: str, terms: list[str]) -> float:
    sc = sum(w for k, w in SIGNAL.items() if k in s)
    for t in terms:
        if has_term(s, t):
            sc += 4
    # 定义／解释句略加分
    if re.search(r'(就是|＝|即|表示|意思是|译|含义)', s):
        sc += 1.5
    # 长度过重略减分，避免整段加粗
    if len(s) > 140:
        sc -= 3
    return sc


def trim_to_clause(s: str, terms: list[str]) -> str:
    """句子过长时，取含最高权重信号／核心词的关键分句。"""
    clauses = re.split(r'(?<=[，；：])|(?=——)', s)
    clauses = [c for c in clauses if c.strip()]
    if not clauses:
        return s
    best = max(clauses, key=lambda c: score_sentence(c, terms) + (2 if len(c) <= 90 else -3))
    return best.strip()


def find_span(text: str, span: str) -> tuple[int, int] | None:
    """在原文中定位 span（兼容两种浪纹线），返回起止索引。"""
    span = span.strip()
    if not span or '**' in span:
        return None
    m = re.search(term_re(span), norm(text))
    if not m:
        return None
    return m.span()


def add_bold_once(text: str, span: str) -> str:
    """在 text 中把 span 的首次出现加粗（若未处于已有 ** 内）。"""
    loc = find_span(text, span)
    if loc is None:
        return text
    a, b = loc
    return text[:a] + '**' + text[a:b] + '**' + text[b:]


def bold_paragraph(body: str, terms: list[str]) -> str:
    """为一个引文段落选出最重要的词或句子加粗。"""
    if '**' in body:
        return body  # 已含加粗则不重复处理
    sents = split_sentences(body)
    if not sents:
        return body
    scored = [(score_sentence(s, terms), s) for s in sents]
    best_sc, best_s = max(scored, key=lambda x: x[0])

    # 1) 强考试预警句 → 整句（或关键分句）加粗
    if best_sc >= 7:
        target = best_s.strip()
        if len(target) > 120:
            target = trim_to_clause(target, terms)
        new = add_bold_once(body, target)
        if new != body:
            return new

    # 2) 段标题点名的核心词／句型 → 加粗首次出现（最多 2 个）
    added = 0
    for t in terms:
        if has_term(body, t):
            new = add_bold_once(body, t)
            if new != body:
                body = new
                added += 1
                if added >= 2:
                    break
    if added:
        return body

    # 3) 兜底：〔〕『』里的日文关键词，或首个定义句
    m = re.search(r'[「『〔]([^\」』〕]{2,40})[\」』〕]', body)
    cand = m.group(1) if m and JP.search(m.group(1)) and m.group(1) not in GENERIC else None
    if cand:
        body = add_bold_once(body, cand)
    else:
        short = min(sents, key=lambda s: abs(len(s) - 45))
        target = short.strip()
        if len(target) > 100:
            target = trim_to_clause(target, terms)
        body = add_bold_once(body, target)
    return body


def main():
    lines = SRC.read_text(encoding='utf-8').splitlines()
    out = []
    cur_terms: list[str] = []
    n_bold = 0
    n_seg = 0
    for ln in lines:
        if ln.startswith('### '):
            n_seg += 1
            label = ln.split('｜', 1)[-1] if '｜' in ln else ln
            cur_terms = label_terms(label)
            out.append(ln)
        elif ln.startswith('> 〔原课 ') and '〕' in ln:
            prefix, body = ln.split('〕', 1)
            body = body.lstrip()
            new_body = bold_paragraph(body, cur_terms)
            if '**' in new_body:
                n_bold += 1
            out.append(prefix + '〕' + new_body)
        else:
            out.append(ln)
    text = "\n".join(out).rstrip() + "\n"
    # 更新开头说明，标明这是 07 加粗版
    text = text.replace(
        "# 06 考点全速冲刺 · 对应老师逐字稿（校正版）",
        "# 06 考点全速冲刺 · 对应老师逐字稿（重点加粗版 · 07）", 1)
    text = text.replace(
        "> 仅修正明显的 ASR 识别口误，保留老师口吻、举例与讲解顺序；**不是考点摘要或答案表**。"
        "由 `scripts/extract_verbatim.py` ＋ `scripts/build_verbatim_doc.py` 生成。",
        "> 仅修正明显的 ASR 识别口误，保留老师口吻、举例与讲解顺序；**不是考点摘要或答案表**。"
        "**07 版在 06 逐字稿原文一字不改的基础上，为每一部分加粗最重要的词或句子**（考试预警、核心语法／词条），便于考前扫读。"
        "由 `scripts/extract_verbatim.py` ＋ `scripts/build_verbatim_doc.py` ＋ `scripts/build_verbatim_07.py` 生成。", 1)
    MD_OUT.write_text(text, encoding='utf-8')
    print("MD  ->", MD_OUT, MD_OUT.stat().st_size, "bytes,", n_seg, "段,", n_bold, "段已加粗")

    body, toc = finaldoc.process(MD_OUT)
    finaldoc.PRINT_CSS += """
h1, h2, h3 { break-inside: avoid; page-break-inside: avoid; }
h3 { break-after: avoid; page-break-after: avoid; }
blockquote { break-inside: auto; page-break-inside: auto; orphans: 2; widows: 2; }
p, blockquote { overflow-wrap: anywhere; }
"""
    finaldoc.build_pdf(body, PDF_OUT, "06 考点全速冲刺 · 对应老师逐字稿（重点加粗版 · 07）",
                       "06 考点全速冲刺 · 对应老师逐字稿（重点加粗版 · 07）")


if __name__ == '__main__':
    main()
