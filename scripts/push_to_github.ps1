# ============================================================
# push_to_github.ps1
# 一键推送本地仓库到 GitHub
#
# 用法:
#   1. 在 GitHub 创建空仓库(不勾选 README/.gitignore/license)
#   2. 在 https://github.com/settings/tokens 生成 PAT (repo 权限)
#   3. 运行本脚本,按提示输入用户名/repo/PAT
#
# 或环境变量预填:
#   $env:ZJU_GH_USER="username"
#   $env:ZJU_GH_REPO="repo-name"
#   $env:ZJU_GH_TOKEN="ghp_xxxxxxxxxxxx"
#   .\push_to_github.ps1
# ============================================================

$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot\..

# ---------- 读取参数 ----------
$user = $env:ZJU_GH_USER
$repo = $env:ZJU_GH_REPO
$token = $env:ZJU_GH_TOKEN

if (-not $user) { $user = Read-Host "GitHub 用户名" }
if (-not $repo) { $repo = Read-Host "仓库名(不含用户名)" }
if (-not $token) {
    Write-Host "需要一个 Personal Access Token (classic 或 fine-grained 都可以)" -ForegroundColor Yellow
    Write-Host "创建: https://github.com/settings/tokens/new?scopes=repo" -ForegroundColor Yellow
    $token = Read-Host "请粘贴 PAT" -AsSecureString
    $token = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
        [Runtime.InteropServices.Marshal]::SecureStringToBSTR($token))
}

Write-Host ""
Write-Host "[1/4] 配置 git 用户..." -ForegroundColor Cyan
& git config --global user.email "$user@users.noreply.github.com"
& git config --global user.name  $user

Write-Host "[2/4] 检查远程..." -ForegroundColor Cyan
$remoteUrl = "https://$($token)@github.com/$user/$repo.git"
$existing = & git remote get-url origin 2>$null
if ($LASTEXITCODE -eq 0) {
    & git remote set-url origin $remoteUrl
} else {
    & git remote add origin $remoteUrl
}
Write-Host "  remote origin = $($remoteUrl.Substring(0, 50))..." -ForegroundColor Gray

Write-Host "[3/4] 推送 main ..." -ForegroundColor Cyan
& git push -u origin main
if ($LASTEXITCODE -ne 0) {
    Write-Host "推送失败,尝试 main 分支不存在,可能是 GitHub 默认分支叫 master..." -ForegroundColor Yellow
    & git push -u origin master
}

Write-Host "[4/4] 完成!" -ForegroundColor Green
Write-Host "  仓库地址: https://github.com/$user/$repo" -ForegroundColor Cyan
Write-Host "  本地仓库:" -ForegroundColor Cyan
& git log --oneline | Select-Object -First 3 | ForEach-Object { Write-Host "    $_" }

# 清空敏感变量
Remove-Item Env:ZJU_GH_TOKEN -ErrorAction SilentlyContinue
