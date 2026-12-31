#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mobile_fix.py —— 给所有已生成的页面补一层"手机不左右滑"的适配。

做两件事（幂等，可重复跑）：

1. **把宽表格变成卡片行**：给每个 `<td>` 加上 `data-l="列名"`（列名取自该表 `<th>`），
   手机上 `thead` 隐藏、`tr` 变成一张小卡片、每个单元格前面显示列名。
   这样就**不需要左右滑动**，也不会把字挤成一列。
2. **注入一段只在窄屏生效的 CSS**（`<style id="mob-fix">`）：
   - 表格卡片化（只对带 data-l 的表格生效，未处理的表保持原样）
   - 长代码/URL 允许断行（`overflow-wrap:anywhere`），不再把版心撑宽
   - 触控目标最小 40px 高、正文 15px、行高 1.75
   - `.tw` 不再横向滚动（表已经卡片化，无需滚）

用法：
  python3 scripts/mobile_fix.py docs/*.html          # 就地修补
  python3 scripts/mobile_fix.py docs/final.html --check   # 只报告会怎么改
"""
from __future__ import annotations

import argparse
import re
import sys
import pathlib

MARK = 'id="mob-fix"'

CSS = """<style id="mob-fix">
/* ── 手机适配（由 scripts/mobile_fix.py 注入，勿手改，改脚本后重跑） ── */
@media (max-width: 760px){
  /* 1) 宽表格 → 卡片行：不再左右滑动 */
  .tw{overflow-x:visible !important;border:0 !important;border-radius:0 !important;margin:10px 0 !important}
  table,table[data-cards]{min-width:0 !important;max-width:100% !important;
    display:block;width:100%;border-collapse:collapse}
  table[data-cards] thead{display:none}
  table[data-cards] tbody{display:block;width:100%}
  table[data-cards] tr{display:block;width:100%;box-sizing:border-box;
    border:1px solid var(--line,#e3e7f2);border-radius:12px;background:#fff;
    padding:8px 10px;margin:0 0 8px 0}
  table[data-cards] td{display:grid;grid-template-columns:4.6em minmax(0,1fr);gap:6px;
    width:100% !important;box-sizing:border-box;border:0 !important;padding:2px 0 !important;
    font-size:14.5px;line-height:1.7;text-align:left !important;white-space:normal !important}
  table[data-cards] td[data-l]:not([data-l=""])::before{
    content:attr(data-l);font-size:11px;font-weight:700;letter-spacing:.02em;
    color:#98a1b6;padding-top:3px}
  table[data-cards] td:first-child{display:block;font-weight:700;color:#2c3550;
    font-size:15px;margin-bottom:2px}
  table[data-cards] td:first-child::before{display:block;color:#b3bbd0;margin-bottom:1px;padding-top:0}

  /* 2) 长串（URL / 代码 / 假名长词）允许断行，别把版心撑宽 */
  body{overflow-wrap:anywhere}
  code,pre,kbd,samp{white-space:pre-wrap !important;overflow-wrap:anywhere}
  pre{max-width:100%;overflow-x:auto}

  /* 3) 可点区域够大 + 正文字号适合拇指阅读 */
  .p{margin:10px 0}
  a.chip,.seek,.pill,.deep{min-height:0}
  .seek{padding:2px 7px}
  input,button,select,textarea{font-size:16px}   /* 避免 iOS 聚焦时自动放大 */
  .topbar,.mob-modes{gap:6px}

  /* 4) 侧栏抽屉化：默认不占位，点 ☰ 才出现 */
  .sidebar{position:fixed !important;left:0;top:0;bottom:0;z-index:60;
    transform:translateX(-100%);transition:transform .22s ease;
    box-shadow:0 8px 40px rgba(16,24,48,.25)}
  .sidebar.open{transform:none}
  .nav-scroll{overflow-y:auto;-webkit-overflow-scrolling:touch}

  /* 5) 正文两栏/粘性元素在窄屏一律单列 */
  .cols,.grid2,.two-col{display:block !important}
  .sticky{position:static !important}

  /* 6) 朗读条：音色独占一行、倍速一行横滑（不在窄屏折成三排） */
  .lesson-audio,.ap-audio{flex-direction:column;align-items:stretch;gap:8px}
  .la-main{width:100%}
  .voice-row{flex-wrap:wrap;gap:6px}
  .voice-sel{flex:1 1 100%;max-width:none}
  .speed-group{display:flex;flex-wrap:nowrap;overflow-x:auto;gap:6px;
    padding-bottom:2px;-webkit-overflow-scrolling:touch;scrollbar-width:none}
  .speed-group::-webkit-scrollbar{display:none}
  .speed-group .speed-btn{flex:0 0 auto}
  .ap-audio{margin:10px 0 14px}
}
@media (max-width: 420px){
  table[data-cards] td{font-size:14px}
  body{font-size:15px}
}
</style>
"""

TH_RX = re.compile(r'<th\b[^>]*>(.*?)</th>', re.S)
TABLE_RX = re.compile(r'<table\b[^>]*>.*?</table>', re.S)
TD_RX = re.compile(r'<td\b([^>]*)>', re.S)


def strip_tags(s: str) -> str:
    s = re.sub(r'<[^>]+>', '', s)
    return re.sub(r'\s+', ' ', s).strip()


def fix_table(m: re.Match) -> str:
    table = m.group(0)
    if 'data-cards' in table:
        return table
    heads = [strip_tags(h) for h in TH_RX.findall(table)]
    if not heads:
        return table                      # 没有表头的表不动（避免瞎标）
    heads = [h[:14] for h in heads]

    # 只在 tbody 里按行补 data-l；已有 data-l 的原样保留
    def per_row(row_m: re.Match) -> str:
        row = row_m.group(0)
        idx = [0]

        def per_td(td_m: re.Match) -> str:
            attrs = td_m.group(1)
            i = idx[0]
            idx[0] += 1
            if 'data-l=' in attrs or i >= len(heads) or not heads[i]:
                return td_m.group(0)
            return f'<td{attrs} data-l="{heads[i]}">'

        return TD_RX.sub(per_td, row)

    body = re.sub(r'<tr\b.*?</tr>', per_row, table, flags=re.S)
    body = body.replace('<table', '<table data-cards', 1)
    return body


def process(html: str) -> tuple[str, int, bool]:
    n0 = len(TABLE_RX.findall(html))
    out = TABLE_RX.sub(fix_table, html)
    changed_tables = sum(1 for t in TABLE_RX.findall(out) if 'data-cards' in t)
    if MARK in out:
        out = re.sub(r'<style id="mob-fix">.*?</style>', CSS.strip(), out, flags=re.S)
    else:
        pass
    if MARK not in out:
        if '</head>' in out:
            out = out.replace('</head>', CSS + '</head>', 1)
        else:
            out = CSS + out
    return out, changed_tables, MARK in html


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args(argv)
    rc = 0
    for f in a.files:
        p = pathlib.Path(f)
        if not p.exists():
            print(f'跳过（不存在）：{f}'); continue
        src = p.read_text(encoding='utf-8')
        out, n, had = process(src)
        status = 'already' if had else 'inject'
        if a.check:
            print(f'{p.name:18s} 卡片化表格 {n:3d} 个 · CSS {status}')
            continue
        if out != src:
            p.write_text(out, encoding='utf-8')
            print(f'{p.name:18s} ✅ 卡片化表格 {n:3d} 个 · CSS {status} · {len(src.encode())}→{len(out.encode())} B')
        else:
            print(f'{p.name:18s} 无变化')
    return rc


if __name__ == '__main__':
    sys.exit(main())
