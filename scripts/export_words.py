#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""export_words.py —— 把 74 项词池导出成**跨仓库契约文件** words.json（schema v1）。

真源：`考试/_final/words_table.md`（6 列｜课·号 / 词 / 读音 / 一题 / 二题 / 易错点）
产物：`dist/words.json`

设计规矩（与 kanji-tool 的约定，见 docs_src/kanji-tool_GH_Action_联动设计.md）：
  1. 只加字段不改语义；删字段升主版本
  2. 无时间戳、按 id 排序、UTF-8 NFC —— 同样的输入必须产出字节级相同的文件
  3. id 永久不复用（课程-表-序号）
  4. 导出即自检：条数、id 唯一、假名读音、flags 与词形自洽

用法：
  python3 scripts/export_words.py --src 考试/_final/words_table.md --out dist/words.json --content-sha "$GITHUB_SHA"
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import sys
import unicodedata

SCHEMA_VERSION = "1.0"
MIN_ITEMS = 70          # 词池只许多不许少；掉到 70 以下说明源表被改坏了
KANA = re.compile(r'^[ぁ-ゖゝゞー〜～・\s]+$')
KATA = re.compile(r'^[ァ-ヺヽヾー・\s]+$')
FLAG_RX = {
    'no_kanji': r'✘\s*无汉字',
    'need_kanji': r'✔\s*须补汉字',
    'affix': r'✘?\s*词缀',
    'katakana': r'片假名',
}


def nfc(s: str) -> str:
    return unicodedata.normalize('NFC', s.strip())


def parse_table(path: pathlib.Path) -> list[dict]:
    items: list[dict] = []
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if not line.startswith('|') or line.startswith('|:') or '课·号' in line:
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        if len(cells) < 5:
            continue
        key, lemma, reading, c1, c2 = (nfc(x) for x in cells[:5])
        note = nfc(cells[5]) if len(cells) > 5 else ''
        m = re.match(r'^(\d+-\d+)\s*#(\d+)$', key)
        if not m:
            continue
        table, num = m.group(1), int(m.group(2))
        lemma_clean = lemma.lstrip('〜～')
        is_kata = bool(KATA.match(reading) or KATA.match(lemma_clean))
        is_affix = bool(re.search(FLAG_RX['affix'], c1 + c2)) or lemma.startswith(('〜', '～'))
        flags = {
            'has_kanji': (not is_kata) and (not is_affix) and not re.search(FLAG_RX['no_kanji'], c1 + c2),
            'need_kanji': bool(re.search(r'须补汉字', c2)),
            'katakana': is_kata,
            'affix': is_affix,
        }
        kanji = [ch for ch in lemma_clean if '\u4e00' <= ch <= '\u9fff']
        items.append({
            'id': f'{table}-{num:03d}',
            'lesson': int(table.split('-')[0]),
            'table': table,
            'no': num,
            'lemma': lemma_clean,
            'reading': reading,
            'kanji': kanji,
            'flags': flags,
            'exam': {'q1': '✔' in c1, 'q2': '✔' in c2},
            'pitfall': note,
        })
    return sorted(items, key=lambda x: x['id'])


def check(items: list[dict]) -> list[str]:
    errs: list[str] = []
    if len(items) < MIN_ITEMS:
        errs.append(f'词条数 {len(items)} < 下限 {MIN_ITEMS}（源表被改坏了？）')
    ids = [i['id'] for i in items]
    if len(ids) != len(set(ids)):
        dup = sorted({x for x in ids if ids.count(x) > 1})
        errs.append(f'id 重复：{dup[:5]}')
    for i in items:
        if not i['lemma'] or not i['reading']:
            errs.append(f"{i['id']}：词形或读音为空")
        if not (KANA.match(i['reading']) or (i['flags']['katakana'] and KATA.match(i['reading']))):
            errs.append(f"{i['id']}：读音非纯假名「{i['reading']}」")
        if i['flags']['has_kanji'] and not i['kanji']:
            errs.append(f"{i['id']}：标了有汉字但拆不出汉字「{i['lemma']}」")
        if not i['flags']['has_kanji'] and i['kanji'] and not i['flags']['affix']:
            errs.append(f"{i['id']}：标了无汉字却含汉字「{i['lemma']}」")
    return errs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default='考试/_final/words_table.md')
    ap.add_argument('--out', default='dist/words.json')
    ap.add_argument('--content-sha', default='')
    ap.add_argument('--check-only', action='store_true')
    ap.add_argument('--prev', default=None,
                    help='上一版 words.json；若新版条数比它少则拒绝覆盖（防"内容被弄没"）')
    ap.add_argument('--allow-shrink', action='store_true',
                    help='确实要删词时才加：允许条数下降')
    a = ap.parse_args(argv)

    src = pathlib.Path(a.src)
    if not src.exists():
        print(f'::error::源表不存在：{src}', file=sys.stderr)
        return 2
    items = parse_table(src)
    errs = check(items)
    if errs:
        for e in errs:
            print(f'::error::{e}', file=sys.stderr)
        return 1

    # 说明：**不写入 content_sha**。文件自己被某个 commit 装着，那个 commit 就是溯源；
    # 若把 sha 写进内容里，每跑一次都会产生新字节 → 触发无意义的提交与下游重同步。
    doc = {
        'schema_version': SCHEMA_VERSION,
        'generated_by': 'grad-japanese-l2/scripts/export_words.py',
        'count': len(items),
        'items': items,
    }
    # ── 防丢内容：条数只许增不许减（除非显式 --allow-shrink）─────────────
    prev = pathlib.Path(a.prev) if a.prev else None
    if prev and prev.exists() and not a.allow_shrink:
        try:
            old = json.loads(prev.read_text(encoding='utf-8'))
            old_n = int(old.get('count') or len(old.get('items') or []))
        except Exception as e:
            print(f'::warning::上一版 words.json 读不了（{e}），跳过条数守卫')
            old_n = 0
        if old_n and len(items) < old_n:
            print(f'::error::新导出 {len(items)} 项 < 上一版 {old_n} 项；'
                  f'疑似源表被改坏。确认要删词请加 --allow-shrink', file=sys.stderr)
            return 1

    body = json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + '\n'
    digest = hashlib.sha256(body.encode()).hexdigest()
    print(f'items={len(items)} sha256={digest[:16]}')
    if not a.check_only:
        out = pathlib.Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        # 原子写：先写 .tmp 再 os.replace —— 中途被杀不会留下半个文件
        tmp = out.with_suffix(out.suffix + '.tmp')
        tmp.write_text(body, encoding='utf-8')
        os.replace(tmp, out)
        print(f'-> {out} ({len(body.encode())} bytes)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
