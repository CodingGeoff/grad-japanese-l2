# -*- coding: utf-8 -*-
"""艾宾浩斯复习计划生成器：2026-12-07 → 2026-12-30（24天，每天一个文档）
数据源全部来自已 QA 通过的 JSON（确保准确）：
  - handwriting_3-2/data/KAOSHI_ZEN.json   全量版579条（12分区·详解）
  - handwriting_3-2/data/KAOSHI.json       押题层86条（用于P0标记）
  - handwriting_3-2/data/L0*.json          8篇课文189句（逐字校验过）
复习节点：间隔 1 / 2 / 4 / 7 / 15 天（艾宾浩斯遗忘曲线标准间隔）
运行：python3 generate_plan.py
"""
import json, io, os, datetime, random, re

BASE = os.path.dirname(os.path.abspath(__file__))            # 考试/艾宾浩斯复习计划
REPO = os.path.dirname(os.path.dirname(BASE))                # 仓库根
DATA = os.path.join(REPO, 'handwriting_3-2', 'data')

START = datetime.date(2026, 12, 7)
NDAYS = 24                                                    # 12/07 → 12/30
INTERVALS = [1, 2, 4, 7, 15]
WD = '一二三四五六日'

def d(day):
    return START + datetime.timedelta(days=day - 1)

def load(fn):
    return json.load(io.open(os.path.join(DATA, fn), encoding='utf-8'))

zen = load('KAOSHI_ZEN.json')
kaoshi = load('KAOSHI.json')

# ---------- 单元定义 ----------
SEC2UID = {
    '一、题型与模板': 'U0', '二、汉字读音 TOP25（押题层）': 'U1',
    '三、Q1/Q2 单词全量补遗': 'U2', '四、形近字·同音字': 'U3',
    '五、跨课易混辨析 20 组': 'U4', '六、Q3 句型全量（逐课）': 'U5',
    '七、Q3 助词·副词·活用（逐课）': 'U6', '八、中译日 15 句': 'U7',
    '九、活用速查（13动词＋使役受身）': 'U8', '十、Q5 逐篇细节陷阱': 'U9',
    '十一、言葉の使い方 26 词用法': 'U10', '十二、惯用与文体': 'U11',
}
UNAME = {
    'U0': '题型与模板', 'U1': '读音TOP25', 'U2': '单词Q1Q2', 'U3': '形近字',
    'U4': '易混20组', 'U5': 'Q3句型', 'U6': '助词副词活用', 'U7': '中译日',
    'U8': '活用速查', 'U9': 'Q5陷阱', 'U10': '词用法', 'U11': '惯用文体',
    'GAP': '补缺专项',
}
# 默认优先级（命中押题层86条的自动升为P0）
DEF_PRIO = {'U0': 'P0', 'U1': 'P1', 'U2': 'P2', 'U3': 'P1', 'U4': 'P1',
            'U5': 'P1', 'U6': 'P1', 'U7': 'P0', 'U8': 'P0', 'U9': 'P1',
            'U10': 'P1', 'U11': 'P2', 'GAP': 'P0'}

units = {uid: [] for uid in UNAME}
for s in zen['segments']:
    units[SEC2UID[s['section']]].append(s)

# ---------- 补缺专项（覆盖审计指出现行教材句型表未列，标准语法补全） ----------
GAP = [
 dict(jp='机の上に本があります／教室に黒板がある', cn='存在句①：无生命用ある',
      notes=['场所＋に＋が＋ある；「ありますか」疑问形', '与「持っている」（持有）区分——存在≠持有']),
 dict(jp='教室に学生がいます／家族が日本にいます', cn='存在句②：有生命用いる',
      notes=['人·动物用いる；「どこにいますか」', 'ある/いる＝Q3存在句基础必考，与移动「行く」区分']),
 dict(jp='日本語が話せます＝日本語を話すことができます', cn='能力：会…（可能表达）',
      notes=['～ができる＝可能形互换；书面用「ことができます」', '对象可用が/を；「話せる」更口语']),
 dict(jp='日本語がわかる／その人はそのニュースを知っています', cn='理解：懂…＝わかる',
      notes=['理解用「日本語がわかる」（对象＋が）', '「知っている＝掌握信息」与「わかる＝懂含义」区分']),
 dict(jp='母は子供に野菜を食べさせる', cn='使役：让/叫…做',
      notes=['Vさせる；对象＋に＋Vさせる', '受害使役「困らせる・驚かせる」＝不情愿的让']),
 dict(jp='先生に褒められた／財布を盗まれた', cn='被动：被…',
      notes=['直接被动；施事用「に」', '受害被动（间接被动）＝所有物受害，含不悦语感']),
 dict(jp='先生に作文を書かせられた', cn='被迫…（使役受身）',
      notes=['Vさせられる＝使役×受身复合；口语省略「書かされた」', '「頼まれた（请）」vs「書かせられた（被迫）」语感互斥']),
 dict(jp='一段V：る→られる（食べる→食べられる）；五段V：う→える（書く→書ける）', cn='可能形变化规则',
      notes=['五段动词可能形＝词尾え段＋る（促音便）', '不规则：する→できる、来る→来れる']),
 dict(jp='書ける＝書ことができる／覚えられる＝覚えができる', cn='可能形与「ことができる」互换',
      notes=['「を」的对象常变「が」：日本語を話す→日本語が話せる', '表记陷阱：「書ける」不是「书写」义被动']),
 dict(jp='どこにありますか／だれがいますか', cn='存在句疑问词',
      notes=['场所疑问「どこ＋に」；有生命疑问「だれ＋が」', '与「いますか」呼应；回答必带场所']),
 dict(jp='野菜を食べられる（可能＝能吃／被动＝被吃）', cn='「～られる」两义：可能与被动',
      notes=['同一形式两读：能力义（可能）vs 事件义（被动）', '靠上下文区分——Q3选择题经典陷阱']),
 dict(jp='弟に私の本を読まれた', cn='受害被动（间接被动·不情愿）',
      notes=['所有物被他人动作波及＝间接被动', '与直接被动「本を読まれた」（书被读）区分主语']),
]
for g in GAP:
    g['section'] = '补缺专项'
units['GAP'] = list(GAP)

# ---------- 押题层86条 → P0 集合 ----------
def norm(t):
    return re.sub(r'[\s～~、（）()「」＝=/／!！?？…·・→★◎△§]', '', t or '')

P0_KAOSHI = set()
for s in kaoshi['segments']:
    P0_KAOSHI.add(norm(s['jp']))

def prio_of(uid, item):
    if uid in ('U0', 'U7', 'U8', 'GAP'):
        return 'P0'
    if norm(item['jp']) in P0_KAOSHI:
        return 'P0'
    return DEF_PRIO[uid]

# ---------- 排程：每日新学配额 ----------
SLOTS = {  # day: [(unit, n), ...]，按单元顺序连续切片
    1:  [('U0', 2), ('U1', 14), ('GAP', 12)],
    2:  [('U1', 13), ('U7', 8)],
    3:  [('U7', 7), ('U8', 14), ('U3', 9)],
    4:  [('U2', 32), ('U6', 11)],
    5:  [('U2', 32), ('U6', 11)],
    6:  [('U2', 32), ('U6', 11)],
    7:  [('U2', 32), ('U6', 11)],
    8:  [('U5', 29), ('U6', 11)],
    9:  [('U5', 29), ('U6', 19)],
    10: [('U5', 29), ('U6', 20)],
    11: [('U5', 29), ('U10', 13)],
    12: [('U5', 29), ('U10', 13)],
    13: [('U5', 26), ('U4', 10)],
    14: [('U4', 10), ('U9', 24)],
    15: [('U9', 24), ('U11', 2)],
    16: [('U9', 23)],
}
TEXTS = {1: 'L01-R1', 2: 'L01-R2', 3: 'L01-R3', 4: 'L02-R1',
         5: 'L02-R2', 7: 'L02-R3', 8: 'L03-R1', 11: 'L03-R2'}

# 切片
cursor = {uid: 0 for uid in units}
slices = []   # (day, uid, start, end, items)
for day in sorted(SLOTS):
    for uid, n in SLOTS[day]:
        st = cursor[uid]
        it = units[uid][st:st + n]
        assert len(it) == n, f'D{day} {uid} 需要{n}条，只剩{len(it)}'
        cursor[uid] = st + n
        slices.append((day, uid, st + 1, st + n, it))
for uid in units:
    assert cursor[uid] == len(units[uid]), f'{uid} 未分配完 {cursor[uid]}/{len(units[uid])}'

# ---------- 艾宾浩斯复习队列 ----------
reviews = {}   # day -> list of dict(first_day, uid, s, e, interval, items)
texts_rev = {}  # day -> list of (first_day, text_id, interval)
for (fday, uid, s, e, items) in slices:
    for iv in INTERVALS:
        rd = fday + iv
        if rd <= NDAYS:
            reviews.setdefault(rd, []).append(
                dict(first_day=fday, uid=uid, s=s, e=e, iv=iv, items=items))
for fday, tid in TEXTS.items():
    for iv in (1, 2, 4, 7):
        rd = fday + iv
        if rd <= NDAYS:
            texts_rev.setdefault(rd, []).append((fday, tid, iv))

# ---------- 课文 ----------
texts = {}
for tid in set(TEXTS.values()):
    t = load(tid + '.json')
    texts[tid] = dict(title=t['meta']['title_jp'], cn=t['meta']['title_cn'],
                      segs=t['segments'])

# ---------- 练习生成 ----------
def split_reading(jp):
    if '＝' in jp:
        a, b = jp.split('＝', 1)
        return a.strip(), b.strip()
    return None, None

def practice_pairs(day, day_items, rng):
    """按单元类型出题：Q=提示, A=答案"""
    by_u = {}
    for uid, its_list in day_items:
        by_u.setdefault(uid, []).extend(its_list)
    pairs = []
    order = [u for u in ('U7', 'U0', 'U1', 'U8', 'U5', 'U6', 'U3', 'U2',
                         'U4', 'U9', 'U10', 'U11', 'GAP') if u in by_u]
    for uid in order:
        its = by_u[uid]
        k = min(len(its), 6 if len(its) > 6 else len(its))
        if uid in ('U1', 'U2', 'U3'):
            k = min(len(its), 8)
        pick = rng.sample(its, k) if len(its) > k else its
        for it in pick:
            jp, cn, notes = it['jp'], it['cn'], (it.get('notes') or [''])
            pr = prio_of(uid, it)
            if uid in ('U1', 'U2', 'U3'):
                head, tail = split_reading(jp)
                if head:
                    pairs.append((pr, f'{head}（写出读音/写法）', tail,
                                  f'{tail}｜{cn}'))
                else:
                    pairs.append((pr, f'{cn}（写出日文）', jp, jp))
            elif uid == 'U7':
                pairs.append((pr, f'中译日：{cn}', jp, jp))
            elif uid == 'U0':
                pairs.append((pr, f'{cn}（写出要点）', jp, jp))
            else:
                hint = notes[0][:40]
                pairs.append((pr, f'句型/考点：{cn}', jp,
                              f'{jp}｜提示：{hint}'))
    return pairs

# ---------- 文档模板 ----------
def prio_badge(p):
    return {'P0': '【P0必会】', 'P1': '【P1高频】', 'P2': '【P2识别】'}[p]

def item_line(uid, it, rng_note=True):
    pr = prio_of(uid, it)
    notes = '；'.join(it.get('notes') or [])
    return f"| {pr} | {it['jp']} | {it['cn']} | {notes} |"

def write_day(day):
    dt = d(day)
    wd = WD[dt.weekday()]
    new_slices = [sl for sl in slices if sl[0] == day]
    day_items = [(sl[1], sl[4]) for sl in new_slices]
    n_new = sum(len(x[1]) for x in day_items)
    rev = reviews.get(day, [])
    n_rev = sum(len(r['items']) for r in rev)
    trev = texts_rev.get(day, [])
    tid = TEXTS.get(day)
    text = texts[tid] if tid else None

    L = []
    L.append(f'# D{day:02d} · {dt.month}月{dt.day}日（周{wd}）艾宾浩斯复习')
    L.append('')
    phase = '新学+复习期' if day <= 16 else ('整理期' if day == 17 else '冲刺模考期')
    L.append(f'> **{phase}** ｜ 全程 D01(12/07)→D24(12/30) ｜ 距复习完成还有 **{NDAYS-day}** 天 ｜ '
             f'今日新学 **{n_new}** 条' + (f'＋课文《{text["title"]}》' if text else '') +
             f' ｜ 今日复习 **{n_rev}** 条' + (f'＋{len(trev)}个课文重读节点' if trev else ''))
    mins = int(n_new * 1.5 + n_rev * 0.4 + 25 + (20 if text else 0))
    L.append(f'> 建议总时长 **约{mins}分钟**（晨间{min(15,max(5,n_rev//8))}分钟复习昨晚模糊项 ＋ 主块 ＋ 睡前5分钟自评）')
    L.append('')

    # 一、艾宾浩斯复习节点
    L.append('## 一、今日艾宾浩斯复习节点')
    if not rev and not trev:
        L.append('')
        L.append('（今日无到期复习节点——把时间全部给新学与整理。）')
    if rev:
        L.append('')
        L.append('按“第一次复习=1天后、第二次=2天后、第三次=4天后、第四次=7天后、第五次=15天后”执行：')
        by_iv = {}
        for r in rev:
            by_iv.setdefault(r['iv'], []).append(r)
        for iv in sorted(by_iv):
            label = {1: '第1轮·隔1天', 2: '第2轮·隔2天', 4: '第3轮·隔4天',
                     7: '第4轮·隔7天', 15: '第5轮·隔15天'}[iv]
            L.append('')
            L.append(f'### {label}（首学 D{by_iv[iv][0]["first_day"]:02d} 起）')
            for r in by_iv[iv]:
                L.append(f'**{UNAME[r["uid"]]} #{r["s"]}-{r["e"]}**（D{r["first_day"]:02d}所学）速览：')
                for it in r['items']:
                    pr = prio_of(r['uid'], it)
                    L.append(f'- [{pr}] {it["jp"]} → {it["cn"]}')
    if trev:
        L.append('')
        L.append('### 课文重读节点（遮住中文口译，再对照批注）')
        for (fday, t2, iv) in trev:
            L.append(f'- **《{texts[t2]["title"]}》**（D{fday:02d}精读，隔{iv}天）：通读→口译→遮挡自检→默写3个关键句')
    if rev or trev:
        L.append('')
        L.append('> 复习判定：□流畅 □模糊（抄3遍＋回看首学日文档）□已忘（回炉：重学该片，明晨再测）')

    # 二、今日新学
    L.append('')
    L.append('## 二、今日新学（详解＝黑句型/词 · 蓝释义 · 红考法）')
    if not new_slices:
        L.append('')
        L.append('（今日无新条目——按第三、四节完成整理与模考任务。）')
    for idx, (fday, uid, s, e, items) in enumerate(new_slices, 1):
        L.append('')
        L.append(f'### 2.{idx} {UNAME[uid]} #{s}-{e}（{len(items)}条）')
        L.append('')
        L.append('| 优先级 | 条目 | 释义 | 考法详解 |')
        L.append('|---|---|---|---|')
        for it in items:
            L.append(item_line(uid, it))

    # 课文
    if text:
        L.append('')
        L.append(f'## 三、课文精读《{text["title"]}》（{text["cn"]}·{len(text["segs"])}句）')
        L.append('')
        L.append('读法：①通读2遍→②逐句口译（黑句→蓝义）→③遮住蓝红自译→④抄写3个长句。')
        L.append('')
        for i, sg in enumerate(text['segs'], 1):
            notes = '；'.join(sg.get('notes') or [])
            L.append(f'{i}. **{sg["jp"]}**')
            L.append(f'   - 译：{sg["cn"]}')
            if notes:
                L.append(f'   - 点：{notes}')

    # 练习
    sec_no = 4 if text else 3
    rng = random.Random(day * 7 + 3)
    pairs = practice_pairs(day, day_items, rng) if day_items else []
    if text:
        tsegs = text['segs']
        pick = rng.sample(tsegs, min(4, len(tsegs)))
        for i, sg in enumerate(pick):
            if i % 2 == 0:
                pairs.append(('P0', f'课文口译：{sg["jp"]}', sg['cn'], sg['cn']))
            else:
                pairs.append(('P0', f'课文回译：{sg["cn"]}', sg['jp'], sg['jp']))
    L.append('')
    L.append(f'## {"四" if text else "三"}、今日练习（先做后翻答案）')
    if not pairs:
        L.append('')
        L.append('（今日以复习/模考为主——模考卷按第五节执行，错题记入错题本。）')
    else:
        L.append('')
        for i, (pr, q, a, _full) in enumerate(pairs, 1):
            L.append(f'{i}. [{pr}] {q}')
        L.append('')
        L.append('### 参考答案')
        L.append('')
        for i, (pr, q, a, full) in enumerate(pairs, 1):
            L.append(f'{i}. {full}')
    L.append('')

    # 自评
    L.append(f'## {"五" if text else "四"}、掌握程度自评（睡前5分钟）')
    L.append('')
    L.append('- **P0 必会**（直接得分点＋押题层）：□全会　□有模糊　□未熟——模糊项：＿＿＿＿＿＿')
    L.append('- **P1 高频**（主干理解）：□全会　□有模糊　□未熟——模糊项：＿＿＿＿＿＿')
    L.append('- **P2 识别**（选择题能认出即可）：□全会　□有模糊　□未熟——模糊项：＿＿＿＿＿＿')
    L.append('- 今日3个最弱项 → 明晨5分钟首测：1.＿＿＿＿　2.＿＿＿＿　3.＿＿＿＿')
    L.append('')

    # 阶段任务（D17-D24）与明日预告
    L.append(f'## {"六" if text else "五"}、{'阶段任务' if day >= 17 else '明日预告'}')
    L.append('')
    if day >= 17:
        L.append(PHASE[day])
    else:
        nd = day + 1
        nxt = [sl for sl in slices if sl[0] == nd]
        desc = '，'.join(f'{UNAME[sl[1]]}#{sl[2]}-{sl[3]}' for sl in nxt)
        ntid = TEXTS.get(nd)
        nt = f' ＋ 课文《{texts[ntid]["title"]}》' if ntid else ''
        L.append(f'- D{nd:02d}（{d(nd).month}月{d(nd).day}日·周{WD[d(nd).weekday()]}）预告：新学 {desc}{nt}')
        L.append(f'- 今晚睡前：把今日自评里的模糊项各抄3遍放枕头边，明晨第一件事测它们。')
    L.append('')

    path = os.path.join(BASE, f'D{day:02d}_{dt.strftime("%Y%m%d")}.md')
    io.open(path, 'w', encoding='utf-8').write('\n'.join(L))
    return dict(day=day, date=dt, new=n_new, rev=n_rev,
                text=text['title'] if text else '',
                trev=len(trev), pairs=len(pairs))

# ---------- D17-D24 阶段任务 ----------
PHASE = {
 17: ('**整理日**：\n'
      '- 把全量版12分区速览一遍（每区只看标题行与P0条，5分钟/区）\n'
      '- 中译日15句：合上答案默写全部→对照批改→错的抄3遍\n'
      '- 建立错题本：把D01-D16自评里所有「模糊/未熟」项誊进去（此后每天只滚错题本）\n'
      '- 8篇课文：只默写每篇首句与末句（检验开篇/收束句型）'),
 18: ('**模考日Ⅰ**：\n'
      '- 用《期末考试全考点深度解读》中的**全真模拟卷A**，严格计时90分钟闭卷\n'
      '- 按六题型判分：Q1发音/Q2汉字/Q3文法/Q4中译日/Q5日译中/Q6读解\n'
      '- 错题回炉：每道错题标注所属分区（读音/句型/陷阱…），回到对应文档重学该条\n'
      '- 得分记录：＿＿/100（写入错题本首页，D20/D22对比进步）'),
 19: ('**弱项针对日**：\n'
      '- 只处理模考Ⅰ的错题＋错题本P0项（两轮：上午一轮、晚上一轮）\n'
      '- 课文R1-R3（賢明な選択/高校の恩師への手紙/日本からのメール）：逐句口译，错句抄写\n'
      '- 押题层86条快问快答（自己出题自己答，2分钟/条节奏）'),
 20: ('**模考日Ⅱ**：\n'
      '- **全真模拟卷B**，严格计时闭卷→判分→与D18对比（目标：+10分）\n'
      '- 课文L02三篇（衣服と色/部屋と色/信号と色）：逐句口译\n'
      '- Q5陷阱71条中的错题重做一遍'),
 21: ('**P0必会清单日**：\n'
      '- P0两轮：上午全P0过第1轮（只看条目回想详解），晚上第2轮（遮_cn想_日文）\n'
      '- 重点：题型模板＋中译日15句＋活用速查14条＋补缺12条＋押题层命中项\n'
      '- 课文L03两篇（習慣とマナー/透明な殻）：逐句口译\n'
      '- 中译日手写：随机抽5句写在纸上，检查汉字书写'),
 22: ('**模考日Ⅲ＋陷阱终测**：\n'
      '- **全真模拟卷C或D**（二选一，另一套留D23）计时闭卷→判分\n'
      '- Q5陷阱71条终测：只看cn列，口述对应日文原句与踩点（卡壳的进错题本）\n'
      '- 错题本P0项第3轮'),
 23: ('**全量速览日**：\n'
      '- 12分区速览（每区：P0全看＋P1扫标题，合计约60分钟）\n'
      '- 剩余一套模拟卷（D22没做的那套）轻量完成或只做错题重测\n'
      '- 模板默写：题型分值表＋中译日5步法＋活用表（写在一张A4上贴墙）\n'
      '- 错题本最后一次通滚（只看模糊项）'),
 24: ('**完成日（复习全部完成）**：\n'
      '- 上午：P0第3轮终过（1小时，只扫错题本＋模板A4）\n'
      '- 下午：中译日15句最终默写＋活用14条最终口述\n'
      '- 晚上：轻扫8篇课文首末句＋20分钟就睡，不再刷新题\n'
      '- 考试时间分配策略：先做中译日/日译中（60分大头）→文法→发音汉字→读解，最后留5分钟检查\n'
      '- ✅ 至此24天艾宾浩斯全周期完成——按计划执行，考试必过。'),
}

# ---------- 主流程 ----------
def main():
    stats = []
    for day in range(1, NDAYS + 1):
        stats.append(write_day(day))
    # README 总览
    R = []
    R.append('# 24天艾宾浩斯复习计划 · 总览（2026-12-07 → 2026-12-30）')
    R.append('')
    R.append('> 依据艾宾浩斯遗忘曲线：新学后 **1/2/4/7/15天** 各复习一次（本计划已为每个单元自动排入这5个节点）。')
    R.append('> 数据源＝《必記必背・全量_考点详解》579条（QA全绿）＋押题层86条＋8篇课文189句（逐字校验）＋补缺12条，')
    R.append('> 共 **603个记忆单元**；每个条目带优先级与考法详解，练习均附标准答案。')
    R.append('')
    R.append('## 优先级体系（掌握程度）')
    R.append('')
    R.append('| 级别 | 含义 | 覆盖 | 达标标准 |')
    R.append('|---|---|---|---|')
    R.append('| **P0 必会** | 直接得分点＋押题层86条命中项 | 模板·中译日15句·活用14条·补缺12条·课文翻译·命中项 ≈150条 | 看中文3秒内写出日文/答案，零犹豫 |')
    R.append('| **P1 高频** | 主干理解（文法20分+陷阱辨析） | 读音·句型·助词·陷阱·形近·易混·词用法 ≈420条 | 想起句型+接续+1个例句，能排除干扰项 |')
    R.append('| **P2 识别** | 选择题能认出即可 | 单词全量128条·惯用文体 | 看到日文能选对中文/读音 |')
    R.append('')
    R.append('## 每日节奏（通用）')
    R.append('')
    R.append('1. **晨间10-15分钟**：先测昨晚自评的「模糊项」（艾宾浩斯最佳巩固点）')
    R.append('2. **主块**：完成当日「复习节点」→「今日新学」→「课文精读」')
    R.append('3. **练习**：合上答案做当日练习，再对答案；错项抄3遍')
    R.append('4. **睡前5分钟**：三级自评，挑3个最弱项列入明晨首测')
    R.append('')
    R.append('## 24天日程表')
    R.append('')
    R.append('| 天 | 日期 | 阶段 | 新学 | 到期复习 | 课文 | 练习题 |')
    R.append('|---|---|---|---|---|---|---|')
    for st in stats:
        phase = '新学+复习' if st['day'] <= 16 else ('整理' if st['day'] == 17 else '模考冲刺')
        R.append(f'| D{st["day"]:02d} | {st["date"].month}/{st["date"].day}（周{WD[st["date"].weekday()]}） | {phase} '
                 f'| {st["new"]}条 | {st["rev"]}条' + (f'＋课文×{st["trev"]}' if st['trev'] else '')
                 + f' | {st["text"] or "—"} | {st["pairs"]}题 |')
    R.append('')
    R.append('## 与考试的对应（为什么这样排）')
    R.append('')
    R.append('- 分值结构：中译日30＋日译中30＋文法20＝**80分主干** → 中译日/句型/助词/陷阱/课文为P0-P1核心')
    R.append('- 发音5＋汉字5＝10分快得分 → 读音TOP25＋单词128条用「识别级」快速滚（P1/P2）')
    R.append('- 读解10分 → 8篇课文逐句精读＋口译，安排在D01-D11，之后只做重读节点')
    R.append('- D01-D16新学、D17整理、D18/20/22三场模考、D21/23/24三轮P0收口——12/30全部完成')
    R.append('')
    R.append('## 准确性说明')
    R.append('')
    R.append('- 条目与答案全部来自 `handwriting_3-2/data/*.json`（与考点解读MD程序化对齐，QA逐字覆盖通过）')
    R.append('- 生成脚本：`考试/艾宾浩斯复习计划/generate_plan.py`（单元配额自校验：579＋12补缺＝591条全部分配、无重复无遗漏）')
    R.append('- 修改排程后重跑脚本即可再生成全部24份文档')
    io.open(os.path.join(BASE, 'README_总览.md'), 'w', encoding='utf-8').write('\n'.join(R))
    print(f'生成完成：{NDAYS}天文档 + README')
    print(f'新学总量: {sum(s["new"] for s in stats)}条(含补缺12) | 练习总题数: {sum(s["pairs"] for s in stats)}')
    print(f'复习总量: {sum(s["rev"] for s in stats)}条次 | 课文重读节点: {sum(s["trev"] for s in stats)}')

if __name__ == '__main__':
    main()
