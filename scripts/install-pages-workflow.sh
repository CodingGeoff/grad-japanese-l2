#!/usr/bin/env bash
#
# install-pages-workflow.sh — 把 GitHub Pages 流水线装到 .github/workflows/
#
#   为什么需要这一步？
#   Arena 的 GitHub App 没有 `workflows` 权限，推不了 .github/workflows/** 下的文件，
#   所以 workflow 先以 deploy/pages-workflow.yml 的形式存在仓库里，由你在本机复制过去。
#   你自己的 git 凭据有完整权限，复制后 push 不会被拒。
#
#   用法: bash scripts/install-pages-workflow.sh
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC="$ROOT/deploy/pages-workflow.yml"
DEST_DIR="$ROOT/.github/workflows"
DEST="$DEST_DIR/pages.yml"

if [[ ! -f "$SRC" ]]; then
  echo "✗ 找不到 $SRC" >&2
  exit 1
fi

mkdir -p "$DEST_DIR"
cp "$SRC" "$DEST"
echo "✓ 已复制到 .github/workflows/pages.yml"

echo ""
echo "接下来（在 main 分支上执行）："
echo "  git add .github/workflows/pages.yml"
echo "  git commit -m \"ci: 启用 GitHub Pages 自动部署\""
echo "  git push"
echo ""
echo "别忘了先去仓库 Settings → Pages 把 Source 设成 GitHub Actions，"
echo "并在 Settings → Actions → General 里把 Workflow permissions 设为"
echo "「Read and write permissions」。详细步骤见 DEPLOY.md「方案 D」。"
