#!/usr/bin/env python3
"""生成「考前 36 小时听觉复习包」：
1) 把口播稿按 ## 分块用 edge-tts 合成中文语音，块间留停顿，拼成一份可循环听的浓缩带；
2) 从复习课原声按老师点名时间轴切出关键片段，串成「老师原声精华带」；
3) 生成 m3u 播放列表与使用说明。
用法: python3 scripts/build_listen_pack.py
"""
import asyncio, pathlib, re, subprocess, shutil
import edge_tts

ROOT = pathlib.Path(__file__).resolve().parent.parent
PACK = ROOT / "考试" / "考前36小时_听觉复习包"
SCRIPT = PACK / "口播稿_老师口吻浓缩版.md"
LECT = ROOT / "lecture" / "final-g1y1"
TMP = PACK / "_tmp"
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"

VOICE = "zh-CN-YunxiNeural"   # 温和男声，适合睡前与长时间听
RATE = "-8%"                   # 略慢，听清易错字
PITCH = "+0Hz"

# 复习课原声精华：老师点名第四、第五题与考务的时间轴（秒）
REVIEW = LECT / "日语期末复习重点与考试提醒_slim.mp3"
REVIEW_CLIPS = [
    ("01_3-2末段开场精讲", 60, 240),        # 01:00–04:00
    ("02_第四题易错字逐句", 4664, 4815),    # 77:44–80:15
    ("03_第五题逐段点名",  4815, 5010),     # 80:15–83:30
    ("04_考场纪律提醒",    5059, 5204),     # 84:19–86:44
]


async def tts_chunks():
    text = SCRIPT.read_text(encoding="utf-8")
    blocks = [b.strip() for b in re.split(r"(?m)^##\s+", text)[1:] if b.strip()]
    TMP.mkdir(exist_ok=True)
    parts = []
    for i, b in enumerate(blocks):
        # split 后每块首行是 ## 标题，去掉
        lines = b.splitlines()
        body = "\n".join(lines[1:] if lines else []).strip()
        if not body:
            continue
        body = re.sub(r"[*`>]", "", body)
        out = TMP / f"tts_{i:02d}.mp3"
        await edge_tts.Communicate(body, VOICE, rate=RATE, pitch=PITCH).save(str(out))
        parts.append(out)
        print(f"  TTS 块 {i:02d}: {len(body)} 字 -> {out.name}")
    # 块间插入 0.9 秒静音
    silence = TMP / "silence.mp3"
    subprocess.run([FFMPEG, "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                    "-t", "0.9", "-q:a", "9", str(silence)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    concat = TMP / "concat_tts.txt"
    lines = []
    for p in parts:
        lines.append(f"file '{p.as_posix()}'")
        lines.append(f"file '{silence.as_posix()}'")
    concat.write_text("\n".join(lines), encoding="utf-8")
    out = PACK / "01_耳朵里的复习课_浓缩口播.mp3"
    subprocess.run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
                    "-c", "copy", str(out)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("浓缩口播 ->", out.name, out.stat().st_size, "bytes")
    return out


def teacher_highlights():
    clips = []
    for name, s, e in REVIEW_CLIPS:
        out = TMP / f"clip_{name}.mp3"
        subprocess.run([FFMPEG, "-y", "-ss", str(s), "-t", str(e - s), "-i", str(REVIEW),
                        "-c:a", "libmp3lame", "-b:a", "96k", "-ar", "24000", "-ac", "1", str(out)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        clips.append(out)
        print(f"  切片 {name}: {e-s}s")
    silence = TMP / "silence.mp3"
    if not silence.exists():
        subprocess.run([FFMPEG, "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                        "-t", "0.9", "-q:a", "9", str(silence)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    concat = TMP / "concat_review.txt"
    lines = []
    for c in clips:
        lines.append(f"file '{c.as_posix()}'")
        lines.append(f"file '{silence.as_posix()}'")
    concat.write_text("\n".join(lines), encoding="utf-8")
    out = PACK / "02_老师原声精华带_复习课点名.mp3"
    subprocess.run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
                    "-c", "copy", str(out)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("老师原声精华带 ->", out.name, out.stat().st_size, "bytes")
    return out


def concat_full_lectures():
    """把 12 次课＋复习课共 15 段原声按顺序无损拼成一个完整大文件。"""
    srcs = sorted(LECT.glob("*slim.mp3"))
    assert len(srcs) == 15, f"预期 15 段，实际 {len(srcs)}"
    concat = TMP / "concat_full.txt"
    concat.write_text("\n".join(f"file '{p.as_posix()}'" for p in srcs), encoding="utf-8")
    out = PACK / "03_老师上课原声全集_12次课+复习课_完整拼接.mp3"
    subprocess.run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
                    "-c", "copy", str(out)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("完整拼接 ->", out.name, out.stat().st_size, "bytes")
    return out


def write_m3u():
    items = [
        ("01_耳朵里的复习课_浓缩口播.mp3", "浓缩口播（约8分，睡前/路上/循环听）"),
        ("02_老师原声精华带_复习课点名.mp3", "老师原声·复习课点名精华（约11分，最高优先）"),
        ("03_老师上课原声全集_12次课+复习课_完整拼接.mp3", "老师上课原声全集·完整拼接（18.4小时，整夜循环）"),
        ("04_考点讲解精华_去闲聊去噪声.mp3", "考点讲解精华·只留可考部分（16.1小时，去闲聊/心路/非考点）"),
        ("05_考点讲解精华_重点原速_次重点倍速.mp3", "分级变速（14.5小时，重点原速/次重点1.15×/基础1.35×）"),
        ("06_考点全速冲刺_重点1.5x_次重点1.6x_基础1.8x.mp3", "★全速冲刺（10.2小时，重点1.5×/次重点1.6×/基础1.8×）"),
        (str(LECT / "日语期末复习重点与考试提醒_slim.mp3"), "老师原声·期末复习课完整版（92分，最终口径）"),
        (str(LECT / "20261106 第七次课_slim.mp3"), "第七次课·翻译评分实训＋つまり段"),
        (str(LECT / "20261127 第九次课_slim.mp3"), "第九次课·2-3信号と色 p26 第2、3段"),
        (str(LECT / "20261211 第十一次课_slim.mp3"), "第十一次课·3-1 第1段逐词"),
    ]
    m3u = PACK / "考前36小时_听单.m3u8"
    out = ["#EXTM3U"]
    for path, title in items:
        p = pathlib.Path(path)
        if not p.is_absolute():
            p = PACK / p
        dur = -1
        if p.exists():
            r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                "-of", "default=nw=1:nk=1", str(p)], capture_output=True, text=True)
            try:
                dur = int(float(r.stdout.strip()))
            except Exception:
                pass
        out.append(f"#EXTINF:{dur},{title}")
        out.append(str(p.resolve()))
    m3u.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("听单 ->", m3u.name)


async def main():
    print("=== 合成浓缩口播 ===")
    await tts_chunks()
    print("=== 剪辑老师原声精华 ===")
    teacher_highlights()
    print("=== 完整拼接 12 次课＋复习课 ===")
    concat_full_lectures()
    print("=== 生成播放列表 ===")
    write_m3u()
    shutil.rmtree(TMP, ignore_errors=True)
    print("完成。")


if __name__ == "__main__":
    asyncio.run(main())
