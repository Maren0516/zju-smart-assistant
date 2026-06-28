# ============================================================
# create_repo_via_gh.ps1
# 用 gh CLI 自动创建 GitHub 仓库 + 推送
#
# 前提: 已运行 `gh auth login --with-token` 或环境变量 GH_TOKEN 已设
# ============================================================

$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot\..

$user = $env:ZJU_GH_USER
$repo = $env:ZJU_GH_REPO

if (-not $user) { $user = Read-Host "GitHub 用户名" }
if (-not $repo) { $repo = Read-Host "新仓库名(英文短横线分隔)" }

Write-Host "[1/3] 用 gh 创建仓库 (private)..." -ForegroundColor Cyan
& gh repo create "$user/$repo" --private --source=. --description "ZJU Smart Assistant - 7 阶段全栈实现: SSO + LLM 网关 + Skill/Tool + RAG + ReAct + 监控" 2>&1 | Out-String

Write-Host "[2/3] 添加远程..." -ForegroundColor Cyan
$remoteUrl = (gh repo view "$user/$repo" --json url -q ".url").Replace('https://', 'https://x-access-token:' + $env:GH_TOKEN + '@')
& git remote remove origin 2>$null
& git remote add origin $remoteUrl

Write-Host "[3/3] 推送..." -ForegroundColor Cyan
& git push -u origin main

Write-Host "完成: https://github.com/$user/$repo" -ForegroundColor Green
