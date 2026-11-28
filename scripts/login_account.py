r"""
One-time (or renewal) QR login helper for an isolated 5-platform account Profile.
Opens Douyin, Bilibili, Kuaishou, WeChat Channels, and Xiaohongshu creator pages
in the account's dedicated Chrome user_data_dir.
Also supports generating a Windows GBK+CRLF .cmd double-click launcher.
"""
import argparse
import os
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from browser_profile import AccountBrowserSession, get_account_info

PLATFORM_URLS = {
    "douyin": "https://creator.douyin.com/creator-micro/content/upload",
    "bilibili": "https://member.bilibili.com/platform/upload/video/frame",
    "kuaishou": "https://cp.kuaishou.com/article/publish/video",
    "channels": "https://channels.weixin.qq.com/platform/post/create",
    "xiaohongshu": "https://creator.xiaohongshu.com/publish/publish",
}
ALL_PLATFORMS = tuple(PLATFORM_URLS.keys())


def check_login_state(page, platform):
    try:
        u = page.url.lower()
    except Exception:
        return False
    if platform == "douyin":
        if ("creator.douyin.com/creator-micro" in u) and ("login" not in u):
            try:
                txt = page.locator("body").inner_text(timeout=1500)
                if any(k in txt for k in ("上传视频", "发布视频", "内容管理", "高清发布")):
                    return True
            except Exception:
                return True
        return False
    if platform == "bilibili":
        return ("member.bilibili.com/platform" in u) and ("passport.bilibili.com" not in u)
    if platform == "kuaishou":
        return ("cp.kuaishou.com" in u) and ("passport" not in u) and ("login" not in u)
    if platform == "channels":
        return ("channels.weixin.qq.com/platform" in u) and ("login" not in u)
    if platform == "xiaohongshu":
        return ("creator.xiaohongshu.com" in u) and ("login" not in u)
    return False


def generate_windows_cmd(account_name, out_path, accounts_config=None, platforms=ALL_PLATFORMS):
    info = get_account_info(account_name, accounts_config=accounts_config)
    chrome_exe = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    urls_str = " ".join(f'"{PLATFORM_URLS[p]}"' for p in platforms if p in PLATFORM_URLS)
    content = (
        "@echo off\r\n"
        f'start "" "{chrome_exe}" --user-data-dir="{info["profile_dir"]}" '
        f"--no-first-run --no-default-browser-check --new-window {urls_str}\r\n"
    )
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    # Windows cmd.exe requires GBK + CRLF for non-ASCII profile paths
    with open(out_path, "wb") as f:
        f.write(content.encode("gbk", errors="replace"))
    print(f"[OK] 已生成独立 Chrome 扫码快捷脚本（GBK+CRLF）：{out_path}")
    return out_path


def run_login(
    account_name=None,
    accounts_config=None,
    platforms=ALL_PLATFORMS,
    check_only=False,
    auto_wait=False,
    timeout_sec=480,
):
    plats = [p for p in platforms if p in PLATFORM_URLS]
    if not plats:
        raise ValueError(f"platforms 至少需包含：{list(ALL_PLATFORMS)}")

    with AccountBrowserSession(account_name, headless=check_only, accounts_config=accounts_config) as sess:
        pages = {}
        for idx, plat in enumerate(plats):
            pg = sess.context.pages[0] if (idx == 0 and sess.context.pages) else sess.context.new_page()
            pg.goto(PLATFORM_URLS[plat], wait_until="domcontentloaded", timeout=30000)
            pages[plat] = pg

        try:
            pages[plats[0]].bring_to_front()
        except Exception:
            pass

        time.sleep(3.5)
        states = {p: check_login_state(pg, p) for p, pg in pages.items()}

        print(f"=== 账号「{sess.account_name}」5 平台独立 Chrome 登录状态 ===", flush=True)
        print(f"  Profile 目录: {sess.info['profile_dir']}", flush=True)
        for p, ok in states.items():
            print(f"  [{p:11s}] {'已登录' if ok else '等待扫码'} | URL={pages[p].url}", flush=True)

        if check_only:
            return all(states.values())

        if auto_wait:
            deadline = time.time() + timeout_sec
            while time.time() < deadline:
                for p, pg in pages.items():
                    if not states[p] and check_login_state(pg, p):
                        states[p] = True
                        print(f"  [OK] {p} 登录成功！", flush=True)
                        next_p = next((k for k, v in states.items() if not v), None)
                        if next_p:
                            try:
                                pages[next_p].bring_to_front()
                            except Exception:
                                pass
                if all(states.values()):
                    print("  [DONE] 目标平台均已登录，等待 4 秒写入持久化登录态...", flush=True)
                    time.sleep(4)
                    return True
                time.sleep(2)
            print(f"  [TIMEOUT] 等待超时 -> {states}", flush=True)
            return all(states.values())

        print("\n请在弹出的独立 Chrome 窗口中完成扫码登录，完成后按 Enter 退出...", flush=True)
        try:
            input()
        except EOFError:
            pass

        states = {p: check_login_state(pg, p) for p, pg in pages.items()}
        print(f"保存前复核 -> {states}", flush=True)
        return all(states.values())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Login 5 platforms in an isolated Playwright Chrome profile")
    ap.add_argument("--account", default=None, help="Account name in accounts.json (optional if only 1 account)")
    ap.add_argument("--accounts-config", default=None, help="Path to accounts.json")
    ap.add_argument(
        "--platforms",
        default="douyin,bilibili,kuaishou,channels,xiaohongshu",
        help="Comma-separated: douyin,bilibili,kuaishou,channels,xiaohongshu",
    )
    ap.add_argument("--check-only", action="store_true", help="Only check session status and exit")
    ap.add_argument("--auto-wait", action="store_true", help="Poll until selected platforms are logged in")
    ap.add_argument("--timeout", type=int, default=480, help="Auto-wait timeout seconds (default 480)")
    ap.add_argument("--generate-cmd", default=None, help="Generate a Windows GBK+CRLF .cmd launcher and exit")
    args = ap.parse_args()

    plats = tuple(p.strip() for p in args.platforms.split(",") if p.strip())
    if args.generate_cmd:
        info = get_account_info(args.account, accounts_config=args.accounts_config)
        generate_windows_cmd(info["account_name"], args.generate_cmd, accounts_config=args.accounts_config, platforms=plats)
        sys.exit(0)

    ok = run_login(
        account_name=args.account,
        accounts_config=args.accounts_config,
        platforms=plats,
        check_only=args.check_only,
        auto_wait=args.auto_wait,
        timeout_sec=args.timeout,
    )
    sys.exit(0 if ok else 1)
