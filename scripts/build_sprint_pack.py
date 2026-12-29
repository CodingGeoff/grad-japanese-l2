#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""「全速冲刺版」：重点考点全部保留，整体加速过一遍。

速度映射（相对 build_paced_pack 的 A/B/C 分级）：
  A 重点·核心     → 1.50×
  B 次重点·理解   → 1.60×
  C 基础/没那么重要 → 1.80×

复用 build_paced_pack.SEGMENTS（73 段，已剔除闲聊/心路/非考点）与
build_exam_clips_pack.lesson_files 定位原声，ffmpeg atempo 变速（音高不变），
统一重编码拼接，输出时间戳连续的干净单文件。

产物：
  考试/考前36小时_听觉复习包/06_考点全速冲刺_重点1.5x_次重点1.6x_基础1.8x.mp3
  考试/考前36小时_听觉复习包/考点全速冲刺清单.md

用法: python3 scripts/build_sprint_pack.py
"""
from __future__ import annotations
import pathlib, subprocess, shutil
import build_exam_clips_pack as exam
import build_paced_pack as paced
import build_listen_pack as listen

ROOT = pathlib.Path(__file__).resolve().parent.parent
PACK = ROOT / "考试" / "考前36小时_听觉复习包"
TMP = PACK / "_sprint_tmp"
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"

SPEED = {"A": 1.50, "B": 1.60, "C": 1.80}
LEVEL_NAME = {"A": "重点·1.50×", "B": "次重点·1.60×", "C": "基础/次要·1.80×"}


def main():
    TMP.mkdir(exist_ok=True)
    parts, rows = [], []
    total_raw = total_out = 0.0
    for i, (key, part, s, e, lv, label) in enumerate(paced.SEGMENTS, 1):
        src = exam.lesson_files(key, part)[0]
        out = TMP / f"seg_{i:02d}.mp3"
        spd = SPEED[lv]
        subprocess.run([FFMPEG, "-y", "-v", "error", "-ss", str(s), "-t", str(e - s),
                        "-i", str(src), "-filter:a", f"atempo={spd:.2f}",
                        "-ar", "16000", "-ac", "1", "-c:a", "libmp3lame", "-b:a", "40k", str(out)],
                       check=True)
        parts.append(out)
        out_dur = (e - s) / spd
        total_raw += (e - s)
        total_out += out_dur
        name = '复习课' if key == 'R' else f'第{key}次课' + (f'-P{part}' if part else '')
        mm = lambda t: f'{t//60}:{t%60:02d}'
        rows.append(f'| {i} | {name} | {mm(s)}–{mm(e)} | {lv} {spd:.2f}× | {label} |')
        print(f'  {i:02d} {name} {mm(s)}-{mm(e)} {lv} {spd:.2f}x -> {out_dur/60:.1f}分')

    concat = TMP / 'concat.txt'
    concat.write_text('\n'.join(f"file '{p.as_posix()}'" for p in parts), encoding='utf-8')
    dst = PACK / '06_考点全速冲刺_重点1.5x_次重点1.6x_基础1.8x.mp3'
    subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0",
                    "-i", str(concat), "-c:a", "libmp3lame", "-b:a", "40k",
                    "-ar", "16000", "-ac", "1", str(dst)], check=True)
    shutil.rmtree(TMP, ignore_errors=True)

    lines = ["# 考点全速冲刺 · 时间码清单", "",
             "> 重点考点全部保留，整体加速过一遍：A 重点 1.50×、B 次重点 1.60×、C 基础/没那么重要 1.80×。",
             "> 由 `scripts/build_sprint_pack.py` 生成；音频见 `06_考点全速冲刺_重点1.5x_次重点1.6x_基础1.8x.mp3`。", "",
             "## 速度规则", "",
             "| 等级 | 速度 | 包含 |",
             "|---|---|---|",
             "| **A 重点·核心** | 1.50× | 复习课点名、第四题默写与易错字、第五题点名段、翻译评分实训、15 句母本、考试预警／题型情报 |",
             "| **B 次重点·理解** | 1.60× | 课文逐句、口述译文、核心语法实景、「言葉の使い方」重点词条 |",
             "| **C 基础/次要** | 1.80× | 词性／动词分类／活用音便复盘、单词表逐词、题型规则复述、非点名段 |", "",
             "## 分段清单", "",
             "| # | 课次 | 原课时间段 | 等级/速度 | 内容 |",
             "|---:|---|---|---|---|"]
    lines += rows
    lines += ["", f"**合计**：原 {total_raw/60:.1f} 分 → 变速后 {total_out/60:.1f} 分（{total_out/3600:.2f} 小时） · {dst.stat().st_size/1048576:.1f} MB",
              "", "> 提示：1.5× 的重点段适合已听过一遍后冲刺复盘；首次精听仍建议用 05 分级变速（重点原速）或 04 原速版。"]
    (PACK / '考点全速冲刺清单.md').write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"完成 -> {dst.name}  {dst.stat().st_size/1048576:.1f} MB  变速后 {total_out/60:.1f} 分")
    listen.write_m3u()


if __name__ == '__main__':
    main()
