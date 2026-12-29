#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 12 份课堂转写＋复习音频转写中，抽取老师逐字稿引文，按时间码整理成结构化数据。

只取「老师亲口说的话」：〔校正原话〕〔原话〕〔口述译文〕〔考试预警〕〔心路〕等引文块，
以及 `- **MM:SS** 「…」` / `- MM:SS–MM:SS「…」` 带时间戳的逐字句；
剔除课本原文、考点解析、课本坐标、目录、心路总结等非口语正文。

产出供 build_verbatim_doc.py 使用：_verbatim.json（按课次+时间排序的引文列表）
"""
from __future__ import annotations
import json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
EX = ROOT / "考试"
CN = {1:'一',2:'二',3:'三',4:'四',5:'五',6:'六',7:'七',8:'八',9:'九',10:'十',11:'十一',12:'十二'}

# 本次附带的 ASR 口误修正（老师转写里已大多校正，这里补几处常见误识别）
ASR_FIX = [
    (r'信号鸡', '信号機'), (r'二十六叶', '26 页'), (r'二十九叶', '29 页'),
    (r'十二叶', '12 页'), (r'二爷本来', '二页本来'), (r'靠得很密集', '考得很密集'),
    (r'芝麻里', 'つまり'), (r'吃那里', 'つまり'), (r'十条贝', 'しめっぽく'),
]


def to_sec(mmss):
    m = re.match(r'(\d{1,2}):(\d{2})', mmss)
    return int(m.group(1)) * 60 + int(m.group(2)) if m else None


def find_lesson_file(key, part):
    if key == 'R':
        return EX / '期末复习音频_完整深入转写与考试判断.md'
    pat = re.compile('^第' + CN[key] + '次课_([0-9]{8})')
    for p in EX.glob('第*次课_*完整转写与课本解读.md'):
        if pat.match(p.name):
            return p
    raise SystemExit(f'找不到第{key}次课转写')


def clean(s):
    s = s.replace('**', '').replace('`', '')
    s = re.sub(r'^〔[^〕]{1,12}〕\s*', '', s)  # 去掉标签前缀，正文保留
    for pat, rep in ASR_FIX:
        s = re.sub(pat, rep, s)
    return s.strip()


def parse_file(key, part):
    """返回 [(sec, part, text)]，按文档顺序。"""
    path = find_lesson_file(key, part)
    lines = path.read_text(encoding='utf-8').splitlines()
    out = []
    cur_sec = 0
    cur_part = 1
    in_section = False   # 是否进入正式逐时段转写（跳过目录/速览/心路/汇编）

    for ln in lines:
        # 标题行：更新当前时间与部分
        mh = re.match(r'^#{2,3}\s', ln)
        if mh:
            mt = re.search(r'(?:(P[12])\s*)?(\d{1,2}:\d{2})\s*[–—-]\s*(?:(P[12])\s*)?(\d{1,2}:\d{2})', ln)
            if mt:
                p1, s1, p2, s2 = mt.groups()
                if p1: cur_part = int(p1[1])
                elif p2: cur_part = int(p2[1])
                cur_sec = to_sec(s1) or 0
                # 判断是否为正式讲解段
                title = re.sub(r'^#{2,3}\s*[\d.]+\s*', '', ln)
                bad = any(k in title for k in ['目录', '一页速览', '学习心路', '行动清单', '口述译文汇编', '转写质量', '诚实边界', '老师口述译文', '词义口径', '课后闲聊', '课前寒暄'])
                in_section = not bad and ('〔噪声〕' not in title)
            else:
                # 无时间码的标题：若属于收尾类，关闭
                if any(k in ln for k in ['口述译文汇编', '学习心路', '行动清单', '诚实边界', '转写质量']):
                    in_section = False
            continue
        if not in_section:
            continue

        # 逐字时间戳句：`- **MM:SS** 「…」` 或 `- MM:SS–MM:SS「…」`
        mq = re.match(r'^\s*-\s*\*{0,2}(\d{1,2}:\d{2})(?:\s*[–—-]\s*\d{1,2}:\d{2})?\*{0,2}\s*[「"](.+)[」"]\s*$', ln)
        if mq:
            sec = to_sec(mq.group(1))
            out.append((sec, cur_part, clean(mq.group(2))))
            continue
        # 第十二次课格式：`**校正后老师原话（精炼）**：MM:SS–MM:SS「…」`
        mr = re.match(r'^\*\*校正后老师原话（精炼）\*\*：\s*(\d{1,2}:\d{2})(?:\s*[–—-]\s*\d{1,2}:\d{2})?\s*「(.+)」\s*$', ln)
        if mr:
            out.append((to_sec(mr.group(1)), cur_part, clean(mr.group(2))))
            continue
        # 第十二次课格式：`- 老师原话「…」`（整句即老师逐字）
        mt2 = re.match(r'^\s*-\s*老师原话\s*「(.+)」\s*$', ln)
        if mt2:
            out.append((cur_sec, cur_part, clean(mt2.group(1))))
            continue
        # 块引用中的逐字：`> 〔校正原话…〕「…」` 或 `> 〔原话…〕「…」` 或 `> 〔考试预警…〕「…」`
        mb = re.match(r'^\s*>\s*〔[^〕]*(?:原话|口述译文|考试预警|译文|口译|心路)[^〕]*〕\s*(.+)$', ln)
        if mb:
            text = mb.group(1)
            # 抽取所有「…」引文
            quotes = re.findall(r'「([^」]+)」', text)
            body = ' '.join(quotes) if quotes else clean(text)
            body = clean(body)
            if body:
                out.append((cur_sec, cur_part, body))
            continue
        # 行内逐字：`〔口述译文〕「…」` / `〔校正原话〕「…」` / `〔原话〕「…」`
        mi = re.match(r'^\s*〔[^〕]*(?:原话|口述译文|译文|口译)[^〕]*〕\s*(.+)$', ln)
        if mi:
            text = mi.group(1)
            quotes = re.findall(r'「([^」]+)」', text)
            body = clean(' '.join(quotes) if quotes else text)
            if body:
                out.append((cur_sec, cur_part, body))
            continue
    return out


def main():
    data = {}
    for key in ['R'] + list(range(1, 13)):
        # 对分 P 课次（5,6）按 part 分别解析，其余 part=None
        if key in (5, 6):
            data[str(key)] = {}
            for part in (1, 2):
                data[str(key)][str(part)] = parse_file(key, part)
        else:
            data[str(key)] = parse_file(key, None)
        n = len(data[str(key)]) if not isinstance(data[str(key)], dict) else sum(len(v) for v in data[str(key)].values())
        print(f'第{key}次课' if key != 'R' else '复习课', '->', n, '条逐字引文')
    (ROOT / 'scripts' / '_verbatim.json').write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    print('写出 _verbatim.json')


if __name__ == '__main__':
    main()
