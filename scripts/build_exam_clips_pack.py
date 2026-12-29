#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把「涉及考点／可考」的老师讲解按时间码切出并拼成一份精华音频。

依据：12 份「第 N 次课_完整转写与课本解读.md」＋期末复习音频转写的章节时间码；
只保留考点／可考讲解，剔除「课前寒暄/课后闲聊/心路/非考点/自学安排」等噪声段。

音频为 CBR 40kbps/16kHz/mono 的 MPEG2 Layer III，帧长恒定 180B、0.036s/帧，
按帧切即为合法 MP3，拼接字节流不损音质、无需 ffmpeg。

产物：
  考试/考前36小时_听觉复习包/04_考点讲解精华_去闲聊去噪声.mp3
  考试/考前36小时_听觉复习包/考点讲解时间码清单.md
并更新 考前36小时_听单.m3u8

用法: python3 scripts/build_exam_clips_pack.py
"""
from __future__ import annotations
import pathlib, re, shutil
import build_listen_pack as listen   # 复用 write_m3u

ROOT = pathlib.Path(__file__).resolve().parent.parent
AUDIO = ROOT / "lecture" / "final-g1y1"
PACK = ROOT / "考试" / "考前36小时_听觉复习包"
FRAME, FRAME_SEC = 180, 0.036

# 时间码 -> (课次标识, 部分(1/2/None), 起始秒, 结束秒, 标签)
# 课次标识：'R'=复习课，1..12=第 N 次课；部分仅第 5、6 次课分 P1/P2
SEGMENTS = [
    # ---- 期末复习课（最终口径，最高优先）----
    ('R', None, 60,   5204, '复习课·第1–5题全部考点＋默写易错字＋日译中点名＋考场纪律（01:00–86:44，去开头无语音与课后闲聊）'),

    # ---- 第1次课 ----
    (1, None, 385,   1192, '题型与分数规则逐题交代（06:25–19:52）'),
    (1, None, 1500,  2340, '第1课单词表逐词精讲＋语法框架（25:00–39:00）'),
    (1, None, 3210,  3533, '「表現と文型」优先·教师用书译文观（53:30–58:53）'),
    (1, None, 3608,  4696, '「言葉の使い方」逐句＋口述译文（60:08–78:16）'),
    (1, None, 4698,  5134, '词性总复习·四大句种·形容词四形式六说法（78:18–85:34）'),

    # ---- 第2次课（剔除 82:20–96:48 进度调整与闲聊）----
    (2, None, 0,     4940, '动词分类·活用音便·言葉の使い方逐句（00:00–82:20，含てある/すべて/連続/常に/振り返る/まさに/改めて）'),

    # ---- 第3次课（全节皆考点）----
    (3, None, 0,     4598, '第1课「表現と文型」5项全解＋敬语＋事情＋～さ＋べき＋～にせよ＋～において＋～ということだ（00:00–76:38）'),

    # ---- 第4次课（剔除 32:20–45:21 心路、83:07 后闲聊）----
    (4, None, 504,   1940, '1-1 第1–3段＋〜のです全解（08:24–32:20）'),
    (4, None, 2721,  4987, '1-1 第4–7段＋若さ段＋五-1「年齢を重ねた今」段（45:21–83:07）'),

    # ---- 第5次课（P1 全＋P2 全，皆考点）----
    (5, 1,    0,     3605, '1-2 书信全段＋五-2＋〜てほしい全解＋1-3 前半（P1 00:00–60:05）'),
    (5, 2,    0,     1105, '1-3 后半＋第2课言葉の使い方前4词（P2 00:00–18:25）'),

    # ---- 第6次课（P1 全＋P2 至 24:10，剔除收课）----
    (6, 1,    0,     3044, '2-1 言葉の使い方9词＋見える三句型＋表現と文型1/2（P1 00:00–50:44）'),
    (6, 2,    0,     1450, '表現と文型3/4/5＋考试预警·读音字形（P2 00:00–24:10）'),

    # ---- 第7次课（剔除开头寒暄、43:29–55:23 心路）----
    (7, None, 444,   2609, '2-1 第1–2段＋★翻译评分实训＋五-3「つまり…」段（07:24–43:29）'),
    (7, None, 3323,  5091, '2-1 第3–4段＋見える/見せる＋结尾段（55:23–84:51）'),

    # ---- 第8次课（剔除 05:09 过渡、63:09–66:14 心路、80:10 后闲聊）----
    (8, None, 0,     309,  '2-1 结尾句收尾（00:00–05:09）'),
    (8, None, 345,   3789, '2-2 全段＋★湿っぽく＋翻译评分实训＋工夫を凝らす（05:45–63:09）'),
    (8, None, 3974,  4810, '2-3 第1–2段＋青信号＝绿灯（66:14–80:10）'),

    # ---- 第9次课（剔除 01:57–04:01 心路）----
    (9, None, 0,     3340, '2-3 第2–5段＋四大假定＋五-4 p26 第2、3段（00:00–55:40）'),
    (9, None, 3348,  4816, '第3课言葉の使い方：ズルズル/組む/そろえる＋てある（55:48–80:16）'),

    # ---- 第10次课（全节皆考点）----
    (10, None, 0,    4821, '第3课言葉の使い方＋文型5项（とか/まい/ばすむ/てはかなわない/てほしい）＋主课文导入（00:00–80:21）'),

    # ---- 第11次课（剔除 80:44 后闲聊）----
    (11, None, 44,   4809, '3-1 逐段＋五-5「私はマンガ家なので」＋音を立てる＋知っていればすむ（00:44–80:09）'),

    # ---- 第12次课（剔除 01:45–06:15 非考点、43:00–52:20 文化长谈、80:14 后收尾）----
    (12, None, 0,    105,  '阅读文三不考＋题型总说明（00:00–01:45）'),
    (12, None, 375,  2580, '3-1 末段＋考试预警＋3-2 文体/标题/首句至第5句（06:15–43:00）'),
    (12, None, 3140, 4814, '3-2 第6段至末段＋★人目にあまる（52:20–80:14）'),
]


def lesson_files(key, part):
    """返回该课对应部分的 mp3 路径（第5/6次课按 part=1/2 区分）。"""
    if key == 'R':
        return [AUDIO / '日语期末复习重点与考试提醒_slim.mp3']
    cn = {1:'一',2:'二',3:'三',4:'四',5:'五',6:'六',7:'七',8:'八',9:'九',10:'十',11:'十一',12:'十二'}[key]
    pat = re.compile('^第' + cn + '次课_([0-9]{8})')
    for p in (ROOT / '考试').glob('第*次课_*完整转写与课本解读.md'):
        m = pat.match(p.name)
        if not m:
            continue
        date = m.group(1)
        if part:
            hits = sorted(AUDIO.glob(f'{date} 第{cn}次课-{part}_slim.mp3'))
        else:
            hits = sorted(AUDIO.glob(f'{date} 第{cn}次课*_slim.mp3'))
        if hits:
            return hits
    raise SystemExit(f'找不到第{key}次课 part={part} 的录音')


def first_frame(data: bytes) -> int:
    for i in range(len(data) - 4):
        if data[i] != 0xFF:
            continue
        b2 = data[i + 1]
        if (b2 & 0xE0) != 0xE0:
            continue
        ver = (b2 >> 3) & 0x03
        layer = (b2 >> 1) & 0x03
        if ver == 1 or layer != 1:
            continue
        b3 = data[i + 2]
        br = (b3 >> 4) & 0x0F
        sr = (b3 >> 2) & 0x03
        if br in (0, 15) or sr == 3:
            continue
        return i
    raise SystemExit('找不到合法 MP3 帧头')


def slice_frames(data: bytes, start: int, end: int) -> bytes:
    base = first_frame(data)
    f0 = base + int(start / FRAME_SEC) * FRAME
    f1 = base + int(end / FRAME_SEC) * FRAME
    f1 = min(f1, ((len(data) - base) // FRAME) * FRAME + base)
    return data[f0:f1]


def main():
    out = bytearray()
    lines = ["# 考点讲解精华 · 时间码清单", "",
             "> 只拼「涉及考点／可考」的老师讲解，已剔除课前寒暄、课后闲聊、心路、非考点、自学安排。",
             "> 片段按课次顺序拼接；音频见 `04_考点讲解精华_去闲聊去噪声.mp3`。", "",
             "| # | 课次 | 时间段 | 时长 | 内容 |", "|---:|---|---|---:|---|"]
    total = 0
    for idx, (key, part, s, e, label) in enumerate(SEGMENTS, 1):
        files = lesson_files(key, part)
        data = b''.join(p.read_bytes() for p in files)
        chunk = slice_frames(data, s, e)
        out += chunk
        dur = len(chunk) / FRAME * FRAME_SEC
        total += dur
        name = '复习课' if key == 'R' else f'第{key}次课' + (f'-P{part}' if part else '')
        mm = lambda t: f'{t//60}:{t%60:02d}'
        lines.append(f'| {idx} | {name} | {mm(s)}–{mm(e)} | {dur/60:.1f}分 | {label} |')
    dst = PACK / '04_考点讲解精华_去闲聊去噪声.mp3'
    dst.write_bytes(bytes(out))
    lines += ["", f"**合计 {total/60:.1f} 分（{total/3600:.2f} 小时） · {len(out)/1048576:.1f} MB**",
              "", "> 说明：源文件为 40kbps/16kHz/mono 的 slim 版（已做初步瘦身），按帧无损拼接、未再降噪，以保留老师原声清晰度。"]
    (PACK / '考点讲解时间码清单.md').write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"考点精华 -> {dst.name}  {len(out)/1048576:.1f} MB  {total/60:.1f} 分")
    listen.write_m3u()


if __name__ == '__main__':
    main()
