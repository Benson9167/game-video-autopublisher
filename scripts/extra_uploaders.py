r"""
Extra platform uploaders for Xiaohongshu (小红书), WeChat Channels (微信视频号), and Kuaishou (快手).
Used by publish_all.py inside the same AccountBrowserSession.
"""
import json
import os
import re
import time


def _sanitize_channels_short_title(raw_title):
    """WeChat Channels short title: 6-16 chars, only allows 《》""：+?%℃ and space (no '.' or ',')."""
    s = (raw_title or "").strip()
    s = s.replace(",", " ").replace("，", " ").replace("、", " ").replace("·", " ").replace(".", "")
    s = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff《》“”\"：:+?%℃ ]+", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:16]


def _type_topics(page, topics, max_topics=None):
    topic_list = list(topics or [])
    if max_topics is not None:
        topic_list = topic_list[:max_topics]
    for topic in topic_list:
        t = topic if topic.startswith("#") else f"#{topic}"
        page.keyboard.type(t, delay=30)
        time.sleep(1.1)
        sug = page.locator(
            "[class*='topic'] li, [class*='mention'] li, [class*='suggest'] li, .ql-mention-list-item, .ant-select-item-option"
        ).first
        try:
            if sug.count() > 0 and sug.is_visible():
                sug.click(force=True)
                time.sleep(0.4)
            else:
                page.keyboard.type(" ", delay=15)
        except Exception:
            page.keyboard.type(" ", delay=15)


def upload_xiaohongshu(session, video_path, cfg, mode="draft", confirm_publish=False, log_dir="."):
    os.makedirs(log_dir, exist_ok=True)
    page = session.context.new_page()
    cover_path = cfg.get("cover_3x4") or cfg.get("cover_4x3")
    title = cfg.get("title", "")
    desc = cfg.get("desc", "")
    topics = cfg.get("topics", [])

    print(f"[小红书] 正在上传视频：{video_path}", flush=True)
    page.goto("https://creator.xiaohongshu.com/publish/publish", wait_until="domcontentloaded", timeout=30000)
    time.sleep(4)
    page.locator("input[type='file']").first.set_input_files(video_path)

    # Wait for video upload / preview frame extraction to finish before opening cover modal
    t0 = time.time()
    time.sleep(8)
    while time.time() - t0 < 90:
        try:
            body_txt = page.locator("body").inner_text()
            if (
                page.locator("input[placeholder*='填写标题']").count() > 0
                and ("上传中" not in body_txt)
                and ("上传视频" not in body_txt[:120])
            ):
                if page.locator(".default--ai-cover-layout").count() > 0:
                    break
        except Exception:
            pass
        time.sleep(2)
    time.sleep(2)

    for _ in range(3):
        btn = page.locator("button:has-text('我知道了')").first
        if btn.count() > 0 and btn.is_visible():
            btn.click(force=True)
            time.sleep(0.6)

    cover_uploaded = False
    if cover_path and os.path.exists(cover_path):
        try:
            thumb = page.locator(".default--ai-cover-layout").first
            if thumb.count() > 0:
                thumb.scroll_into_view_if_needed()
                thumb.hover(force=True)
                time.sleep(0.8)
            edit_btn = page.get_by_text("编辑封面", exact=False).first
            if edit_btn.count() > 0 and edit_btn.is_visible():
                edit_btn.click(force=True)
            elif thumb.count() > 0:
                thumb.click(force=True)
            time.sleep(2.5)
            page.screenshot(path=os.path.join(log_dir, "xhs_cover_modal_open.png"))

            for tab_txt in ("上传封面", "自定义封面", "本地上传"):
                t = page.get_by_text(tab_txt, exact=False).first
                if t.count() > 0 and t.is_visible():
                    t.click(force=True)
                    time.sleep(1.2)
                    break

            img_inp = page.locator("input[type='file'][accept*='image']").last
            if img_inp.count() > 0:
                img_inp.set_input_files(cover_path)
                time.sleep(3.5)
                page.screenshot(path=os.path.join(log_dir, "xhs_cover_uploaded.png"))
                # Wait for '完成'/'确定'/'保存' button inside modal to become enabled & close .d-modal-mask
                deadline = time.time() + 45
                while time.time() < deadline:
                    mask = page.locator(".d-modal-mask").first
                    if mask.count() == 0 or not mask.is_visible():
                        cover_uploaded = True
                        break
                    for ok_txt in ("完成", "确定", "保存"):
                        ok = page.locator(f".d-modal-mask button:has-text('{ok_txt}'), button:has-text('{ok_txt}')").last
                        if ok.count() > 0 and ok.is_visible():
                            try:
                                disabled = ok.is_disabled() or ("disabled" in (ok.get_attribute("class") or "").lower())
                                if not disabled:
                                    ok.click(timeout=3000)
                                    time.sleep(2.0)
                                    break
                            except Exception:
                                pass
                    time.sleep(1.2)
                mask = page.locator(".d-modal-mask").first
                if mask.count() == 0 or not mask.is_visible():
                    cover_uploaded = True
                    print(f"[小红书] 自定义封面已上传并确认：{os.path.basename(cover_path)}", flush=True)
                else:
                    print("[小红书] 封面弹窗未能关闭（完成按钮持续禁用或未响应），尝试关闭弹窗", flush=True)
                    page.keyboard.press("Escape")
                    time.sleep(1.0)
            else:
                print("[小红书] 封面弹窗未找到图片 input[type=file]", flush=True)
                page.keyboard.press("Escape")
        except Exception as e:
            print(f"[小红书] 封面上传异常：{e}", flush=True)
            page.keyboard.press("Escape")
            time.sleep(0.5)

    title_inp = page.locator("input[placeholder*='填写标题']").first
    title_inp.click()
    title_inp.fill(title[:20])
    time.sleep(0.4)

    editor = page.locator(".tiptap.ProseMirror").first
    editor.click()
    if desc:
        page.keyboard.type(desc + " ", delay=15)
    _type_topics(page, topics)
    time.sleep(1.5)
    page.screenshot(path=os.path.join(log_dir, "xhs_ready.png"), full_page=True)

    status = "ready"
    if mode == "draft":
        draft_btn = page.locator("button:has-text('暂存离开'), div:has-text('暂存离开')").last
        if draft_btn.count() > 0 and draft_btn.is_visible():
            draft_btn.click(force=True)
            time.sleep(3.5)
            status = "draft_saved"
            print("[小红书] 安全停在草稿阶段：draft_saved（未正式发布）", flush=True)
        else:
            # Closed shadow DOM fallback for 暂存离开
            rect = page.evaluate("""() => {
                const el = document.querySelector('xhs-publish-btn');
                if (!el) return null;
                const r = el.getBoundingClientRect();
                return {left: r.left, top: r.top, width: r.width, height: r.height};
            }""")
            if rect and rect["width"] > 0:
                cx = round(rect["left"] + rect["width"] * 0.35) if rect["width"] <= 360 else 600
                cy = round(rect["top"] + rect["height"] / 2)
                page.mouse.click(cx, cy)
                time.sleep(3.5)
                status = "draft_saved"
        page.screenshot(path=os.path.join(log_dir, "xhs_draft.png"))
    elif mode == "publish" and confirm_publish:
        if cover_path:
            assert cover_uploaded, "[小红书] 自定义封面未上传成功，拒绝正式发布！"
        rect = page.evaluate("""() => {
            const el = document.querySelector('xhs-publish-btn');
            if (!el) return null;
            const r = el.getBoundingClientRect();
            return {left: r.left, top: r.top, width: r.width, height: r.height};
        }""")
        if not rect or rect["width"] <= 0:
            raise RuntimeError("[小红书] 未找到 xhs-publish-btn 组件")
        cx = round(rect["left"] + rect["width"] * 0.75) if rect["width"] <= 360 else 750
        cy = round(rect["top"] + rect["height"] / 2)
        print(f"[小红书] 命中 xhs-publish-btn={rect} -> 点击发布坐标 ({cx}, {cy})", flush=True)
        page.mouse.click(cx, cy)
        time.sleep(6)
        status = "published"
        print(f"[小红书] 已点击发布！url={page.url}", flush=True)
        page.screenshot(path=os.path.join(log_dir, "xhs_published.png"))

    return {"status": status, "cover_uploaded": cover_uploaded, "url": page.url}


def upload_channels(session, video_path, cfg, mode="draft", confirm_publish=False, log_dir="."):
    os.makedirs(log_dir, exist_ok=True)
    page = session.context.new_page()
    cover_path = cfg.get("cover_3x4") or cfg.get("cover_4x3")
    title = cfg.get("title", "")
    short_title = _sanitize_channels_short_title(cfg.get("short_title") or title)
    topics = cfg.get("topics", [])
    orig_mode = cfg.get("originality_mode", "direct")  # "direct" -> 直接发表, "original" -> 声明原创

    print("[视频号] 打开视频号助手并进入发表动态...", flush=True)
    page.goto("https://channels.weixin.qq.com/platform", wait_until="domcontentloaded", timeout=30000)
    time.sleep(5)
    page.evaluate("""() => {
        const w = document.querySelector('wujie-app');
        if (w && w.shadowRoot) {
            const b = [...w.shadowRoot.querySelectorAll('button')].find(x => (x.innerText||'').trim() === '发表视频');
            if (b) b.click();
        }
    }""")
    time.sleep(6)

    finp = page.locator("wujie-app >> input[type='file']").first
    if finp.count() == 0:
        finp = page.locator("input[type='file']").first
    finp.set_input_files(video_path)
    print("[视频号] 已选择视频，等待上传与转码完成...", flush=True)
    t0 = time.time()
    time.sleep(8)
    while time.time() - t0 < 150:
        try:
            uploading = page.evaluate("""() => {
                const w = document.querySelector('wujie-app');
                if (!w || !w.shadowRoot) return true;
                const txt = (w.shadowRoot.textContent || '');
                return txt.includes('取消上传') || txt.includes('上传中') || txt.includes('视频处理中');
            }""")
            if not uploading:
                break
        except Exception:
            pass
        time.sleep(2.5)
    time.sleep(3)
    print(f"[视频号] 视频上传等待结束（耗时 {round(time.time() - t0, 1)}s）", flush=True)

    cover_uploaded = False
    if cover_path and os.path.exists(cover_path):
        try:
            edit_btn = page.locator("wujie-app >> :text-is('编辑')").first
            if edit_btn.count() > 0:
                edit_btn.click(force=True)
                time.sleep(2.5)
                img_inp = page.locator("wujie-app >> input[type='file'][accept*='image']").first
                if img_inp.count() > 0:
                    img_inp.set_input_files(cover_path)
                    time.sleep(3.5)
                    page.screenshot(path=os.path.join(log_dir, "wx_cover_uploaded.png"))
                    for btn_txt in ("确定", "确认"):
                        btns = page.locator(f"wujie-app >> button:has-text('{btn_txt}')")
                        for idx in range(btns.count() - 1, -1, -1):
                            b = btns.nth(idx)
                            try:
                                if b.is_visible(timeout=1000):
                                    b.click(force=True)
                                    time.sleep(1.8)
                                    break
                            except Exception:
                                pass
                    modal_hdr = page.locator("wujie-app >> :text-is('编辑封面')").first
                    if modal_hdr.count() == 0 or not modal_hdr.is_visible():
                        cover_uploaded = True
                        print(f"[视频号] 自定义封面已上传并确认：{os.path.basename(cover_path)}", flush=True)
        except Exception as e:
            print(f"[视频号] 封面上传异常：{e}", flush=True)
            page.keyboard.press("Escape")
            time.sleep(0.5)

    editor = page.locator("wujie-app >> .input-editor").first
    editor.click(force=True)
    full_text = f"{title} " + " ".join(t if t.startswith("#") else f"#{t}" for t in topics)
    page.keyboard.type(full_text, delay=15)
    time.sleep(1)

    short_inp = page.locator("wujie-app >> input[placeholder*='填写短标题']").first
    if short_inp.count() > 0 and short_title:
        short_inp.click(force=True)
        short_inp.fill(short_title)
        time.sleep(0.5)

    page.screenshot(path=os.path.join(log_dir, "wx_ready.png"), full_page=True)

    status = "ready"
    if mode == "draft":
        draft_btn = page.locator("wujie-app >> button:has-text('保存草稿')").first
        if draft_btn.count() > 0:
            draft_btn.click(force=True)
            time.sleep(3)
            status = "draft_saved"
            print("[视频号] 安全停在草稿阶段：draft_saved（未正式发布）", flush=True)
        page.screenshot(path=os.path.join(log_dir, "wx_draft.png"))
    elif mode == "publish" and confirm_publish:
        if cover_path:
            assert cover_uploaded, "[视频号] 自定义封面未上传成功，拒绝正式发表！"
        page.evaluate("""() => {
            window.scrollTo(0, document.body.scrollHeight);
            const w = document.querySelector('wujie-app');
            if (w && w.shadowRoot) {
                for (const sc of w.shadowRoot.querySelectorAll('.post-create-wrap, .main-body, [class*="scroll"], main, body')) {
                    if (sc.scrollHeight > sc.clientHeight) sc.scrollTop = sc.scrollHeight;
                }
            }
        }""")
        time.sleep(1.0)
        # Wait until '发表' button is enabled (not disabled)
        wx_btn = None
        for _ in range(30):
            wx_btn = page.evaluate("""() => {
                const w = document.querySelector('wujie-app');
                if (!w || !w.shadowRoot) return null;
                const cands = [];
                for (const b of w.shadowRoot.querySelectorAll('button, [role="button"], [class*="btn"]')) {
                    if ((b.innerText || '').trim() === '发表') {
                        b.scrollIntoView({block: 'center'});
                        const r = b.getBoundingClientRect();
                        const cls = (b.className || '').toString();
                        const dis = !!b.disabled || cls.includes('disabled') || b.getAttribute('aria-disabled') === 'true';
                        if (r.width >= 50 && r.height >= 24) {
                            cands.push({
                                cx: Math.round(r.left + r.width / 2), cy: Math.round(r.top + r.height / 2), disabled: dis
                            });
                        }
                    }
                }
                return cands.length ? cands[cands.length - 1] : null;
            }""")
            if wx_btn and not wx_btn.get("disabled"):
                break
            time.sleep(2.0)
        if not wx_btn or wx_btn.get("disabled"):
            page.screenshot(path=os.path.join(log_dir, "wx_publish_disabled.png"))
            raise RuntimeError(f"[视频号] 「发表」按钮仍处于禁用状态（可能上传未完成或表单校验报错）：{wx_btn}")
        page.mouse.click(wx_btn["cx"], wx_btn["cy"])

        time.sleep(2.5)
        target_modal_txt = "声明原创" if orig_mode == "original" else "直接发表"
        modal_btn = page.evaluate("""(targetTxt) => {
            const w = document.querySelector('wujie-app');
            if (!w || !w.shadowRoot) return null;
            for (const b of w.shadowRoot.querySelectorAll('button, [role="button"], [class*="btn"]')) {
                if ((b.innerText || '').trim() === targetTxt) {
                    const r = b.getBoundingClientRect();
                    if (r.width >= 40 && r.height >= 20) {
                        return {cx: Math.round(r.left + r.width / 2), cy: Math.round(r.top + r.height / 2)};
                    }
                }
            }
            return null;
        }""", target_modal_txt)
        if modal_btn:
            page.mouse.click(modal_btn["cx"], modal_btn["cy"])
            time.sleep(6)
        else:
            time.sleep(5)
        status = "published"
        print(f"[视频号] 已确认发表（{target_modal_txt}）！url={page.url}", flush=True)
        page.screenshot(path=os.path.join(log_dir, "wx_published.png"))

    return {"status": status, "cover_uploaded": cover_uploaded, "url": page.url}


def upload_kuaishou(session, video_path, cfg, mode="draft", confirm_publish=False, log_dir="."):
    os.makedirs(log_dir, exist_ok=True)
    page = session.context.new_page()
    cover_path = cfg.get("cover_3x4") or cfg.get("cover_4x3")
    title = cfg.get("title", "")
    topics = cfg.get("topics", [])

    print(f"[快手] 正在上传视频：{video_path}", flush=True)
    page.goto("https://cp.kuaishou.com/article/publish/video", wait_until="domcontentloaded", timeout=30000)
    time.sleep(3.5)
    page.locator("input[type='file']").first.set_input_files(video_path)

    t0 = time.time()
    time.sleep(10)
    while time.time() - t0 < 150:
        try:
            body_txt = page.locator("body").inner_text()
            if (
                page.locator("#work-description-edit").count() > 0
                and page.locator("#work-description-edit").first.is_visible()
                and ("上传中" not in body_txt)
            ):
                break
        except Exception:
            pass
        time.sleep(2)

    page.keyboard.press("Escape")
    time.sleep(0.5)
    page.evaluate("""() => {
        for (const el of document.querySelectorAll('*')) {
            if (el.innerText && el.innerText.includes('作品信息') && el.innerText.includes('下一步')) {
                const svg = el.querySelector('svg, [class*="close"]');
                if (svg) svg.click();
            }
        }
    }""")
    time.sleep(0.8)

    cover_uploaded = False
    if cover_path and os.path.exists(cover_path):
        cov_box = page.locator("div[class*='_cover-full-editor']").first
        if cov_box.count() > 0:
            cov_box.click(force=True)
            time.sleep(2.0)
            up_tab = page.get_by_text("上传封面", exact=True).first
            if up_tab.count() > 0:
                up_tab.click(force=True)
                time.sleep(1.5)
            img_inp = page.locator("input[type='file'][accept*='image']").last
            if img_inp.count() > 0:
                img_inp.set_input_files(cover_path)
                time.sleep(3.5)
                page.screenshot(path=os.path.join(log_dir, "ks_cover_modal_uploaded.png"))
                for _ in range(8):
                    clear_btn = page.get_by_text("清空上传", exact=True).first
                    ok_btn = page.get_by_text("确认", exact=True).last
                    if ok_btn.count() > 0 and ok_btn.is_visible():
                        ok_btn.click(force=True)
                        time.sleep(2.0)
                    if clear_btn.count() == 0 or not clear_btn.is_visible():
                        cover_uploaded = True
                        print(f"[快手] 自定义封面已上传并确认：{os.path.basename(cover_path)}", flush=True)
                        break

    desc_edit = page.locator("#work-description-edit").first
    for _ in range(3):
        desc_edit.scroll_into_view_if_needed()
        desc_edit.click()
        time.sleep(0.4)
        if title[:6] not in (desc_edit.inner_text() or ""):
            page.keyboard.type(f"{title} ", delay=15)
            _type_topics(page, topics, max_topics=4)
            time.sleep(1.0)
        if title[:6] in (desc_edit.inner_text() or ""):
            break

    for _ in range(40):
        try:
            btxt = page.locator("body").inner_text()
            if ("检测中" not in btxt) and ("上传中" not in btxt):
                break
        except Exception:
            pass
        time.sleep(2)

    try:
        prev_tab = page.get_by_text("预览封面", exact=True).first
        if prev_tab.count() > 0 and prev_tab.is_visible():
            prev_tab.click(force=True)
            time.sleep(1.0)
    except Exception:
        pass
    page.evaluate("window.scrollTo(0, 0)")
    time.sleep(0.8)
    page.screenshot(path=os.path.join(log_dir, "ks_ready.png"), full_page=True)

    status = "ready"
    if mode == "draft":
        print("[快手] 网页端无草稿按钮，已停在 ks_ready.png（未点击发布）", flush=True)
    elif mode == "publish" and confirm_publish:
        if cover_path:
            assert cover_uploaded, "[快手] 自定义封面未上传成功，拒绝正式发布！"
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(1.0)
        pub_loc = page.locator("div[class*='button-primary']:has-text('发布')").first
        if pub_loc.count() > 0 and pub_loc.is_visible():
            pub_loc.scroll_into_view_if_needed()
            pub_loc.click(force=True)
        else:
            ks_btn = page.evaluate("""() => {
                for (const el of document.querySelectorAll('div, button')) {
                    if ((el.innerText || '').trim() === '发布') {
                        const r = el.getBoundingClientRect();
                        if (r.width >= 70 && r.height >= 30) {
                            return {cx: Math.round(r.left + r.width / 2), cy: Math.round(r.top + r.height / 2)};
                        }
                    }
                }
                return null;
            }""")
            if not ks_btn:
                raise RuntimeError("[快手] 未找到可视区域的「发布」按钮")
            page.mouse.click(ks_btn["cx"], ks_btn["cy"])
        time.sleep(6)
        status = "published"
        print(f"[快手] 已提交发布！url={page.url}", flush=True)
        page.screenshot(path=os.path.join(log_dir, "ks_published.png"))

    return {"status": status, "cover_uploaded": cover_uploaded, "url": page.url}
