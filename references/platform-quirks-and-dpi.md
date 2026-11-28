# 5 平台底层机制、多模态验图与高分屏缩放指南

## 1. 为什么强烈建议配合多模态（全模态）模型使用
本 Skill 虽支持纯文本模型调用脚本执行，但**浏览器自动化最怕静默失效**（例如：封面未实际替换仍是第一帧、话题未转蓝、抖音游戏手柄误点成普通文本、二次确认弹窗挡住未提交）。
- **多模态 / 全模态模型**：可在每步结束后直接查看 `publish_logs/*.png`，靠视觉一眼确认封面、蓝标话题、手柄同行、最终「发布成功」页面。
- **纯文本模型兜底规范**：如果你正在用纯文本模型运行本 Skill，AI 必须在汇报草稿或发布前，明确提醒你手动打开以下截屏确认无误后再放行：
  - 抖音：`douyin_topics_verify.png`、`douyin_handle_attached.png`、`douyin_published.png`
  - B 站：`bilibili_cover_modal.png`、`bilibili_ready.png`、`bilibili_published.png`
  - 快手：`ks_ready.png`、`ks_published.png`
  - 视频号：`wx_ready.png`、`wx_published.png`
  - 小红书：`xhs_ready.png`、`xhs_published.png`

## 2. 笔记本高分屏缩放（DPI）兼容原理
Windows 笔记本常见 `125%` / `150%` / `200%` 系统缩放。若直接按宿主桌面缩放渲染页面，部分基于物理/CSS 坐标的点击（如小红书闭合 Shadow DOM 发布按钮 `<xhs-publish-btn>`）可能发生偏移。
- 本 Skill 在 `scripts/browser_profile.py` 启动 Chrome 时已显式锁定：
  - `viewport={"width": 1440, "height": 900}`
  - `device_scale_factor=1`
- 如遇到极少数系统策略或显卡驱动仍导致窗口尺寸异常，可临时在运行命令前查看 `xhs_ready.png` 确认画布分辨率是否为 `1440×900`。

## 3. 各平台已知关键技术细节
- **抖音**：`summon.bytedance.com` 为跨域游戏选择弹窗，必须通过本机原生 Chrome 穿透；草稿重开会清空已选游戏手柄，正式发布时务必关闭 `reuse_existing_draft` 重新挂载。
- **B 站**：须待视频显示 `上传完成` 后再打开 `.cover-editor`，依次填入 `4:3 首页推荐` 与 `.inactive` 槽 `16:9 个人空间`，并点击 `div.cover-editor-button :text-is('完成')`。
- **快手**：须点击封面框打开弹窗，切到 **`上传封面`** 标签页后再传图点 `确认`；话题**严格不超过 4 个**；须等右侧 `检测中` 消失后再点 `发布`。
- **微信视频号**：界面在 `<wujie-app>` open Shadow DOM 内；点 `发表` 后会弹「声明原创有机会获得广告分成」确认框，按任务单 `originality_mode` 自动点击 `直接发表` 或 `声明原创`。
- **小红书**：底部操作栏 `<xhs-publish-btn>` 为 closed Shadow DOM，通过 `getBoundingClientRect()` 按 `1440×900` 比例坐标点击发布按钮；标题严格截断至 20 字内。

## 4. Windows .cmd 扫码启动器编码铁律
Windows cmd.exe 解析包含中文路径的 .cmd 时，**必须使用 GBK 编码 + CRLF（\r\n）换行**，且不要写 chcp 65001；使用 UTF-8/LF 会导致双击无反应直接跳过 start。scripts/login_account.py --generate-cmd 已内置按 gbk + \r\n 写入。
