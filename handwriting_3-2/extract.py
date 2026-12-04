#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""提取7篇课文的原材料 → work/{id}_raw.md（供人工撰写批注数据参考）"""
import io, os, re, json

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = "/home/user/grad-japanese-l2/textbooks/日语泛读教程1/课文"
IDS = ["L01-R1", "L01-R2", "L01-R3", "L02-R1", "L02-R2", "L02-R3", "L03-R1"]

def parse(path):
    txt = io.open(path, encoding="utf-8").read()
    out = {}
    # 标题等元信息
    m = re.search(r"\|\s*标题\s*\|\s*([^|]+?)\s*\|", txt)
    out["title"] = m.group(1).strip() if m else "?"
    m = re.search(r"\|\s*作者\s*\|\s*([^|]+?)\s*\|", txt)
    out["author"] = m.group(1).strip() if m else ""
    m = re.search(r"\|\s*主题\s*\|\s*([^|]+?)\s*\|", txt)
    out["theme"] = m.group(1).strip() if m else ""
    # 课文原文段落
    m = re.search(r"## 课文原文\n\n(.*?)\n\n---", txt, re.S)
    body = m.group(1) if m else ""
    paras = [p.strip() for p in body.split("\n\n") if p.strip()]
    out["paras"] = paras
    # 参考訳文表
    m = re.search(r"## 参考訳文と要点解析\n\n(.*?)(?:\n\n---|\Z)", txt, re.S)
    rows = []
    if m:
        for line in m.group(1).split("\n"):
            line = line.strip()
            if not line.startswith("|") or line.startswith("|---") or line.startswith("| 原文"):
                continue
            cells = [c.strip() for c in line.strip("|").split(" | ")]
            if len(cells) >= 3:
                rows.append({"jp": cells[0], "cn": cells[1], "gp": cells[2]})
    out["rows"] = [r for r in rows if not r["jp"].startswith("（第")]
    # 新出単語
    m = re.search(r"## 新出単語\n\n(.*?)\n\n---", txt, re.S)
    vocab = []
    if m:
        for line in m.group(1).split("\n"):
            line = line.strip()
            if not line.startswith("|") or line.startswith("|---") or line.startswith("| 序号"):
                continue
            cells = [c.strip() for c in line.strip("|").split(" | ")]
            if len(cells) >= 5 and cells[1]:
                vocab.append({"w": cells[1], "yomi": cells[2], "pos": cells[3], "mean": cells[4]})
    out["vocab"] = vocab
    return out

os.makedirs(os.path.join(BASE, "work"), exist_ok=True)
for tid in IDS:
    fn = [f for f in os.listdir(SRC) if f.startswith(tid)]
    d = parse(os.path.join(SRC, fn[0]))
    L = []
    L.append(f"# {tid} 《{d['title']}》 作者:{d['author']} 主题:{d['theme']}")
    L.append(f"\n## 课文原文（{len(d['paras'])}段）\n")
    for i, p in enumerate(d["paras"], 1):
        L.append(f"【段{i}】{p}\n")
    L.append(f"\n## 参考訳文表（{len(d['rows'])}行）\n")
    for i, r in enumerate(d["rows"], 1):
        L.append(f"{i}. JP: {r['jp']}")
        L.append(f"   CN: {r['cn']}")
        L.append(f"   GP: {r['gp']}\n")
    L.append(f"\n## 新出単語（{len(d['vocab'])}个）\n")
    for v in d["vocab"]:
        L.append(f"- {v['w']} {v['yomi']} {v['pos']} = {v['mean']}")
    out = os.path.join(BASE, "work", f"{tid}_raw.md")
    io.open(out, "w", encoding="utf-8").write("\n".join(L))
    # 句数粗估
    sents = sum(len(re.findall(r"[。？]", p)) for p in d["paras"])
    print(f"{tid} 《{d['title']}》 段:{len(d['paras'])} 译文行:{len(d['rows'])} 词:{len(d['vocab'])} 句≈{sents}")
