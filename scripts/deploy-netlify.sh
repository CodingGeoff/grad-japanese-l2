#!/usr/bin/env bash
#
# deploy-netlify.sh — 一条命令把読書ビューア发到 Netlify
#
#   用法:
#     bash scripts/deploy-netlify.sh            # 首次会引导你建站点，之后发正式版
#     bash scripts/deploy-netlify.sh --draft    # 发一个临时预览 URL（不影响正式站）
#
#   前置: 本机装了 Node（用来跑 netlify-cli）。脚本会自动帮你装。
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

MODE="--prod"
[[ "${1:-}" == "--draft" ]] && MODE=""

echo "==> 1/3 构建站点"
bash scripts/build-site.sh site

echo ""
echo "==> 2/3 检查 Netlify CLI"
if ! command -v netlify >/dev/null 2>&1; then
  echo "    未检测到 netlify 命令，正在安装 netlify-cli ..."
  if command -v npm >/dev/null 2>&1; then
    npm install -g netlify-cli
  else
    echo "✗ 没找到 npm。请先装 Node.js（https://nodejs.org），或改用 DEPLOY.md 的「方案 A 拖拽上传」" >&2
    exit 1
  fi
fi
netlify --version

echo ""
echo "==> 3/3 部署"
echo "    首次运行会打开浏览器要你登录 Netlify，并问你："
echo "      · Create & configure a new project? / Link an existing project?  → 新建就选前者"
echo "      · Team?                    → 选你的账号"
echo "      · Site name?               → 建议 nihongo-dokusho（可留空让它随机生成）"
echo "    之后再跑这个脚本就会直接复用已链接的站点，不再提问。"
echo ""

if [[ "$MODE" == "--prod" ]]; then
  netlify deploy --prod --dir=site
else
  netlify deploy --dir=site
fi

echo ""
echo "✓ 完成。上面输出里的 URL 就是你的站点地址。"
echo "  提醒：robots.txt 与 X-Robots-Tag 已设为禁止收录，但拿到链接的人仍能打开。"
echo "        要真正加密码，见 DEPLOY.md「隐私保护」一节。"
