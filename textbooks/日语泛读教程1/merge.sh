#!/bin/bash
# 日语泛读教程1 幂等合并脚本
# 使用方法：
#   1) 在 /home/user/ 下保持 日语泛读教程1_第N课_完整解析/ 的目录结构
#   2) 新增/修改课文或语法文档后，运行本脚本
#   3) 脚本会重新生成 日语泛读教程1_全課合併/ 下的所有合併md，幂等覆盖，绝不重复追加
#
set -e
ROOT="/home/user"
OUT="$ROOT/日语泛读教程1_全課合併"
mkdir -p "$OUT"

for L in 1 2 3 4 5 6 7 8; do
  LDIR="$ROOT/日语泛读教程1_第${L}课_完整解析"
  [ -d "$LDIR" ] || continue
  MAIN=$(find "$LDIR" -maxdepth 1 -name "*完全解析.md" | head -1)
  ORIG=$(find "$LDIR" -maxdepth 1 -name "*课文原文.md" | head -1)
  DEEP_DIR="$LDIR/课文逐句语法精讲"
  OUT_L="$OUT/第${L}课_合併版.md"
  {
    echo "# 日语泛读教程1 第${L}课 合併版"
    echo ""
    echo "> 本文件由下列源文件自动合并。运行 \`merge.sh\` 即可幂等重建（增量更新不会重复添加）。"
    echo ""
    echo "## 目录（原文档一覧）"
    echo ""
    [ -n "$MAIN" ] && echo "1. **主解説**：\`$(basename "$MAIN")\`"
    [ -n "$ORIG" ] && echo "2. **純原文**：\`$(basename "$ORIG")\`"
    echo "3. **逐句語法精講**："
    for f in "$DEEP_DIR"/*.md; do
      [ -e "$f" ] && echo "   - 课文逐句语法精讲/$(basename "$f")"
    done
    echo ""
    echo "---"
    if [ -n "$MAIN" ]; then
      echo ""; echo "# ▼ 主解説：$(basename "$MAIN") ▼"; echo ""
      cat "$MAIN"
      echo ""; echo "---"
    fi
    if [ -n "$ORIG" ]; then
      echo ""; echo "# ▼ 课文原文（純日文）：$(basename "$ORIG") ▼"; echo ""
      cat "$ORIG"
      echo ""; echo "---"
    fi
    echo ""; echo "# ▼ 逐句語法精講 ▼"
    for f in "$DEEP_DIR"/*.md; do
      [ -e "$f" ] || continue
      echo ""; echo "## ◆ 课文逐句语法精讲/$(basename "$f" .md) ◆"; echo ""
      cat "$f"
      echo ""; echo "---"
    done
  } > "$OUT_L"
  echo "✔ 第${L}课合併版 → $OUT_L"
done

# Grand index
{
  echo "# 日语泛读教程1 全課合併 総目次"
  echo ""
  echo "本目录下文件全部由 \`merge.sh\` 脚本幂等生成——新增课文/修改后重新运行即可覆盖更新，不会出现重复内容。"
  echo ""
  echo "## 各课合併文档"
  echo ""
  for L in 1 2 3 4 5 6 7 8; do
    F="$OUT/第${L}课_合併版.md"
    [ -f "$F" ] && echo "- [第${L}课合併版](./$(basename "$F"))"
  done
} > "$OUT/00_総目次.md"
echo ""
echo "==== 合併完了 ===="
ls -lh "$OUT"
