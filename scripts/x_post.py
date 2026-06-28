#!/usr/bin/env python3
"""
X/Twitter Auto-Poster (HTTP + Cookie Mode)

Posts to X/Twitter using extracted cookies, xurl CLI, or browser fallback.

Three auth modes (tried in order):
  1. xurl CLI: If installed and authenticated, fastest path
  2. Cookie-based HTTP: Extract cookies from Chrome/Firefox, post via GraphQL
  3. Browser fallback: Persistent Playwright session

Usage:
  # Extract cookies (one-time)
  python cookie_extractor.py --domain x.com --save

  # Post using any available method
  python x_post.py --file post.txt

  # Post from stdin
  echo "Ship energy" | python x_post.py --stdin

  # Post directly
  python x_post.py --text "Hello world"

  # Check what methods are available
  python x_post.py --check
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_CONFIG_DIR = Path.home() / ".linkedin-corporate-tribute"
COOKIE_FILE = DEFAULT_CONFIG_DIR / "cookies_x_com.json"
DEFAULT_PROFILE_DIR = str(DEFAULT_CONFIG_DIR / "x-browser-profile")


def load_cookies():
    """Load saved X cookies from JSON file."""
    if not COOKIE_FILE.exists():
        return None
    try:
        data = json.loads(COOKIE_FILE.read_text(encoding="utf-8"))
        return {k: v for k, v in data.items() if not k.startswith("_")}
    except Exception:
        return None


def try_extract_cookies():
    """Try to extract cookies using the cookie_extractor script."""
    extractor = Path(__file__).parent / "cookie_extractor.py"
    if not extractor.exists():
        return None

    print("Attempting automatic cookie extraction for X.com...")
    result = subprocess.run(
        [sys.executable, str(extractor), "--domain", "x.com", "--save", "--json"],
        capture_output=True, text=True, timeout=30
    )
    if result.returncode == 0:
        return load_cookies()
    else:
        print(f"Cookie extraction failed: {result.stderr}", file=sys.stderr)
        return None


# ─── Method 1: xurl CLI ───────────────────────────────────────────────────────

def try_xurl(text):
    """Try posting via xurl CLI."""
    if not shutil.which("xurl"):
        return False, "xurl not installed"

    try:
        result = subprocess.run(
            ["xurl", "post", "--text", text],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0:
            url = ""
            for line in result.stdout.splitlines():
                if "http" in line:
                    url = line.strip()
                    break
            return True, f"Posted via xurl{': ' + url if url else ''}"
        return False, f"xurl failed: {result.stderr[:200]}"
    except Exception as e:
        return False, f"xurl error: {e}"


# ─── Method 2: Cookie-based HTTP (GraphQL) ───────────────────────────────────

def post_via_graphql(text, cookies):
    """Post to X using GraphQL API with extracted cookies.

    Uses the same CreateTweet GraphQL endpoint that the X web app uses.
    """
    import urllib.request

    auth_token = cookies.get("auth_token")
    ct0 = cookies.get("ct0")

    if not auth_token or not ct0:
        return False, "Missing auth_token or ct0 cookies"

    # X GraphQL CreateTweet endpoint
    query_id = "znCbFSF_5SFoJ58OiBSr3Q"  # May need updating if X changes it
    api_url = f"https://x.com/i/api/graphql/{query_id}/CreateTweet"

    payload = {
        "variables": {
            "tweet_text": text,
            "dark_request": False,
            "media": {"media_entities": [], "possibly_sensitive": False},
            "semantic_annotation_ids": [],
        },
        "features": {
            "communities_web_enable_tweet_community_results_fetch": True,
            "c9s_tweet_anatomy_moderator_badge_enabled": True,
            "responsive_web_edit_tweet_api_enabled": True,
            "graphql_is_translatable_rweb_tweet_is_translatable_enabled": True,
            "view_counts_everywhere_api_enabled": True,
            "longform_notetweets_consumption_enabled": True,
            "responsive_web_twitter_article_tweet_consumption_enabled": True,
            "tweet_awards_web_tipping_enabled": False,
            "creator_subscriptions_quote_tweet_preview_enabled": False,
            "longform_notetweets_rich_text_read_enabled": True,
            "longform_notetweets_inline_media_enabled": True,
            "articles_preview_enabled": True,
            "rweb_video_timestamps_enabled": True,
            "rweb_tipjar_consumption_enabled": True,
            "responsive_web_graphql_exclude_directive_enabled": True,
            "verified_phone_label_enabled": False,
            "freedom_of_speech_not_reach_fetch_enabled": True,
            "standardized_nudges_misinfo": True,
            "tweet_with_visibility_results_prefer_gql_limited_actions_policy_enabled": True,
            "responsive_web_graphql_skip_user_profile_image_extensions_enabled": False,
            "responsive_web_graphql_timeline_navigation_enabled": True,
            "responsive_web_enhance_cards_enabled": False,
        },
    }

    body = json.dumps(payload).encode("utf-8")

    # Build cookie header
    cookie_str = f"auth_token={auth_token}; ct0={ct0}"
    for extra in ["twid", "kdt"]:
        val = cookies.get(extra)
        if val:
            cookie_str += f"; {extra}={val}"

    headers = {
        "Content-Type": "application/json",
        # This is X's public web client bearer token — embedded in x.com's JavaScript.
        # It is NOT a personal secret. Same token every browser session uses.
        # Source: https://x.com JavaScript source (main.*.js)
        "Authorization": "Bearer AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs%3D1Zv7ttfk8LF81IUq16cHjhLTvJu4FA33AGWWjCpTnA",
        "X-Csrf-Token": ct0,
        "Cookie": cookie_str,
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "X-Twitter-Active-User": "yes",
        "X-Twitter-Client-Language": "en",
    }

    try:
        req = urllib.request.Request(api_url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=15) as resp:
            response_body = resp.read().decode("utf-8")
            if resp.status == 200:
                try:
                    resp_data = json.loads(response_body)
                    tweet_id = resp_data.get("data", {}).get("create_tweet", {}).get("tweet_results", {}).get("result", {}).get("rest_id", "")
                    if tweet_id:
                        # Try to get username from twid cookie or default
                        username = "i"
                        return True, f"https://x.com/{username}/status/{tweet_id}"
                except json.JSONDecodeError:
                    pass
                return True, "Posted successfully via GraphQL"
            return False, f"HTTP {resp.status}"

    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8", errors="replace")
        if e.code == 401:
            return False, "HTTP 401: Session expired — re-extract cookies"
        elif e.code == 403:
            return False, "HTTP 403: Forbidden — cookies may be invalid"
        elif e.code == 429:
            return False, "HTTP 429: Rate limited"
        return False, f"HTTP {e.code}: {error_body[:200]}"
    except Exception as e:
        return False, f"Request error: {e}"


# ─── Method 3: Browser fallback ───────────────────────────────────────────────

def ensure_playwright():
    try:
        from playwright.sync_api import sync_playwright
        return sync_playwright
    except ImportError:
        print("Installing Playwright...")
        import subprocess as sp
        for flags in [["--user"], ["--break-system-packages"]]:
            try:
                sp.check_call(
                    [sys.executable, "-m", "pip", "install"] + flags + ["playwright"],
                    stderr=sp.DEVNULL
                )
                break
            except sp.CalledProcessError:
                continue
        sp.check_call(
            [sys.executable, "-m", "playwright", "install", "chromium"],
            stderr=sp.DEVNULL
        )
        from playwright.sync_api import sync_playwright
        return sync_playwright


def setup_browser_session(profile_dir: str):
    """Open browser for X login."""
    sync_playwright = ensure_playwright()
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            profile_dir, headless=False, viewport={"width": 1280, "height": 900}
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto("https://x.com/login")

        print("\n" + "=" * 60)
        print("SETUP: Log into X/Twitter in the browser window.")
        print("Press Enter when you see your feed.")
        print("=" * 60)
        input()

        page.goto("https://x.com/home")
        page.wait_for_load_state("networkidle", timeout=15000)

        if "login" in page.url:
            print("ERROR: Login failed.", file=sys.stderr)
            context.close()
            return False

        print("Login successful.")
        context.close()
        return True


def post_via_browser(text: str, profile_dir: str, headless: bool = True) -> bool:
    """Post via Playwright browser."""
    sync_playwright = ensure_playwright()

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            profile_dir, headless=headless, viewport={"width": 1280, "height": 900}
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto("https://x.com/compose/post", wait_until="networkidle", timeout=20000)

        if "login" in page.url:
            print("ERROR: Not logged in. Run --setup first.", file=sys.stderr)
            context.close()
            return False

        try:
            editor = page.wait_for_selector(
                "div[contenteditable='true'][data-testid='tweetTextarea_0'], "
                "div[contenteditable='true'][role='textbox']",
                timeout=10000
            )
            editor.click()
            page.wait_for_timeout(500)
            editor.type(text, delay=10)
            page.wait_for_timeout(1000)

            post_btn = page.wait_for_selector(
                "button[data-testid='tweetButton'], button[data-testid='tweetButtonInline']",
                timeout=5000
            )
            post_btn.click()
            page.wait_for_timeout(3000)
            print("Posted via browser successfully!")
            context.close()
            return True

        except Exception as e:
            print(f"ERROR: {e}", file=sys.stderr)
            context.close()
            return False


# ─── Orchestration ────────────────────────────────────────────────────────────

def check_status():
    """Check what posting methods are available."""
    print("X/Twitter posting methods:")

    # Method 1: xurl
    has_xurl = shutil.which("xurl") is not None
    print(f"  xurl CLI: {'AVAILABLE' if has_xurl else 'not found'}")
    if has_xurl:
        try:
            result = subprocess.run(["xurl", "account"], capture_output=True, text=True, timeout=10)
            print(f"    auth: {'OK' if result.returncode == 0 else 'NOT AUTHENTICATED'}")
        except Exception:
            print(f"    auth: unable to check")

    # Method 2: Cookies
    cookies = load_cookies()
    if cookies and cookies.get("auth_token"):
        print(f"  Cookies: AVAILABLE (auth_token found)")
        print(f"    file: {COOKIE_FILE}")
    else:
        print(f"  Cookies: NOT FOUND — run: python cookie_extractor.py --domain x.com --save")

    # Method 3: Browser
    if Path(DEFAULT_PROFILE_DIR).exists():
        print(f"  Browser session: AVAILABLE")
    else:
        print(f"  Browser session: NOT SET UP — run: python x_post.py --setup")


def post_text(text: str, method: str = "auto", headless: bool = True) -> bool:
    """Post using the best available method."""

    if method in ("auto", "xurl"):
        print("Trying xurl...")
        success, msg = try_xurl(text)
        if success:
            print(msg)
            return True
        print(f"xurl unavailable or failed: {msg}", file=sys.stderr)

    if method in ("auto", "http"):
        cookies = load_cookies()
        if not cookies:
            cookies = try_extract_cookies()

        if cookies and cookies.get("auth_token"):
            print("Posting via GraphQL (cookie-based)...")
            success, msg = post_via_graphql(text, cookies)
            if success:
                print(msg)
                return True
            print(f"GraphQL post failed: {msg}", file=sys.stderr)

            if method == "http":
                return False

    if method in ("auto", "browser"):
        print("Posting via browser (fallback)...")
        return post_via_browser(text, DEFAULT_PROFILE_DIR, headless=headless)

    return False


def main():
    parser = argparse.ArgumentParser(description="Post to X/Twitter.")
    parser.add_argument("--setup", action="store_true", help="Setup browser session")
    parser.add_argument("--check", action="store_true", help="Check available methods")
    parser.add_argument("--extract-cookies", action="store_true", help="Extract cookies")
    parser.add_argument("--file", "-f", help="Post from file")
    parser.add_argument("--stdin", action="store_true", help="Read from stdin")
    parser.add_argument("--text", "-t", help="Post directly")
    parser.add_argument("--headed", action="store_true")
    parser.add_argument("--method", choices=["auto", "xurl", "http", "browser"], default="auto")
    args = parser.parse_args()

    if args.check:
        check_status()
        return

    if args.extract_cookies:
        cookies = try_extract_cookies()
        if cookies:
            print(f"Cookies extracted: {list(cookies.keys())}")
        return

    if args.setup:
        Path(DEFAULT_PROFILE_DIR).mkdir(parents=True, exist_ok=True)
        setup_browser_session(DEFAULT_PROFILE_DIR)
        return

    if args.file:
        text = Path(args.file).read_text(encoding="utf-8").strip()
    elif args.stdin:
        text = sys.stdin.read().strip()
    elif args.text:
        text = args.text
    else:
        parser.error("Provide text or use --check / --setup / --extract-cookies")
        return

    if not text:
        print("ERROR: Empty post.", file=sys.stderr)
        sys.exit(1)

    if len(text) > 280:
        print(f"WARNING: {len(text)} chars — may exceed free-account 280 limit.", file=sys.stderr)

    success = post_text(text, method=args.method, headless=not args.headed)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
