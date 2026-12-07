#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全量QA：数据逐字覆盖课文原文 + PDF 文本/颜色/字体/禁词 + HTML/DOCX 结构
用法: python3 qa.py            # 检查全部 data/*.json 及其输出
      python3 qa.py L01-R1     # 只查一篇
"""
import io, os, re, sys, glob, json
import pymupdf

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = "/home/user/grad-japanese-l2/textbooks/日语泛读教程1/课文"
FORBIDDEN = ["手抄", "日中对译", "考点核对", "场景（电车）", "不文明现象",
             "練1", "練2", "練3", "練4", "練5", "答案", "□", "▍", "批注覆盖自查"]
SECS_CN = ["第一段", "第二段", "第三段", "第四段", "第五段", "第六段",
           "第七段", "第八段", "第九段", "第十段"]

def norm(t):
    return re.sub(r"\s+", "", t).replace("**", "")

def check_text(tid):
    errs = []
    data = json.load(io.open(f"{data_dir}/{tid}.json", encoding="utf-8"))
    segs = data["segments"]
    # 源课文（无教材源的自作文档如 KAOSHI：跳过逐字/段名校验，只做PDF级检查）
    srcs = [f for f in os.listdir(SRC) if f.startswith(tid)]
    if not srcs:
        for s in segs:
            if not s.get("notes"):
                errs.append(f"{s.get('seg')} 无批注")
        return data, segs, errs
    fn = srcs[0]
    txt = io.open(os.path.join(SRC, fn), encoding="utf-8").read()
    m = re.search(r"## 课文原文\n\n(.*?)\n\n---", txt, re.S)
    paras = [p.strip() for p in m.group(1).split("\n\n") if p.strip()]
    # 逐字覆盖：非引文段落的拼接 == 全部分句jp的拼接
    expected = norm("".join(p for p in paras if not p.startswith("（")))
    actual = norm("".join(s["jp"] for s in segs))
    if expected != actual:
        # 定位首个差异
        i = next((k for k in range(min(len(expected), len(actual)))
                  if expected[k] != actual[k]), min(len(expected), len(actual)))
        errs.append(f"逐字不一致 @{i}: expected…{expected[max(0,i-15):i+15]}… actual…{actual[max(0,i-15):i+15]}…")
    # 每句 jp 必须是原文子串
    full = norm("".join(p for p in paras if not p.startswith("（")))
    for s in segs:
        if norm(s["jp"]) not in full:
            errs.append(f"{s['seg']} jp不在原文: {s['jp'][:30]}")
        if not s.get("notes") or len(s["notes"]) < 2:
            errs.append(f"{s['seg']} 批注不足2条")
        for nt in s["notes"]:
            for w in FORBIDDEN:
                if w in nt:
                    errs.append(f"{s['seg']} 批注含禁词 {w}")
    # 段名连续
    used = []
    for s in segs:
        if s.get("section") and (not used or used[-1] != s["section"]):
            used.append(s["section"])
    want = SECS_CN[:len(used)]
    if used != want:
        errs.append(f"段名序列异常: {used}")
    return data, segs, errs

def check_pdf(tid, title):
    errs = []
    data = json.load(io.open(f"{data_dir}/{tid}.json", encoding="utf-8"))
    sfx = data["meta"].get("suffix", "_手写体")
    pdf = pymupdf.open(f"{BASE}/output/{title}{sfx}.pdf")
    pages = [p.get_text() for p in pdf]
    flat = norm("".join(pages))
    for s in data["segments"]:
        if norm(s["jp"]) not in flat:
            errs.append(f"PDF缺句 {s['seg']}")
        for nt in s["notes"]:
            # 批注可能换行，去空白后查前14字
            if norm(nt)[:14] not in flat:
                errs.append(f"PDF缺批注 {s['seg']}: {nt[:20]}")
    # 禁词
    for w in FORBIDDEN:
        if w in flat:
            errs.append(f"PDF含禁词 {w}")
    # 段名
        for s in data["segments"]:
            if s.get("section") and norm(s["section"]) not in flat:
                errs.append(f"PDF缺段名 {s['section']}")
    # 颜色
    from collections import Counter
    cnt = Counter()
    for p in pdf:
        for b in p.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                for sp in l["spans"]:
                    cnt[hex(sp["color"])] += 1
    nseg = len(data["segments"])
    nnote = sum(len(s["notes"]) for s in data["segments"])
    if cnt.get("0x111111", 0) < nseg * 0.9:
        errs.append(f"黑色span偏少 {cnt}")
    if cnt.get("0x1c3faa", 0) < nseg * 0.9:
        errs.append(f"蓝色span偏少 {cnt}")
    if cnt.get("0xc81e1e", 0) < nnote:
        errs.append(f"红色span不足 {cnt.get('0xc81e1e',0)} < 批注数 {nnote}")
    # 字体
    fonts = set(f[3] for p in pdf for f in p.get_fonts())
    if data["meta"].get("style") == "clean":
        if not any(("WenQuanYi" in f) or ("Micro" in f) or ("wqy" in f.lower()) for f in fonts):
            errs.append(f"缺文泉驿字体 {fonts}")
    else:
        if not any("Klee" in f for f in fonts):
            errs.append("缺KleeOne字体")
        if not any("LXGW" in f for f in fonts):
            errs.append("缺LXGW字体")
    # HTML/DOCX
    h = io.open(f"{BASE}/output/{title}{sfx}.html", encoding="utf-8").read()
    if h.count('class="note"') != nnote:
        errs.append(f"HTML批注div数 {h.count('class=\"note\"')} != {nnote}")
    for w in FORBIDDEN + ["subtitle", "cktitle"]:
        if w in h:
            errs.append(f"HTML含 {w}")
    from docx import Document
    d = Document(f"{BASE}/output/{title}{sfx}.docx")
    nred = sum(1 for p in d.paragraphs
               if p.runs and p.runs[0].font.color and p.runs[0].font.color.rgb
               and str(p.runs[0].font.color.rgb) == "C81E1E")
    if nred < nnote:
        errs.append(f"DOCX红段落 {nred} < {nnote}")
    dtxt = "".join(p.text for p in d.paragraphs)
    for w in FORBIDDEN:
        if w in dtxt:
            errs.append(f"DOCX含禁词 {w}")
    pdf.close()
    return errs, len(pages), nseg, nnote

if __name__ == "__main__":
    data_dir = f"{BASE}/data"
    ids = sys.argv[1:] or sorted(
        os.path.splitext(os.path.basename(f))[0] for f in glob.glob(f"{data_dir}/*.json"))
    total_err = 0
    for tid in ids:
        data, segs, errs = check_text(tid)
        title = data["meta"]["title_jp"]
        perrs, npages, nseg, nnote = check_pdf(tid, title)
        all_err = errs + perrs
        status = "PASS" if not all_err else "FAIL"
        print(f"[{status}] {tid} 《{title}》 {nseg}句/{nnote}批注/{npages}页")
        for e in all_err:
            print("   ✗", e)
        total_err += len(all_err)
    print("=== ALL PASS ===" if total_err == 0 else f"=== {total_err} ERRORS ===")
    sys.exit(1 if total_err else 0)
