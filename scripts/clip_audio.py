#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""clip_audio.py —— 用**纯 Python** 从课堂录音里切出小片段（无需 ffmpeg）。

为什么不用 ffmpeg：沙箱/CI 里没有 ffmpeg，而这批文件是 **CBR 40 kbps / 16 kHz / mono**
的 MPEG2 Layer III，帧长恒定 180 字节、每帧 576 采样（=36 ms），按帧切就是合法 MP3。

产物：
  docs/audio/clips/L{n}-{mmss}-{slug}.mp3   小片段（约 40–70 秒，200–350 KB）
  docs/audio/clips/index.json               {"L11@2351": "L11-39-11-...mp3", ...}

用法：
  python3 scripts/clip_audio.py            # 按内置清单生成
  python3 scripts/clip_audio.py --list     # 只看会切哪些
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
AUDIO = ROOT / 'lecture' / 'final-g1y1'
OUT = ROOT / 'docs' / 'audio' / 'clips'
CN = {1: '一', 2: '二', 3: '三', 4: '四', 5: '五', 6: '六',
      7: '七', 8: '八', 9: '九', 10: '十', 11: '十一', 12: '十二'}
FRAME = 180          # 恒定帧长（40 kbps @16 kHz）
FRAME_SEC = 0.036    # 576 / 16000
CLIP_SEC = 55        # 每段长度（秒）

# 要切的片段：标签 → (第几次课, 开始秒)。开始秒取自转写的章节时间码。
CLIPS = [
    ('五题段③ 2-2 湿っぽく（p24）',      8,  None, r'湿っぽく'),
    ('五题段④ 2-3 信号色（p26）',        9,  None, r'信号機|青信号'),
    ('五题段⑤ 3-1 第一段（p29）',        11, 1452, None),
    ('三题 音を立てる／音が立つ',         11, 2351, None),
    ('三题 ～てある vs ～ている',          5,  None, r'てある'),
    ('三题 ～のに役立つ',                 8,  None, r'のに'),
    ('三题 と/たら/ば/なら 四大假定',      9,  None, r'假定|と・たら|ば・なら'),
    ('四题 ～のは～ためだ',               7,  None, r'のは.*ため|ためです'),
    ('一题 词性与读音的边界',              1,  None, r'题型|分值'),
    ('二题 汉字写法：字形易错',            6,  None, r'保つ'),
]


def slug(s: str) -> str:
    s = re.sub(r'[\s　]+', '-', s.strip())
    s = re.sub(r'[\\/:*?"<>|／（）()「」【】、，。・～~]', '', s)
    return s[:28]


def lesson_parts(no: int) -> list[pathlib.Path]:
    """第 N 次课的录音（第 5、6 次课被切成 -1 / -2 两部分，按顺序返回）"""
    pat = re.compile('^第' + CN[no] + '次课_([0-9]{8})')
    for p in (ROOT / '考试').glob('第*次课_*完整转写与课本解读.md'):
        m = pat.match(p.name)
        if not m:
            continue
        parts = sorted(AUDIO.glob(m.group(1) + ' 第' + CN[no] + '次课*_slim.mp3'))
        if parts:
            return parts
    raise SystemExit('找不到第%d次课的录音' % no)


def lesson_bytes(no: int) -> bytes:
    return b''.join(p.read_bytes() for p in lesson_parts(no))


def find_time(no: int, pattern: str) -> int:
    """在转写里找该模式第一次出现（正式开讲后）的章节起始秒"""
    pat = re.compile('^第' + CN[no] + '次课_[0-9]{8}')
    for p in (ROOT / '考试').glob('第*次课_*完整转写与课本解读.md'):
        if not pat.match(p.name):
            continue
        cur, best = 0, None
        for ln in p.read_text(encoding='utf-8').splitlines():
            if ln.startswith('## '):
                m = re.search(r'([0-9]{2}):([0-9]{2})', ln)
                if m:
                    cur = int(m.group(1)) * 60 + int(m.group(2))
            if re.search(pattern, ln) and cur > 0:
                best = cur
                break
        return best or 0
    return 0


def first_frame(data: bytes) -> int:
    """找到第一个"合法"帧头：MPEG1/2 Layer III，bitrate_idx 在位率表内，采样率合法"""
    for i in range(len(data) - 4):
        if data[i] != 0xFF:
            continue
        b2 = data[i + 1]
        if (b2 & 0xE0) != 0xE0:            # 前 3 位必须全是 1
            continue
        ver = (b2 >> 3) & 0x03             # 11=MPEG1 · 10=MPEG2 · 00=MPEG2.5
        layer = (b2 >> 1) & 0x03           # 01=Layer III
        if ver == 1 or layer != 1:
            continue
        b3 = data[i + 2]
        br = (b3 >> 4) & 0x0F
        sr = (b3 >> 2) & 0x03
        if br in (0, 15) or sr == 3:
            continue
        return i
    raise SystemExit('找不到合法 MP3 帧头')


def cut(data: bytes, start: int, dur: int, dst: pathlib.Path) -> int:
    first = first_frame(data)
    f0 = first + (start // FRAME_SEC) * FRAME
    n = int(dur / FRAME_SEC)
    chunk = data[int(f0):int(f0) + n * FRAME]
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(chunk)
    return len(chunk)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--list', action='store_true')
    a = ap.parse_args(argv)

    index = {}
    total = 0
    for label, no, fixed_t, pattern in CLIPS:
        t = fixed_t if fixed_t is not None else find_time(no, pattern)
        if not t:
            print(f'::warning::跳过「{label}」：定位不到时间码')
            continue
        name = f"L{no}-{t//60}-{t%60:02d}-{slug(label)}.mp3"
        if a.list:
            print(f'第{no}次课 {t//60}:{t%60:02d}  {label}  -> {name}')
            continue
        nbytes = cut(lesson_bytes(no), t, CLIP_SEC, OUT / name)
        index[f'L{no}@{t}'] = name
        total += nbytes
        print(f'{name}  {nbytes/1024:.0f} KB')

    if not a.list:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'index.json').write_text(
            json.dumps({'clips': index, 'clip_seconds': CLIP_SEC},
                       ensure_ascii=False, indent=1, sort_keys=True) + '\n',
            encoding='utf-8')
        print(f'共 {len(index)} 段 · {total/1048576:.1f} MB -> {OUT.relative_to(ROOT)}/')
    return 0


if __name__ == '__main__':
    sys.exit(main())
