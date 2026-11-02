#!/bin/bash
# 日语泛读教程1 全一册合订脚本
# 生成一个单一 md 文件：日语泛读教程1_全一册_合訂版.md
# - 按课排序（第1课→第2课…）
# - 每课内顺序：主解説 → 课文原文 → 逐句语法精讲（按文件名排序）
# - 幂等覆盖：每次运行重新生成，绝不重复追加
# - 增量友好：发现新的课（第7课等）或新文件会自动纳入，
#   只要按 日语泛读教程1_第N课_完整解析/ 目录规范放置即可
#
set -e
ROOT="/home/user"
OUT_DIR="$ROOT/日语泛读教程1_全課合併"
OUT="$OUT_DIR/日语泛读教程1_全一册_合訂版.md"
mkdir -p "$OUT_DIR"

# 发现现有所有课目录（第N课）
LESSONS=()
for d in "$ROOT"/日语泛读教程1_第*课_完整解析; do
  [ -d "$d" ] || continue
  # 提取课号
  num=$(basename "$d" | sed -n 's/^日语泛读教程1_第\([0-9]*\)课_完整解析$/\1/p')
  [ -n "$num" ] && LESSONS+=("$num:$d")
done
# 按数字排序
IFS=$'\n' SORTED=($(sort -t: -k1 -n <<<"${LESSONS[*]}")); unset IFS

{
  echo "# 日语泛读教程1（第1—6課準拠・随時増補）全一册合訂版"
  echo ""
  echo "> 本文档由 \`build_all_in_one.sh\` 脚本**幂等生成**：每次运行都会从头重建，不会重复追加内容。"
  echo "> 新增第7课、第8课…或修改任何课文/语法文档后，重新运行本脚本即可自动纳入。"
  echo ""
  echo "## 総目次"
  echo ""
  for entry in "${SORTED[@]}"; do
    LNUM="${entry%%:*}"
    LDIR="${entry#*:}"
    # 找主解説
    MAIN=$(find "$LDIR" -maxdepth 1 -name "*完全解析.md" | head -1)
    if [ -n "$MAIN" ]; then
      TITLE=$(head -1 "$MAIN" | sed 's/^#\s*//')
      echo "- [第${LNUM}课：${TITLE}](#第${LNUM}课)"
    else
      echo "- [第${LNUM}课](#第${LNUM}课)"
    fi
  done
  echo ""
  echo "---"
  echo ""

  for entry in "${SORTED[@]}"; do
    LNUM="${entry%%:*}"
    LDIR="${entry#*:}"
    MAIN=$(find "$LDIR" -maxdepth 1 -name "*完全解析.md" | head -1)
    ORIG=$(find "$LDIR" -maxdepth 1 -name "*课文原文.md" | head -1)
    DEEP_DIR="$LDIR/课文逐句语法精讲"

    echo "<a id=\"第${LNUM}课\"></a>"
    echo "# 第 ${LNUM} 课"
    echo ""

    # 列出包含文档
    echo "**本文档包含以下源文件：**"
    [ -n "$MAIN" ] && echo "1. 主解説：\`$(basename "$MAIN")\`"
    [ -n "$ORIG" ] && echo "2. 课文原文：\`$(basename "$ORIG")\`"
    if [ -d "$DEEP_DIR" ]; then
      COUNT=0
      for f in "$DEEP_DIR"/*.md; do
        [ -e "$f" ] || continue
        COUNT=$((COUNT+1))
      done
      if [ "$COUNT" -gt 0 ]; then
        echo "3. 逐句语法精讲（${COUNT}ファイル）："
        for f in "$DEEP_DIR"/*.md; do
          [ -e "$f" ] && echo "   - 课文逐句语法精讲/$(basename "$f")"
        done
      fi
    fi
    echo ""
    echo "---"
    echo ""

    if [ -n "$MAIN" ]; then
      echo "## 一、主解説"
      echo ""
      cat "$MAIN"
      echo ""
      echo "---"
      echo ""
    fi

    if [ -n "$ORIG" ]; then
      echo "## 二、课文原文（純日文）"
      echo ""
      cat "$ORIG"
      echo ""
      echo "---"
      echo ""
    fi

    if [ -d "$DEEP_DIR" ]; then
      FIRST=1
      for f in "$DEEP_DIR"/*.md; do
        [ -e "$f" ] || continue
        if [ "$FIRST" = "1" ]; then
          echo "## 三、逐句語法精講"
          echo ""
          FIRST=0
        fi
        BN=$(basename "$f" .md)
        echo "### ・${BN}"
        echo ""
        cat "$f"
        echo ""
        echo "---"
        echo ""
      done
    fi
    echo "<div style=\"page-break-after: always;\"></div>"
    echo ""
  done

  echo ""
  echo "---"
  echo ""
  echo "_合訂生成时间：$(date '+%Y-%m-%d %H:%M:%S')（運行 \`build_all_in_one.sh\` 可再生成）_"
} > "$OUT"

echo "✔ 全一册合訂版已生成: $OUT"
ls -lh "$OUT"
