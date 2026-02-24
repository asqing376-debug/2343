#!/bin/bash
# 推送到 GitHub：在已安装 git 的环境（本机或远程）运行
# 使用前：1) 在 GitHub 新建仓库（不要勾选 README） 2) 把下面的 YOUR_GITHUB_REPO_URL 改成你的仓库地址

set -e
cd "$(dirname "$0")"

GITHUB_URL="${1:-YOUR_GITHUB_REPO_URL}"

if [ "$GITHUB_URL" = "YOUR_GITHUB_REPO_URL" ]; then
  echo "请先设置 GitHub 仓库地址："
  echo "  ./push-to-github.sh https://github.com/你的用户名/仓库名.git"
  echo "或在脚本内把 YOUR_GITHUB_REPO_URL 改成你的仓库地址"
  exit 1
fi

if [ ! -d .git ]; then
  git init
fi

git add .
git status

if git diff --cached --quiet 2>/dev/null && [ -n "$(git rev-parse HEAD 2>/dev/null)" ]; then
  echo "没有新的改动需要提交，当前分支已是最新。"
else
  git commit -m "sync: telegram bot for e-hentai gallery archive and channel push" || true
fi

if ! git remote get-url origin 2>/dev/null; then
  git remote add origin "$GITHUB_URL"
fi

# 推送 main，若默认是 master 则改下面为 master
branch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "main")
git branch -M main 2>/dev/null || true
git push -u origin main
echo "推送完成。"
