# Game Video Auto-Publisher (5-Platform Isolated Playwright Skill)

面向游戏资讯、攻略、宣发与多平台分发创作者的本地多平台自动发布 Skill，支持 **抖音 / B 站 / 快手 / 微信视频号 / 小红书** 五平台统一调度。

## 核心特性

1. **物理隔离多账号体系**：基于本地 Playwright + 系统原生 Chrome（`channel="chrome"`），每个账号独占独立 `user_data_dir`，互不串号、不导出或外传 Cookie。
2. **强制水下政策与红线访谈（Phase 0）**：首次使用或更换游戏/活动期前，AI 必须先向你核对激励政策（必带话题、游戏小手柄全称、分发时限、锁定期、禁忌红线），防止漏带标签或游戏组件导致不结算。
3. **双/单比例自定义封面强校验**：支持抖音 `4:3+3:4`、B 站 `4:3+16:9`、快手/视频号/小红书 `3:4` 自定义封面；未确认挂上封面或游戏手柄时拒绝发布。
4. **笔记本高分屏缩放免疫**：浏览器上下文强制锁定 `viewport=1440×900` 与 `device_scale_factor=1`，避免 Windows `125%/150%/200%` 系统缩放导致 Shadow DOM 坐标偏移。
5. **草稿优先安全闸门**：默认 `--mode draft` 存草稿 + 全流程截屏留痕；仅在你当次明确授权并传入 `--mode publish --confirm-publish` 时才执行正式发布。

## 快速开始

### 1. 安装依赖
```powershell
pip install -r requirements.txt
```
> 需本机已安装 Google Chrome。

### 2. 配置账号（不提交仓库）
复制 `config/accounts.example.json` 为 `config/accounts.json`，填入你的账号标识与本地 `profiles/<account>` 目录。

### 3. 首次独立扫码登录
```powershell
python -X utf8 scripts/login_account.py --account demo_account_1 --auto-wait
```
Windows 用户也可生成双击扫码脚本（内置 GBK + CRLF 编码兼容中文路径）：
```powershell
python -X utf8 scripts/login_account.py --account demo_account_1 --generate-cmd launch_login.cmd
```
登录完成后关闭 Chrome 窗口即可，之后可通过 `--check-only` 巡检登录态。

### 4. 将本文件夹装入你的 AI Agent Skill 目录
把整个 `game-video-autopublisher-public` 文件夹放到你的 Agent 全局或项目 `skills/` 目录下，让 AI 读取 `SKILL.md` 即可开始使用。

### 5. 一句话反馈与迭代
使用过程中遇到平台改版、报错或希望增加新功能，只需对你的 AI 说：
> **「帮我生成一份这个自动发布 Skill 的优化反馈」**

AI 会按 `references/feedback-guide.md` 自动脱敏并整理好结构化反馈，直接发回给作者即可快速优化升级。

> **免责与合规提示**：各平台规则与游戏生态激励政策随时可能调整，创作者须自行核对当期活动要求并在正式发布前确认截屏；本工具仅在本地运行，不对任何平台的审核结果或结算判定作担保。
