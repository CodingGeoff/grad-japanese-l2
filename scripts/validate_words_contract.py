#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""validate_words_contract.py —— 内容侧自检：用与 kanji-tool **同一套规则**校验导出的 words.json。

用法：
  python scripts/validate_words_contract.py vendor/words.json
  python scripts/validate_words_contract.py dist/words.json --min-count 70 --min-schema 1.1
  python scripts/validate_words_contract.py dist/words.json --diff vendor/words.json   # 打印变更摘要

退出码：0 通过 · 1 校验失败 · 2 文件/解析错误

设计原则（与内容仓库约定一致）：
  * 未知字段**忽略**（上游可以加法演进）
  * 必需字段缺失、类型不对、id 重复、flags 与词形不自洽 —— **立即失败**并给 JSON Pointer
  * schema 主版本不匹配 —— 拒绝构建（宁可不发布，也不发错版）
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata

REQUIRED_TOP = ('schema_version', 'count', 'items')
REQUIRED_ITEM = ('id', 'lemma', 'reading', 'kanji', 'flags')
REQUIRED_FLAGS = ('has_kanji', 'need_kanji', 'katakana', 'affix')
KANA = re.compile(r'^[ぁ-ゖゝゞー〜～・\s]+$')
KATA = re.compile(r'^[ァ-ヺヽヾー・\s]+$')
ID_RX = re.compile(r'^[0-9]+-[0-9]+-[0-9]{3}$')


class Fail(Exception):
    pass


def ptr(errors, path, msg):
    errors.append(f'{path}: {msg}')


def validate(doc, min_count=1, min_schema='1.0', max_items=None):
    errs: list[str] = []
    for k in REQUIRED_TOP:
        if k not in doc:
            ptr(errs, '/' + k, '缺少顶层字段')
    if errs:
        return errs

    sv = str(doc['schema_version'])
    try:
        major, minor = (int(x) for x in sv.split('.')[:2])
        need_major, need_minor = (int(x) for x in str(min_schema).split('.')[:2])
    except Exception:
        return ['/schema_version: 无法解析版本号 ' + sv]
    if major != need_major:
        return [f'/schema_version: 主版本 {major} != 工具支持的 {need_major}'
                f'（请升级 kanji-tool，或回退内容仓库的导出脚本）']
    if (major, minor) < (need_major, need_minor):
        errs.append(f'/schema_version: {sv} 低于要求 {min_schema}')

    items = doc.get('items')
    if not isinstance(items, list):
        return ['/items: 必须是数组']
    if doc.get('count') != len(items):
        ptr(errs, '/count', f"声明 {doc.get('count')} 实际 {len(items)}")
    if len(items) < min_count:
        ptr(errs, '/items', f'条目数 {len(items)} < 下限 {min_count}')
    if max_items and len(items) > max_items:
        ptr(errs, '/items', f'条目数 {len(items)} > 上限 {max_items}')

    seen = {}
    for i, it in enumerate(items):
        base = f'/items/{i}'
        if not isinstance(it, dict):
            ptr(errs, base, '不是对象'); continue
        for k in REQUIRED_ITEM:
            if k not in it:
                ptr(errs, f'{base}/{k}', '缺少必需字段')
        if 'id' in it:
            if not ID_RX.match(str(it['id'])):
                ptr(errs, f'{base}/id', f"格式应为 课-表-序号：「{it['id']}」")
            if it['id'] in seen:
                ptr(errs, f'{base}/id', f"与 /items/{seen[it['id']]} 重复")
            seen[it['id']] = i
        for k in ('lemma', 'reading'):
            if k in it:
                if not isinstance(it[k], str) or not it[k].strip():
                    ptr(errs, f'{base}/{k}', '必须是非空字符串')
                elif unicodedata.normalize('NFC', it[k]) != it[k]:
                    ptr(errs, f'{base}/{k}', '不是 NFC 规范化形式（会与上游 diff 天天炸）')
        fl = it.get('flags') or {}
        if isinstance(fl, dict):
            for k in REQUIRED_FLAGS:
                if k not in fl:
                    ptr(errs, f'{base}/flags/{k}', '缺少必需字段')
                elif not isinstance(fl[k], bool):
                    ptr(errs, f'{base}/flags/{k}', '必须是布尔')
            if fl.get('has_kanji') and not it.get('kanji'):
                ptr(errs, base, 'has_kanji=true 但 kanji 为空')
            if not fl.get('has_kanji') and it.get('kanji') and not fl.get('affix'):
                ptr(errs, base, 'has_kanji=false 却含汉字（除非 affix）')
            rd = it.get('reading', '')
            if not (KANA.match(rd) or (fl.get('katakana') and KATA.match(rd))):
                ptr(errs, f'{base}/reading', f'读音非纯假名「{rd}」')
    return errs


def diff(old, new):
    a = {i['id']: i for i in old.get('items', [])}
    b = {i['id']: i for i in new.get('items', [])}
    added = sorted(set(b) - set(a))
    removed = sorted(set(a) - set(b))
    changed = []
    for k in sorted(set(a) & set(b)):
        for f in ('lemma', 'reading', 'kanji', 'flags'):
            if a[k].get(f) != b[k].get(f):
                changed.append((k, f, a[k].get(f), b[k].get(f)))
    return added, removed, changed


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('path')
    ap.add_argument('--min-count', type=int, default=70)
    ap.add_argument('--max-count', type=int, default=400)
    ap.add_argument('--min-schema', default='1.0')
    ap.add_argument('--diff', default=None, help='旧版 words.json，用于打印变更摘要')
    a = ap.parse_args(argv)

    try:
        doc = json.loads(open(a.path, encoding='utf-8').read())
    except FileNotFoundError:
        print(f'::error::{a.path} 不存在', file=sys.stderr); return 2
    except Exception as e:
        print(f'::error::{a.path} 解析失败：{e}', file=sys.stderr); return 2

    errs = validate(doc, a.min_count, a.min_schema, a.max_count)
    if errs:
        for e in errs[:40]:
            print(f'::error::words.json {e}', file=sys.stderr)
        if len(errs) > 40:
            print(f'::error::…共 {len(errs)} 条错误', file=sys.stderr)
        return 1

    print(f"OK schema={doc['schema_version']} count={doc['count']}"
          + (f" content_sha={doc['content_sha'][:12]}" if doc.get('content_sha') else ''))

    # GitHub Actions job summary（本地跑时退化成普通输出）
    lines = []
    if a.diff:
        try:
            old = json.loads(open(a.diff, encoding='utf-8').read())
            added, removed, changed = diff(old, doc)
            lines.append('### 词池变更 vs vendor 快照')
            lines.append(f"- 新增 {len(added)} · 删除 {len(removed)} · 修改 {len(changed)}")
            for x in added[:20]:
                lines.append(f'  - ➕ `{x}` {b_lemma(doc, x)}')
            for x in removed[:20]:
                lines.append(f'  - ➖ `{x}`')
            for k, f, o, n in changed[:20]:
                lines.append(f'  - ✏️ `{k}` {f}: {o} → {n}')
        except Exception as e:                      # 快照缺失/损坏不该让校验失败
            lines.append(f'（diff 跳过：{e}）')
    if lines:
        out = '\n'.join(lines)
        print(out)
        try:
            import os
            if os.environ.get('GITHUB_STEP_SUMMARY'):
                with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as f:
                    f.write(out + '\n')
        except Exception:
            pass
    return 0


def b_lemma(doc, iid):
    for i in doc['items']:
        if i['id'] == iid:
            return f"{i['lemma']}（{i['reading']}）"
    return ''


if __name__ == '__main__':
    raise SystemExit(main())
