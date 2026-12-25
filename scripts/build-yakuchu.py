#!/usr/bin/env python3
"""组装《日译中全句心路》：把 _yaku/*.txt 的「切块＋心路」与日文原句/译文合并，
   再嵌入 _yaku/_skeleton.md 的 {{BLOCK:xxx}} 标记，输出 考试/第二部_日译中全句心路.md
"""
import json, re, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
EX = ROOT / "考试"
YAKU = EX / "_yaku"

# 替换 _jpsents.json 中被 gloss 污染、需人工校正的句子
OVERRIDE = {
    ("L01-R1", 10): "進学する大学を決めたり、大学を卒業して次の段階に進んだりするようなときは、自分でも気づく分岐点ですが、今現在においても何をするか、どこに行くかなどいろいろな可能性があり、私たちは常に分岐点に立っているのです。",
    ("L01-R1", 17): "それぞれの分岐点において別の道を選択していたら、今日の私はないのです。",
    ("L01-R2", 11): "そして、予想より自由時間が多く、閲覧室で読書したり、インターネットカフェで過ごしたりしております。",
    ("L01-R3", 27): "ぼくは将来、貿易関係の会社に就職したいので、いつか中国の大学に留学できたらと思っています。",
    ("L01-R3", 28): "今日メールを送ったのは、日本語を勉強している中国の大学生と、友達になりたいと思ったからです。",
    ("L01-R3", 31): "メル友になれたらとてもうれしいです。",
    ("L02-R1", 0): "私たち人間が衣服を身に着けるのは、もともと暑さ、寒さを防いだり、けがや人目から身を守ったりするためでした。",
    ("L02-R1", 16): "色を上手に利用して、私たちの暮らしをいっそう楽しく、豊かなものにしていきたいものです。",
    ("L02-R2", 8): "この働きをうまく利用すれば、狭い部屋を実際より広く見せるということもできるので、建築設計家などは、色の組み合わせ方にいろいろと工夫を凝らしています。",
    ("L02-R3", 11): "色を標識に使うとすれば、その色がどのような意味を示すのかが、誰にでも理解できるものでなければなりません。",
    ("L02-R3", 15): "逆にいえば、色は、私たちの心を左右する働きがあるということになります。",
    ("L02-R3", 17): "例えば、赤を見ると気持ちがいらだったり、危険を感じたりします。",
    ("L02-R3", 18): "緑を見れば、反対に気持ちが落ち着き、安らぎを覚えます。",
    ("L03-R1", 10): "私はとても美しいと思うが、両ひざをそろえて座る習慣の日本女性は、イヤな顔をするだろうし、韓国女性は正座がいいとは思うまい。",
    ("L03-R1", 11): "日本などアジアの多くでは、道路の上でしゃがんだりするが、欧米人は犬の排便の姿を思うらしく、イヤな顔をするようだ。",
    ("L03-R1", 13): "回教の国ぐにの人に豚肉やお酒をすすめたり、左手で握手をしたり、物を渡したりすれば、イヤな顔をされる。",
    ("L03-R1", 19): "中まで着て入れば、イヤな顔をされる。",
    ("L03-R1", 20): "知っていればすむことなのに、知らないために嫌われたり、憎まれてはかなわない。",
    ("L03-R1", 22): "また、いつの日か、「世界中の習慣とマナー」も、マンガでかきたいと思っている。",
    ("L03-R2", 27): "そして、人目を引いたり、人目に立ったり、人目についたりすることは、",
    ("L03-R2", 32): "人目にあまる振る舞いが横行する世の中も、もう少し何とかしたいと思う。",
}

EXTRA = {
    "L99": {
        "title": "课外段（五-6 已考段 · 同类文章）",
        "jp": [
            "都会の電車の中では、多くの人が本や携帯電話で時間を過ごしている。",
            "読書をする人、音楽を聴く人、居眠りをする人など、過ごし方はさまざまだ。",
            "私は電車の中で本を読むと、目的地に着くまでに一冊の本を読み終えることもある。",
            "ただ、混んだ電車では集中できないので、混雑する時間帯には本を持ち歩かないようにしている。",
        ],
        "cn": [
            "在都市的电车里，很多人都用书或手机打发时间。",
            "有读书的、有听音乐的、有打瞌睡的，方式各种各样。",
            "我在电车上看书时，有时到站之前就能读完一整本书。",
            "不过，拥挤的电车里无法集中注意力，所以我有意不在高峰时段带书出门。",
        ],
    }
}


def load_notes(lid):
    p = YAKU / f"{lid}.txt"
    notes = {}
    for raw in p.read_text(encoding="utf-8").splitlines():
        raw = raw.strip()
        if not raw or raw.startswith("#"):
            continue
        parts = [x.strip() for x in raw.split("<<")]
        if len(parts) != 3:
            sys.exit(f"[{lid}] 格式错误: {raw[:50]}")
        notes[int(parts[0])] = (parts[1], parts[2])
    return notes


def clean_cn(s):
    s = re.sub(r"^[①②③④⑤⑥⑦⑧⑨]", "", s.strip())
    s = s.replace('"', "“").replace('"', "”")
    return s


def render_block(lid, jp, cn, chapter_label):
    notes = load_notes(lid)
    if len(notes) != len(jp):
        sys.exit(f"[{lid}] 注释条数 {len(notes)} != 句子数 {len(jp)}")
    out = []
    warn = []
    for i, (j, c) in enumerate(zip(jp, cn)):
        j = OVERRIDE.get((lid, i), j)
        if "｜" in j or "→" in j:
            warn.append(i)
        ch, th = notes[i]
        out.append(f"**S{i + 1}**　（{chapter_label}第 {i + 1} 句）\n")
        out.append(f"> {j}\n")
        out.append(f"- **切块**：{ch}")
        out.append(f"- **心路**：{th}")
        out.append(f"- **译文**：{clean_cn(c)}\n")
    return "\n".join(out), warn


def main():
    data = json.loads((EX / "_jpsents.json").read_text(encoding="utf-8"))
    skel = (YAKU / "_skeleton.md").read_text(encoding="utf-8")
    labels = {
        "L01-R1": "1-1 ", "L01-R2": "1-2 ", "L01-R3": "1-3 ",
        "L02-R1": "2-1 ", "L02-R2": "2-2 ", "L02-R3": "2-3 ",
        "L03-R1": "3-1 ", "L03-R2": "3-2 ", "L99": "课外段 ",
    }
    total = 0
    problems = []
    def repl(m):
        nonlocal total
        lid = m.group(1)
        if lid in EXTRA:
            jp, cn = EXTRA[lid]["jp"], EXTRA[lid]["cn"]
        else:
            jp, cn = data[lid]["jp"], data[lid]["cns"]
        block, warn = render_block(lid, jp, cn, labels[lid])
        if warn:
            problems.append((lid, warn))
        total += len(jp)
        return block

    doc = re.sub(r"\{\{BLOCK:([A-Za-z0-9\-]+)\}\}", repl, skel)
    out = EX / "第二部_日译中全句心路.md"
    out.write_text(doc, encoding="utf-8")
    print("句子总数:", total, "->", out)
    if problems:
        print("!! 仍有 gloss 残留:", problems)
    else:
        print("全部日文原句干净 ✓")


if __name__ == "__main__":
    main()
