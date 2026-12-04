#!/usr/bin/env bash
#
# build-site.sh — 把《日语泛读教程1》読書ビューア组装成可直接发布的静态站点
#
#   用法:  bash scripts/build-site.sh [输出目录]
#   默认:  ./site
#
# 设计要点:
#   1. 不在 Git 里复制一份 1MB 的 HTML —— 每次构建时从 textbooks/ 现取，源文件只有一份。
#   2. 发布名改成 ASCII 的 index.html —— 原文件名是日文，直接用会让 URL 变成
#      一长串百分号编码（%E6%97%A5%E6%9C%AC...），既难分享也容易在 Windows/某些
#      CDN 上出问题。
#   3. Netlify 与 GitHub Actions 共用这一个脚本，保证两条部署路径产物完全一致。
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BOOK_DIR="$ROOT/textbooks/日语泛读教程1"
SRC_HTML="$BOOK_DIR/日语泛读教程1_読書ビューア.html"
SRC_PDF="$BOOK_DIR/日语泛读教程1_読書ビューア.pdf"
STATIC_DIR="$ROOT/site-static"
OUT="${1:-$ROOT/site}"

if [[ ! -f "$SRC_HTML" ]]; then
  echo "✗ 找不到源 HTML: $SRC_HTML" >&2
  exit 1
fi

rm -rf "$OUT"
mkdir -p "$OUT"

# --- 主页面 ---
cp "$SRC_HTML" "$OUT/index.html"
echo "✓ index.html   ($(du -h "$OUT/index.html" | cut -f1))"

# --- 可选：同时发布 PDF 离线打印稿（3.6MB）---
# 需要的话取消下一行注释，站点上就会有 /reader.pdf
# [[ -f "$SRC_PDF" ]] && cp "$SRC_PDF" "$OUT/reader.pdf" && echo "✓ reader.pdf   ($(du -h "$OUT/reader.pdf" | cut -f1))"

# --- 附加静态文件: robots.txt / _headers / .nojekyll / 404.html ... ---
if [[ -d "$STATIC_DIR" ]]; then
  cp -R "$STATIC_DIR/." "$OUT/"
  echo "✓ site-static/ → 已合并"
fi

echo ""
echo "站点已生成: $OUT"
echo "本地预览:   (cd $OUT && python3 -m http.server 8080)"
