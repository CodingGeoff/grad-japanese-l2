#!/usr/bin/env bash
# rebuild-docs.sh —— 一条命令重建本站全部页面，并补上手机适配。
#
# 为什么需要它：页面是脚本生成的，重跑生成器会把 mobile_fix 注入的样式覆盖掉。
# 所以顺序必须是 生成 → 注入手机适配。漏了第二步，手机上又会开始左右滑。
#
# 用法：
#   bash scripts/rebuild-docs.sh              # 全部重建
#   bash scripts/rebuild-docs.sh lessons      # 只重建 lessons 相关
set -euo pipefail
cd "$(dirname "$0")/.."

only="${1:-all}"
run () {  # $1=名字 $2=命令
  if [ "$only" = "all" ] || [ "$only" = "$1" ]; then
    printf '▶ %-10s ' "$1"
    if eval "$2" >/tmp/build_$1.log 2>&1; then
      tail -1 /tmp/build_$1.log | cut -c1-110
    else
      echo "❌ 失败，见 /tmp/build_$1.log"; tail -5 /tmp/build_$1.log; exit 1
    fi
  fi
}

run final    'python3 scripts/build-final-page.py'
run lessons  'python3 scripts/build-lessons-page.py'
run kaochang 'python3 scripts/build-kaochang-page.py'
run grammar  'python3 scripts/build-grammar-page.py'
run yakuchu  'python3 scripts/build-yakuchu-page.py'

# 音频片段（考点 ▶ 播放用的 55 秒小片段；已存在则跳过，--force 可重切）
if [ ! -f docs/audio/clips/index.json ] || [ "${FORCE_CLIPS:-0}" = "1" ]; then
  run clips 'python3 scripts/clip_audio.py'
fi

# 满分译文数据（考点标注 / 课文全文 的「点句子看译文」用）
echo -n '▶ fullmark '
python3 scripts/build-fullmark-translations.py | tail -1

# 最后一步：手机适配（幂等，可重复跑）
echo -n '▶ mobile   '
python3 scripts/mobile_fix.py docs/index.html docs/final.html docs/lessons.html \
        docs/kaochang.html docs/grammar.html docs/yakuchu.html | tail -6

# 倒数第二步：挂上「🔧 高级 · 诊断与一键修复」（版本号取自 docs/repair.js）
echo -n '▶ repair   '
python3 scripts/inject_repair.py | tail -8

echo
echo "完成。本地预览： python3 -m http.server -d docs 8080"
echo "上线：        git add -A && git commit -m 'rebuild docs' && git push"
