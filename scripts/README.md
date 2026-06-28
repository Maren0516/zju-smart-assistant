# 推送到 GitHub

本目录提供两个 PowerShell 脚本,任选其一。

## 方式 A:`push_to_github.ps1`(需要手动创建空 repo)

适合**已经在 GitHub 网页上创建好了空仓库**的情况。

### 步骤

1. **GitHub 网页创建空仓库**
   - 打开 https://github.com/new
   - Repository name: `zju-smart-assistant`
   - **不要勾选** Add a README / Add .gitignore / Choose a license
   - 点击 Create repository

2. **生成 Personal Access Token**
   - 打开 https://github.com/settings/tokens/new
   - Note: `zju-push`
   - Expiration: 选个合适的(7/30/90 days)
   - Scopes: 勾选 `repo`
   - 点击 Generate token
   - **复制 token**(只显示一次!)

3. **运行脚本**
   ```powershell
   cd d:\workspace\zju_react
   .\scripts\push_to_github.ps1
   # 按提示输入 GitHub 用户名、仓库名、PAT
   ```

   或环境变量预设:
   ```powershell
   $env:ZJU_GH_USER = "yourname"
   $env:ZJU_GH_REPO = "zju-smart-assistant"
   $env:ZJU_GH_TOKEN = "ghp_xxxxxxxxx"
   .\scripts\push_to_github.ps1
   ```

---

## 方式 B:`create_repo_via_gh.ps1`(全自动)

适合**还没在 GitHub 上创建仓库**,且愿意用 `gh` CLI 登录。

### 步骤

1. **登录 gh CLI**
   ```powershell
   gh auth login
   # 选 GitHub.com → HTTPS → 选 Login with a web browser → 复制一次性 code 去浏览器授权
   ```

2. **创建仓库并推送**
   ```powershell
   cd d:\workspace\zju_react
   .\scripts\create_repo_via_gh.ps1
   ```

---

## 推送完成后

- 仓库地址: `https://github.com/<你的用户名>/<仓库名>`
- 默认分支: `main`
- 初始 commit: `a22ca54 Initial commit: ZJU Smart Assistant v1.0`(86 files)

## 安全

- PAT 只用于这一次推送,脚本里 `Remove-Item Env:ZJU_GH_TOKEN` 会自动清掉
- 不要把 PAT commit 到代码里
- `.env` / `*.pem` / `*.key` 已在 `.gitignore` 中,不会被推送
