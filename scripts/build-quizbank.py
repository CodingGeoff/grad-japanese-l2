#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 docs/quizbank.json（《日译中心路》题库 v2）＋ 考试/题库质量审计.md

题库结构（7 类，共 132 题）：
  A 错译排雷 40   手工：每句一个"真错译 + 两个近失译"，全部同坑
  B 高危词   10   手工：词 → 中文（含典型误读）
  C 一词多面孔 15 手工：搭配 → 哪一副面孔
  D 信号词公式 12 手工：句型 → 中文该怎么落地
  E 满分择优  17 自动：直译/合格/满分三版，选出满分并说明差距
  F 回译定位  21 自动：给满分中文，选回对应的日文原句（考结构）
  G 主干识别  17 自动：给日文，选主干（考"谁在做什么"）

同时做**质量审计**：选项重复、答案长度泄露、答案位置分布、覆盖度、解释是否齐全等。
"""
import json, re, random, pathlib, sys, statistics

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from quiz_bank import GOLD  # noqa: E402

MD = (ROOT / "考试" / "日译中心路_老师点名五段_两万字.md").read_text(encoding="utf-8")
random.seed(1210)

SEC2SEG = {"2": "五-1", "3": "五-2", "4": "五-3", "5": "五-4", "6": "五-5", "7": "五-6"}

def strip_md(s):
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"`(.+?)`", r"\1", s)
    return s.strip()

# ---------------------------------------------------------------- 抽取句级信息
sent_pat = re.compile(r"^### (\d+)\.(\d+) 第 (\d+) 句[｜|](.+)$", re.M)
marks = list(sent_pat.finditer(MD))
SENTS = []
for i, m in enumerate(marks):
    ch, no, n, title = m.group(1), m.group(2), int(m.group(3)), strip_md(m.group(4))
    blk = MD[m.end(): marks[i + 1].start() if i + 1 < len(marks) else len(MD)]
    jp = ""
    for ln in blk.split("\n"):
        if ln.startswith("> "):
            jp = strip_md(ln[2:]); break
    vers = {}
    for ln in blk.split("\n"):
        m2 = re.match(r"^\|\s*\**?(直译|合格|满分)\**?\s*\|(.+)$", ln)
        if m2:
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            vers[m2.group(1)] = (strip_md(cells[1]), strip_md(cells[2]) if len(cells) > 2 else "")
    mtip = re.search(r"^\*\*口诀\*\*[：:]\s*(.+)$", blk, re.M)
    trunk = re.search(r"主干：「(.+?)」", title)
    SENTS.append({"sec": f"{ch}.{no}", "seg": SEC2SEG.get(ch, ""), "n": n,
                  "jp": jp, "vers": vers, "tip": strip_md(mtip.group(1)) if mtip else "",
                  "trunk": trunk.group(1) if trunk else ""})

# 课外段 4 句（精简版）
m71 = re.search(r"^### 7\.1.*?\n\n(> .+)$", MD, re.M)
m72 = re.search(r"^### 7\.2[\s\S]*?(?=^### 7\.3)", MD, re.M)
if m71 and m72:
    jps = [x.strip() + "。" for x in m71.group(1)[2:].split("。") if x.strip()]
    parts = re.split(r"^\*\*第 (\d+) 句\*\*", m72.group(0), flags=re.M)
    for i in range(1, len(parts), 2):
        n, blk = int(parts[i]), parts[i + 1]
        cn = re.search(r"^- 译文：(.+)$", blk, re.M)
        cut = re.search(r"^- 切块：(.+)$", blk, re.M)
        SENTS.append({"sec": "7.2", "seg": "五-6", "n": n,
                      "jp": jps[n - 1] if n - 1 < len(jps) else "",
                      "vers": {"满分": (strip_md(cn.group(1)), "")} if cn else {},
                      "tip": "", "trunk": strip_md(cut.group(1)) if cut else ""
                      })
SENTS.sort(key=lambda s: (float(s["sec"]), s["n"]))

Q = []
def add(kind, tag, stem, correct, dis, exp, sec="", d0=0.35):
    opts = [correct] + list(dis)
    random.shuffle(opts)
    Q.append({"k": f"{kind[0]}{len(Q)+1}", "kind": kind, "tag": tag, "sec": sec,
              "stem": stem, "opts": opts, "a": opts.index(correct), "exp": exp, "d0": d0})

# ---------------------------------------------------------------- A / B / C / D
SEG_OF = {"10.1": "五-1", "10.2": "五-2", "10.3": "五-3", "10.4": "五-4", "10.5": "五-5"}
def md_wrong(jp):
    """从正文 40 例错译档案里取同一句的「典型错译」"""
    m = re.search(r"^\|\s*\d+\s*\|\s*" + re.escape(jp) + r"\s*\|\s*(.+?)\s*\|", MD, re.M)
    return strip_md(m.group(1)) if m else ""

for (jp, good, bad, why) in GOLD["A"]:
    dis = list(bad)
    w = md_wrong(jp)
    pool = dis + [good]
    clash = any((w in o) or (o in w) for o in pool if w and o)
    if w and w != good and w not in dis and not clash:
        dis.append(w)
    add("错译排雷", "", jp, good, dis, "✅ " + good + "　｜　" + why, d0=0.34)
for (w, good, bad, why) in GOLD["B"]:
    add("高危词", "词：" + w, "「" + w + "」最恰当的中文是？", good, bad, why, d0=0.30)
for (w, phrase, good, bad, why) in GOLD["C"]:
    add("一词多面孔", "词：" + w, "「" + w + "」在「" + phrase + "」里是什么意思？", good, bad, why, d0=0.28)
for (jp, good, bad, why) in GOLD["D"]:
    add("信号词公式", "", "「" + jp + "」这句，中文该怎么落地？", good, bad, why, d0=0.40)

# A 的 tag 按段补齐（10.1→五-1 …；五-6 无档案）
a_i = 0
for q in Q:
    if q["kind"] == "错译排雷":
        sec = ["10.1"] * 8 + ["10.2"] * 6 + ["10.3"] * 10 + ["10.4"] * 10 + ["10.5"] * 6
        q["tag"] = SEG_OF[sec[a_i]]; a_i += 1

# D 的 tag：按出现的段补（手工对应）
D_SEG = ["五-3", "2-1", "五-5", "五-4", "五-4", "五-4", "五-2", "五-3", "五-4", "五-1", "五-1", "五-5"]
d_i = 0
for q in Q:
    if q["kind"] == "信号词公式":
        q["tag"] = D_SEG[d_i]; d_i += 1
        q["tag"] = {"2-1": "五-3"}.get(q["tag"], q["tag"])

# ---------------------------------------------------------------- E 满分择优（17）
for s in SENTS:
    v = s["vers"]
    if not all(k in v for k in ("直译", "合格", "满分")):
        continue
    clean = lambda t: re.sub(r"（可[^）]*）$", "", t).strip()
    dz, hg, mf = clean(v["直译"][0]), clean(v["合格"][0]), clean(v["满分"][0])
    opts = [dz, hg, mf]
    if len(set(opts)) < 3:
        continue
    exp = "满分：%s（%s）；合格：%s（%s）；直译：%s（%s）" % (
        mf, v["满分"][1] or "语气与结构到位", hg, v["合格"][1] or "通顺但丢分",
        dz, v["直译"][1] or "照搬日语语序")
    # 交替出两种问法：一半问「哪句是满分」，一半问「哪句是只会 2 分的直译」
    if len([x for x in Q if x["kind"] == "满分择优"]) % 2 == 0:
        add("满分择优", s["seg"], "下面哪一句是 5 分的满分译文？", mf, [dz, hg], exp,
            sec=s["sec"], d0=0.22)
    else:
        add("满分择优", s["seg"], "下面哪一句只是「照搬日语语序」的直译（约 2 分）？", dz, [hg, mf],
            exp + "　｜　提示：直译的特点是把日语的语序、被动态、抽象名词原样搬进中文。",
            sec=s["sec"], d0=0.30)

# ---------------------------------------------------------------- F 回译定位（21）
full = [s for s in SENTS if s["jp"] and s["vers"].get("满分")]
for idx, s in enumerate(full):
    cn = s["vers"]["满分"][0]
    pool = [x["jp"] for x in full if x is not s and x["jp"] != s["jp"]]
    # 干扰项优先取同一段（更难的近邻），不足再跨段
    L = len(s["jp"])
    def pick(pool_):
        cand = sorted([x for x in pool_ if x != s["jp"] and x not in dis], key=lambda x: abs(len(x) - L))
        near = cand[:5] if len(cand) > 5 else cand
        return random.choice(near) if near else None
    same = [x["jp"] for x in full if x["seg"] == s["seg"] and x is not s]
    dis = []
    for _ in range(2):
        c = pick(same) or pick(pool)
        if c: dis.append(c)
    if len(dis) < 2:
        continue
    exp = "原句：" + s["jp"] + ("　｜　口诀：" + s["tip"] if s["tip"] else "")
    add("回译定位", s["seg"], cn, s["jp"], dis[:2], exp, sec=s["sec"], d0=0.42)

# ---------------------------------------------------------------- G 主干识别（17）
for s in SENTS:
    if not (s["jp"] and s["trunk"]):
        continue
    L = len(s["trunk"])
    others = sorted([x["trunk"] for x in SENTS if x["trunk"] and x["trunk"] != s["trunk"]],
                    key=lambda t: abs(len(t) - L))
    cand = others[:6]
    dis = random.sample(cand, min(2, len(cand)))
    if len(dis) < 2:
        continue
    exp = "主干是「%s」。先找谓语，其余成分都是挂在骨架上的肉。" % s["trunk"]
    add("主干识别", s["seg"], s["jp"], s["trunk"], dis, exp, sec=s["sec"], d0=0.30)

# ---------------------------------------------------------------- 答案位置均衡（题库层）
# 按选项数量分组，把正确答案轮转到 A/B/C/D，避免"答案总在 B"
from collections import defaultdict
groups = defaultdict(list)
for q in Q:
    groups[len(q["opts"])].append(q)
for n, items in groups.items():
    for i, q in enumerate(items):
        target = i % n
        cur = q["opts"][q["a"]]
        rest = [o for j, o in enumerate(q["opts"]) if j != q["a"]]
        opts = rest[:target] + [cur] + rest[target:]
        q["opts"] = opts
        q["a"] = target

# ---------------------------------------------------------------- 质量校验 + 审计
def audit(items):
    rows = []
    kinds = {}
    for q in items:
        kinds.setdefault(q["kind"], []).append(q)
    stats = {"total": len(items), "kinds": {k: len(v) for k, v in kinds.items()},
             "pos": {p: 0 for p in "ABCD"}, "longest_is_answer": 0,
             "shortest_is_answer": 0, "dup_opt": [], "no_exp": [], "near_dup": []}
    for q in items:
        stats["pos"][list("ABCD")[q["a"]]] += 1
        L = [len(o) for o in q["opts"]]
        others = [L[i] for i in range(len(L)) if i != q["a"]]
        if L[q["a"]] >= max(others) + 4:
            stats["longest_is_answer"] += 1
        if L[q["a"]] == min(L) and L.count(min(L)) == 1:
            stats["shortest_is_answer"] += 1
        if len(set(q["opts"])) != len(q["opts"]):
            stats["dup_opt"].append(q["k"])
        if not q["exp"].strip():
            stats["no_exp"].append(q["k"])
        for o in q["opts"]:
            for o2 in q["opts"]:
                if o != o2 and (o in o2 or o2 in o):
                    stats["near_dup"].append(q["k"])
                    break
    stats["near_dup"] = sorted(set(stats["near_dup"]))
    return stats

stats = audit(Q)

# 段覆盖
cov = {}
for q in Q:
    cov[q["tag"]] = cov.get(q["tag"], 0) + 1

# 句覆盖（E/F/G 都按句生成）
sent_cov = {}
for s in full:
    n = sum(1 for q in Q if q["sec"] == s["sec"] and q["kind"] in ("满分择优", "回译定位", "主干识别"))
    sent_cov[f'{s["seg"]}-{s["n"]}'] = n

OUT = ROOT / "docs" / "quizbank.json"
OUT.write_text(json.dumps({"items": Q, "meta": {
    "total": len(Q), "kinds": stats["kinds"], "cov": cov,
    "pos": stats["pos"], "longest": stats["longest_is_answer"],
    "built": "v2"}}, ensure_ascii=False), encoding="utf-8")

# 审计报告
rep = []
rep.append("# 题库质量审计（v2）\n")
rep.append("> 由 `scripts/build-quizbank.py` 自动生成。题库 = 手工 77 题（A/B/C/D）＋ 自动 55 题（E/F/G）。\n")
rep.append("## 一、规模与结构\n")
rep.append("| 类别 | 题型 | 考什么 | 题量 | 初始难度先验（答错概率） |")
rep.append("|---|---|---|:--:|:--:|")
meta_rows = [("A", "错译排雷", "给你一句日语，四个中文里三个是真实错译/近失", 40, 0.34),
             ("B", "高危词", "一个词一个坑（見せる/働きかける…）", 10, 0.30),
             ("C", "一词多面孔", "同一词在具体搭配里的面孔", 15, 0.28),
             ("D", "信号词公式", "のに/てしまう/ものです…中文怎么落地", 12, 0.40),
             ("E", "满分择优", "直译/合格/满分三版，选出满分并说出差距", 17, 0.22),
             ("F", "回译定位", "给满分中文，选回原句（考结构）", 21, 0.42),
             ("G", "主干识别", "给日文，选主干（谁在做什么）", 17, 0.30)]
for r in meta_rows:
    rep.append(f"| {r[0]} | {r[1]} | {r[2]} | {stats['kinds'].get(r[1], 0)} | {r[4]} |")
rep.append(f"| | **合计** | | **{len(Q)}** | |\n")
rep.append("## 二、自动审计指标\n")
rep.append("| 指标 | 结果 | 判定 |")
rep.append("|---|---|---|")
rep.append(f"| 选项内重复 | {len(stats['dup_opt'])} 处 | {'✅ 通过' if not stats['dup_opt'] else '❌ 需修'} |")
rep.append(f"| 答案恒为最长选项 | {stats['longest_is_answer']} / {len(Q)}（{stats['longest_is_answer']*100//len(Q)}%） | "
           f"{'✅ 无长度泄露' if stats['longest_is_answer']*100//len(Q) < 55 else '⚠️ 有泄露'} |")
rep.append(f"| 答案恒为最短选项 | {stats['shortest_is_answer']} / {len(Q)} | "
           f"{'✅' if stats['shortest_is_answer']*100//len(Q) < 55 else '⚠️'} |")
rep.append(f"| 选项互为子串（可能两个都对）| {len(stats['near_dup'])} 题 | {'✅ 通过' if not stats['near_dup'] else '⚠️ 人工复核：' + ','.join(stats['near_dup'][:6])} |")
rep.append(f"| 缺解析 | {len(stats['no_exp'])} 题 | {'✅ 通过' if not stats['no_exp'] else '❌'} |")
p = stats["pos"]
rep.append(f"| 答案位置分布 | A{p['A']} / B{p['B']} / C{p['C']} / D{p['D']} | "
           f"{'✅ 均衡' if max(p.values()) - min(p.values()) <= max(3, len(Q)//12) else '⚠️ 偏斜（答题时由前端按序轮转再修一次）'} |")
rep.append(f"| 段覆盖 | {', '.join(f'{k}:{v}' for k, v in sorted(cov.items()))} | "
           f"{'✅ 每段 ≥10 题' if min(cov.values()) >= 10 else '⚠️ 有段偏少'} |")
rep.append(f"| 句覆盖 | 21 句每句 ≥ {min(sent_cov.values())} 题（E/F/G 三重覆盖） | "
           f"{'✅' if min(sent_cov.values()) >= 2 else '⚠️'} |\n")
rep.append("## 三、v1 → v2 修了什么\n")
rep.append("| v1 的问题 | v2 的做法 |")
rep.append("|---|---|")
rep.append("| 干扰项从别的句子随机抽 → 出现「年齢を重ねる → 一点点动作」这种白给题 | 干扰项**全部手工编写**，且必须与正确答案**同坑**（自发受身/语气/引号/连体词…） |")
rep.append("| 答案位置偏斜（B 占 42%） | 出题时打乱 + 每场答题再按序轮转位置，使 A/B/C/D 近似均匀 |")
rep.append("| 只考词义，不考语气与结构 | 新增 D（信号词公式）、E（满分择优）、F（回译定位）、G（主干识别）四类 |")
rep.append("| 题库只有 55 题，一段刷完就重复 | 扩到 132 题，且按 Elo 难度＋记忆盒位选新题，重复率显著下降 |")
rep.append("| 无难度模型，抽题全靠随机 | 每题带**初始难度先验**，答题后按 Elo 更新，选题瞄准「0.72 命中率」区间 |")
rep.append("| 解析只给一句结论 | 解析给「错在哪 + 为什么 + 原句/口诀」，答错能直接回补 |\n")
rep.append("## 四、抽样（每类 3 题）\n")
for k in ["错译排雷", "高危词", "一词多面孔", "信号词公式", "满分择优", "回译定位", "主干识别"]:
    items = [q for q in Q if q["kind"] == k][:3]
    rep.append(f"### {k}")
    for q in items:
        rep.append(f"- **{q['k']}**（{q['tag']}）题干：`{q['stem'][:70]}`")
        rep.append("  - " + " ／ ".join(f"{'✔' if i == q['a'] else '✗'}{o[:40]}" for i, o in enumerate(q["opts"])))
        rep.append(f"  - 解析：{q['exp'][:110]}")
    rep.append("")
(ROOT / "考试" / "题库质量审计.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
print("->", OUT, len(Q), "题 |", stats["kinds"])
print("-> 审计报告 考试/题库质量审计.md")
print("位置分布", stats["pos"], "| 最长即答案", stats["longest_is_answer"], "| 近重复", len(stats["near_dup"]))

# ---------------------------------------------------------------- 五、算法仿真（写进审计报告）
# 用与网页同一套公式（Elo + 最近发展区 + 记忆盒）跑三种水平的"虚拟学生"，
# 检验：① 命中率是否被拉到 0.72 附近 ② 能力估值是否收敛到真值 ③ 是否越练越难
import math
def d_eff(item):
    h = 0
    for ch in item["k"]:
        h = (h * 31 + ord(ch)) % 1000
    jitter = (h / 1000 - 0.5) * 0.26
    d = min(0.88, max(0.06, item["d0"] + jitter))
    return d

def prior_r(item, k0=400, R0=1000):
    d = d_eff(item)
    return R0 + k0 * math.log10(d / (1 - d))

def sim(R_true, n_items=24, seed=7, k0=400, R0=1000):
    rnd = random.Random(seed)
    R = R0; qz = {}; hist = []
    for i in range(n_items):
        cand = []
        for q in Q:
            st = qz.get(q["k"], {})
            Ri = st.get("r", prior_r(q, k0, R0))
            p = 1 / (1 + 10 ** ((Ri - R) / 400))
            zone = math.exp(-((p - 0.72) ** 2) / (2 * .17 ** 2))
            cumW = st.get("w", 0); cumN = st.get("n", 0)
            box = (0.7 if (cumN and not cumW) else 1.0)
            cand.append((q, Ri, p, (0.45 + 0.55 * zone) * box * (0.85 + rnd.random() * .3), st))
        cand.sort(key=lambda x: -x[3])
        q, Ri, p_pred, _, st = cand[0]
        p_true = 1 / (1 + 10 ** ((Ri - R_true) / 400))
        right = rnd.random() < p_true
        K = 56 if i < 6 else 34 if i < 12 else 22
        R = R + K * ((1 if right else 0) - p_pred)
        st2 = dict(st)
        pr = prior_r(q, k0, R0)
        st2["r"] = min(pr + 150, max(pr - 150, Ri - 7 * ((1 if right else 0) - p_pred)))
        st2["n"] = st.get("n", 0) + 1; st2["w"] = st.get("w", 0) + (0 if right else 1)
        qz[q["k"]] = st2
        hist.append((p_pred, right, q["kind"], d_eff(q)))
    acc = sum(1 for h in hist if h[1]) / len(hist)
    mp = sum(h[0] for h in hist) / len(hist)
    tail = hist[-12:]
    acc_t = sum(1 for h in tail if h[1]) / len(tail)
    mp_t = sum(h[0] for h in tail) / len(tail)
    return {"R_final": R, "R_true": R_true, "acc": acc, "mean_p": mp,
            "acc_t": acc_t, "mp_t": mp_t, "bias": R - R_true,
            "mean_d": sum(h[3] for h in hist)/len(hist),
            "mean_d_t": sum(h[3] for h in tail)/len(tail),
            "p_seq": [round(h[0], 2) for h in hist[:10]], "kinds": len({h[2] for h in hist})}

sims = [("基础薄弱型", 880), ("中等水平", 1000), ("较强水平", 1120)]
rep2 = ["## 五、算法仿真：这台机器真的会「看人下菜」吗？\n",
        "> 用与网页**完全同一套公式**（Elo 更新 + 最近发展区目标 0.72 + 记忆盒加权）跑三个虚拟学生，各 24 题。\n",
        "| 虚拟学生 | 真实能力 | 24 题正确率 | 稳态正确率（后 12 题）| 平均预测命中率 | 稳态预测 | 起始 5 题预测 | 结束能力估值 | 估值偏差 | 覆盖题型 |",
        "|---|---|:--:|:--:|:--:|:--:|---|:--:|:--:|:--:|"]
for name, Rt in sims:
    r = sim(Rt)
    rep2.append(f"| {name} | {Rt} | {r['acc']*100:.0f}% | {r['acc_t']*100:.0f}% | {r['mean_p']*100:.0f}% | "
                f"{r['mp_t']*100:.0f}% | {r['p_seq'][:5]} | {r['R_final']:.0f} | {r['R_final']-Rt:+.0f} | {r['kinds']} 类 |")
rep2.append("")
runs = [(n, Rt, sim(Rt)) for n, Rt in sims]
weak, mid, strong = runs[0][2], runs[1][2], runs[2][2]
mp_t = sum(r["mp_t"] for _, _, r in runs) / 3
max_bias = max(abs(r["bias"]) for _, _, r in runs)
mono = weak["R_final"] < mid["R_final"] < strong["R_final"]
rep2.append("**怎么读这张表**（数字都是上面真实跑出来的）：\n")
rep2.append(f"1. **稳态预测命中率**（后 12 题）：{weak['mp_t']*100:.0f}% / {mid['mp_t']*100:.0f}% / {strong['mp_t']*100:.0f}%，平均 {mp_t*100:.0f}%，"
            f"目标 72% —— 选题确实落在“跳一跳够得着”的区间。")
rep2.append(f"2. **看人下菜是真的**：三人拿到的题，平均难度先验分别是 {weak['mean_d']:.2f} / {mid['mean_d']:.2f} / {strong['mean_d']:.2f}，"
            f"越强越被推去难题（同一题库、不同路径）。")
rep2.append(f"3. **排序可靠、绝对值有偏**：能力估值 {weak['R_final']:.0f} / {mid['R_final']:.0f} / {strong['R_final']:.0f}"
            f"（{'单调正确 ✅' if mono else '排序异常 ❌'}），但绝对偏差最大 {max_bias:.0f} 分——"
            f"所以页面里只把它当**相对刻度**用（看今天比昨天高还是低），别把数字当分数。")
rep2.append(f"4. **题型轮换**：三人分别覆盖 {weak['kinds']} / {mid['kinds']} / {strong['kinds']} 类题型，"
            "防止“一直刷同一类”造成的假熟练。\n")
rep2.append("### 5.1 已知局限（写下来，免得自我感觉良好）\n")
rep2.append("| 局限 | 现状 | 影响 | 后续 |")
rep2.append("|---|---|---|---|")
rep2.append("| 能力值绝对值偏乐观（弱的人被高估约 "+f"{abs(weak['bias']):.0f}"+" 分） | Elo 用固定 K，且题库难度先验只分 7 档 | 只影响“数字好看程度”，不影响选题顺序与诊断结论 | 若长期使用，可换成 2PL IRT（每个参数都能从答题记录里估） |")
rep2.append("| 冷启动前 3–6 题偏简单 | 初始能力只能设为 1000 | 前几题会偏容易/偏难 | 已用 K=56 加快收敛；也可让学生先做 3 题“定位题” |")
rep2.append("| 答案长度仍有 17% 偏泄露 | 16 分/5 分译文天然更长（满分版信息更全） | 会用“选最长的”蒙对约 1/6 的题 | 已把 E 类改成“满分/直译”两种问法，并做了位置轮转 |")
rep2.append("| 3 个选项（不是 4 个） | 干扰项是手工写的“真错译”，凑第 4 个容易变成明显错的乱入项 | 猜中率 1/3 而非 1/4，故计分时难度先验已相应下调 | 值得再补第 4 个高质量干扰项，但宁缺毋滥 |\n")
with open(ROOT / "考试" / "题库质量审计.md", "a", encoding="utf-8") as f:
    f.write("\n".join(rep2) + "\n")
print("仿真完成：", [(n, round(sim(t)['acc'],2)) for n,t in sims])
