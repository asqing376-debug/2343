# 推送到 GitHub：在已安装 Git 的 Windows 上运行（PowerShell）
# 使用前：1) 在 GitHub 新建仓库（不要勾选 README） 2) 把下面 $GITHUB_URL 改成你的仓库地址

param([string]$GITHUB_URL = "YOUR_GITHUB_REPO_URL")

Set-Location $PSScriptRoot

if ($GITHUB_URL -eq "YOUR_GITHUB_REPO_URL") {
  Write-Host "请先设置 GitHub 仓库地址："
  Write-Host "  .\push-to-github.ps1 -GITHUB_URL https://github.com/你的用户名/仓库名.git"
  Write-Host "或在脚本内把默认值改成你的仓库地址"
  exit 1
}

if (-not (Test-Path .git)) {
  git init
}

git add .
git status

$hasCommit = git rev-parse HEAD 2>$null
$hasChanges = -not (git diff --cached --quiet 2>$null)
if ($hasCommit -and -not $hasChanges) {
  Write-Host "没有新的改动需要提交。"
} else {
  git commit -m "sync: telegram bot for e-hentai gallery archive and channel push"
}

try { git remote get-url origin 2>$null } catch {
  git remote add origin $GITHUB_URL
}

git branch -M main 2>$null
git push -u origin main
Write-Host "推送完成。"
