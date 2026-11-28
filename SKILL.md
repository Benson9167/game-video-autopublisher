---
name: game-video-autopublisher
description: >-
  Local 5-platform auto-publisher Skill for game creators (Douyin, Bilibili, Kuaishou,
  WeChat Channels, Xiaohongshu) using isolated native Chrome profiles via Playwright.
  Enforces a mandatory pre-flight policy/handle/cover interview before generating jobs,
  verifies custom covers and Douyin game handles, locks device_scale_factor=1 against
  high-DPI scaling drift, gates publishing behind explicit authorization, and provides a
  one-sentence sanitized feedback generator.
---

# Game Video Auto-Publisher (`game-video-autopublisher`)

一套面向游戏宣发、攻略、资讯创作者的 **5 平台本地全自动发布 Skill**（抖音 / B 站 / 快手 / 微信视频号 / 小红书）。

---

## Phase 0：强制前置访谈门禁（首次配置或切换游戏/活动前严禁跳过）

游戏生态与商业激励政策通常严格规定**必带话题、游戏手柄/下载组件、分发时限与禁删期**，漏填一项即可能导致**整条甚至整期不予结算**。在创建 `publish_job.json` 或执行首次上传前，AI **必须逐项向用户确认以下信息**（不可自行猜测或替用户编造）：

### 1. 水下政策与结算红线收集
先询问用户：**「你本次发布是否有官方/机构的生态激励政策或水下要求（截图、文档、群公告等）？」**
- **若有文档/截图**：要求用户发来完整内容，AI 逐字通读并列出「核对清单」让用户二次确认。
- **若无文档或口头约定**：必须引导用户**清晰口述并逐项确定**以下内容：
  1. **各平台必带话题**：抖音、快手、微信视频号、小红书各自必须携带的话题标签；B 站「参与话题」主话题与标签；近期是否有**节点强配合任务**的额外指定话题。
  2. **游戏手柄 / 推广组件（极其关键，因游戏而异）**：
     - 抖音是否需要挂载「游戏手柄」？若需要，**具体搜索关键词（`game_keyword`）和下拉列表中要选中的精确游戏全称（`expected_game_title`）是什么？**（严禁替用户猜游戏名。）
     - 快手是否需要挂「游戏合伙人」小手柄？若当期活动强制要求手机 App 内「作者服务 → 游戏合伙人」任务入口，需明确是跳过网页快手改由手机补发，还是仅用网页端自动话题发布。
  3. **时限与留存红线**：主平台发后几小时内必须全分发（如 72 小时）？作品多长时间内禁止删除/隐藏（如 6 个月）？是否需按周提报数据截图？是否有账号垂类占比或单条时长/播放量门槛？
  4. **内容禁忌**：明确告知并核对是否禁负面吐槽、禁拆包解包、禁搬运同质化、禁第三方水印。

### 2. 封面比例与文案偏好确认
- **封面准备情况**：用户提供哪些比例的封面（`16:9`、`4:3`、`3:4`、`9:16`），分别放在哪个路径、如何命名？强约定：**如所需封面未能成功挂上，脚本直接报错中止，绝不带着视频首帧裸发。**
- **简介与标题写法**：问清用户偏好「简介只写精简标题 + 必带话题」，还是需要另写长段导语；提醒各平台标题长度上限（抖音 `≤30` 字、小红书 `≤20` 字、视频号短标题 `6–16` 字、B 站 `≤80` 字）。
- **B 站分区与视频号原创弹窗**：问清 B 站目标分区（如 `游戏`）与创作声明；问清微信视频号遇到「声明原创的视频有机会获得广告分成」二次弹窗时，默认选 **`直接发表`** 还是 **`声明原创`**。

### 3. 模型能力、底层原理与高分屏缩放告知（务必对用户说清楚）
开始执行前，用简明的话向用户同步以下运行前提：
1. **底层原理**：脚本通过本机 Python + Playwright 启动系统原生 Chrome（`channel="chrome"`），每个账号独占独立 `user_data_dir` 目录持久化登录态，**不读取、不导出、不上传任何 Cookie 或密码**。因此**同一账号在自动化运行期间不能在另一个窗口重复占用同一个 Profile 目录**，多平台也必须在同一会话内串行执行。
2. **模型能力建议（多模态 / 全模态强烈优先）**：
   - 脚本每一步都会在 `publish_logs/` 保存全页截屏（封面弹窗、话题变蓝、抖音同行小手柄、最终提交页）。
   - **强烈建议在具备图像识别能力的多模态 / 全模态模型下运行本 Skill**，由 AI 亲眼核验每一张截屏确认无遮挡、无报错后再点发布；
   - 若当前使用的是**纯文本模型**，脚本仍可执行，但 AI **必须明确告知用户自己看不见截图**，并要求用户在草稿阶段或发布前**亲自打开 `publish_logs/*.png` 核对封面与小手柄**后再授权正式发布。
3. **笔记本高分屏缩放兼容**：
   - 很多笔记本电脑默认开启 `125%` / `150%` / `200%` 系统缩放；本 Skill 已在 `browser_profile.py` 内强制锁定 `viewport=1440×900` 与 `device_scale_factor=1`，防止小红书闭合 Shadow DOM 或视频号弹窗的坐标点击受系统缩放影响漂移（详见 [references/platform-quirks-and-dpi.md](./references/platform-quirks-and-dpi.md)）。

---

## Phase 1：标准执行流程（Dry-Run → 草稿验图 → 授权发布）

### 1. 注册账号与独立扫码
```powershell
# 生成 Windows 兼容的 GBK+CRLF 扫码快捷脚本（推荐）
python -X utf8 scripts/login_account.py --account demo_account_1 --generate-cmd launch_login.cmd

# 或由脚本直接拉起独立 Chrome 并等待扫码
python -X utf8 scripts/login_account.py --account demo_account_1 --auto-wait

# 巡检 5 平台登录态
python -X utf8 scripts/login_account.py --account demo_account_1 --check-only
```

### 2. 任务单预检（Dry-Run，不启动浏览器）
参考 [examples/publish_job.example.json](./examples/publish_job.example.json) 生成 `publish_job.json` 后先跑：
```powershell
python -X utf8 scripts/publish_all.py path/to/publish_job.json --dry-run
```

### 3. 存草稿并核对截图（安全默认模式）
```powershell
python -X utf8 scripts/publish_all.py path/to/publish_job.json --mode draft --game-handle on
```
> **关键陷阱提示**：抖音点击「暂存离开」后再「继续编辑」会清空已选的「游戏手柄」。因此草稿模式仅用于核对表单与样式；**正式发布时务必保持 `reuse_existing_draft: false`**，由脚本新建投稿并重新强校验挂载游戏手柄。

### 4. 获当次明确授权后正式发布
仅当用户明确确认发布当前条视频时，才允许传入 `--mode publish --confirm-publish`：
```powershell
python -X utf8 scripts/publish_all.py path/to/publish_job.json --mode publish --confirm-publish --game-handle on
```
批量多条发布必须使用随机分钟级错峰脚本，禁止连续无间隔推送：
```powershell
python -X utf8 scripts/stagger_publish.py --batch-file examples/batch_jobs.example.json --min-delay 180 --max-delay 600 --mode publish --confirm-publish
```

---

## Phase 2：一句话生成优化反馈（反馈回流出口）

当用户在使用中遇到任何问题、平台改版失效或想提新需求时，只要对 AI 说一句：
> **「帮我生成一份这个自动发布 Skill 的优化反馈」**

AI 必须立即读取 [references/feedback-guide.md](./references/feedback-guide.md)，提取本次运行的环境（模型是否多模态、系统与缩放比例）、失败平台、报错片段、截屏观察结果与脱敏后的改进建议，**严格去除所有个人目录、账号昵称、Cookie 与隐私信息**后，输出一段可直接复制发回给作者的 Markdown 反馈块。
