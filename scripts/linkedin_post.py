#!/usr/bin/env python3
"""
LinkedIn Auto-Poster (HTTP + Cookie Mode)

Posts to LinkedIn using extracted session cookies — NO BROWSER REQUIRED.

Two auth modes:
  1. Cookie-based (preferred): Extract cookies from Chrome/Firefox once, then
     post via direct HTTP. Fast, headless, no browser process.
  2. Browser fallback: Persistent Playwright session for initial cookie capture
     or when browser extraction fails.

Usage:
  # Extract cookies first (one-time, or re-run when cookies expire)
  python cookie_extractor.py --domain linkedin.com --save

  # Post using saved cookies
  python linkedin_post.py --file post.txt

  # Post from stdin
  echo "Hello LinkedIn" | python linkedin_post.py --stdin

  # Post directly
  python linkedin_post.py --text "Excited to share..."

  # Setup browser session (fallback)
  python linkedin_post.py --setup

  # Check auth status
  python linkedin_post.py --check
"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

DEFAULT_CONFIG_DIR = Path.home() / ".linkedin-corporate-tribute"
COOKIE_FILE = DEFAULT_CONFIG_DIR / "cookies_linkedin_com.json"
DEFAULT_PROFILE_DIR = str(DEFAULT_CONFIG_DIR / "browser-profile")


def load_cookies():
    """Load saved cookies from JSON file."""
    if not COOKIE_FILE.exists():
        return None
    try:
        data = json.loads(COOKIE_FILE.read_text(encoding="utf-8"))
        # Strip metadata keys
        return {k: v for k, v in data.items() if not k.startswith("_")}
    except Exception:
        return None


def try_extract_cookies():
    """Try to extract cookies using the cookie_extractor script."""
    extractor = Path(__file__).parent / "cookie_extractor.py"
    if not extractor.exists():
        return None

    print("Attempting automatic cookie extraction...")
    import subprocess
    result = subprocess.run(
        [sys.executable, str(extractor), "--domain", "linkedin.com", "--save", "--json"],
        capture_output=True, text=True, timeout=30
    )
    if result.returncode == 0:
        return load_cookies()
    else:
        print(f"Cookie extraction failed: {result.stderr}", file=sys.stderr)
        return None


def post_via_http(text, cookies):
    """Post to LinkedIn using direct HTTP with session cookies.

    Uses LinkedIn's internal CreatePost API endpoint — the same one the
    web app uses when you click "Post."
    """
    try:
        import urllib.request
        import urllib.parse
        import http.cookiejar
    except ImportError:
        return False, "urllib not available"

    li_at = cookies.get("li_at")
    jsessionid = cookies.get("JSESSIONID", "").strip('"')

    if not li_at:
        return False, "Missing 'li_at' cookie — cannot authenticate"

    # Build cookie header
    cookie_parts = []
    for name in ["li_at", "JSESSIONID", "bcookie", "bscookie", "lidc", "lang"]:
        val = cookies.get(name)
        if val:
            cookie_parts.append(f"{name}={val}")
    cookie_header = "; ".join(cookie_parts)

    # LinkedIn's internal API for creating posts
    # This is the same endpoint the web UI calls
    api_url = "https://www.linkedin.com/voyager/api/voyagerFeedCreate"

    # Get the CSRF token from JSESSIONID (strip quotes)
    csrf_token = jsessionid.replace('"', '')

    # Build the post payload — this matches LinkedIn's web app format
    payload = {
        "feedUpdate": {
            "text": {
                "text": text
            },
            "visibility": {
                "code": "anyone"
            },
            "shareCommentary": {
                "text": text
            },
            "originalShare": text,
            "reshareContext": {
                "isReshare": False
            }
        }
    }

    body = json.dumps(payload).encode("utf-8")

    headers = {
        "Content-Type": "application/json; charset=UTF-8",
        "X-RestLi-Method": "CREATE",
        "CSRF-Token": csrf_token,
        "Cookie": cookie_header,
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/vnd.linkedin.normalized+json+2.1",
        "X-Li-Lang": "en_US",
        "X-Li-Pem-Metadata": "v1",
        "X-Li-Track": json.dumps({"clientVersion": "1.13.10070"}),
    }

    try:
        req = urllib.request.Request(api_url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=15) as resp:
            response_body = resp.read().decode("utf-8")
            status = resp.status

            if status == 200 or status == 201:
                # Try to extract post URN/URL from response
                try:
                    resp_data = json.loads(response_body)
                    post_urn = resp_data.get("value", {}).get("updateMetadata", {}).get("urn", "")
                    if post_urn:
                        # Convert URN to URL: urn:li:activity:1234567890 → linkedin.com/feed/update/urn:li:activity:1234567890
                        post_url = f"https://www.linkedin.com/feed/update/{post_urn}/"
                        return True, post_url
                except json.JSONDecodeError:
                    pass
                return True, "Posted successfully (URL not captured)"
            else:
                return False, f"HTTP {status}: {response_body[:200]}"

    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8", errors="replace")
        if e.code == 401:
            return False, "HTTP 401: Session expired — re-extract cookies"
        elif e.code == 403:
            return False, "HTTP 403: Forbidden — cookies may be invalid or CSRF token mismatch"
        elif e.code == 429:
            return False, "HTTP 429: Rate limited — wait before posting again"
        return False, f"HTTP {e.code}: {error_body[:200]}"
    except Exception as e:
        return False, f"Request error: {e}"


def post_via_share_api(text, cookies):
    """Alternative: Use LinkedIn's share endpoint (simpler, more reliable).

    This uses the legacy share API which some clients still support.
    """
    import urllib.request

    li_at = cookies.get("li_at")
    if not li_at:
        return False, "Missing 'li_at' cookie"

    csrf_token = cookies.get("JSESSIONID", "").strip('"').replace('"', '')

    cookie_parts = []
    for name in ["li_at", "JSESSIONID", "bcookie", "bscookie", "lidc"]:
        val = cookies.get(name)
        if val:
            cookie_parts.append(f"{name}={val}")
    cookie_header = "; ".join(cookie_parts)

    # The Voyager Posts API
    api_url = "https://www.linkedin.com/voyager/api/voyagerPosts"

    payload = {
        "postType": "TEXT",
        "textContent": text,
        "visibility": "PUBLIC",
        "allowedCommenters": "ALL",
    }

    body = json.dumps(payload).encode("utf-8")

    headers = {
        "Content-Type": "application/json",
        "CSRF-Token": csrf_token,
        "Cookie": cookie_header,
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    }

    try:
        req = urllib.request.Request(api_url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=15) as resp:
            if resp.status in (200, 201):
                return True, "Posted successfully via share API"
            return False, f"HTTP {resp.status}"
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}: {e.read().decode('utf-8', errors='replace')[:200]}"
    except Exception as e:
        return False, f"Request error: {e}"


# ─── Browser fallback ─────────────────────────────────────────────────────────

def ensure_playwright():
    try:
        from playwright.sync_api import sync_playwright
        return sync_playwright
    except ImportError:
        print("Playwright not found. Installing...")
        import subprocess
        # Try --user first (works with externally-managed environments),
        # fall back to --break-system-packages if needed
        for flags in [["--user"], ["--break-system-packages"]]:
            try:
                subprocess.check_call(
                    [sys.executable, "-m", "pip", "install"] + flags + ["playwright"],
                    stderr=subprocess.DEVNULL
                )
                break
            except subprocess.CalledProcessError:
                continue
        subprocess.check_call(
            [sys.executable, "-m", "playwright", "install", "chromium"],
            stderr=subprocess.DEVNULL
        )
        from playwright.sync_api import sync_playwright
        return sync_playwright


def setup_browser_session(profile_dir: str):
    """Open browser for LinkedIn login — saves persistent session."""
    sync_playwright = ensure_playwright()
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            profile_dir, headless=False,
            viewport={"width": 1280, "height": 900},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto("https://www.linkedin.com/login")

        print("\n" + "=" * 60)
        print("SETUP: Log into LinkedIn in the browser window.")
        print("Complete any 2FA / verification if needed.")
        print("Once you see your LinkedIn feed, press Enter here.")
        print("=" * 60)
        input()
        # Verify we're logged in
        page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(5000)  # Let it settle

        if "login" in page.url or "authwall" in page.url:
            print("ERROR: Login failed.", file=sys.stderr)
            context.close()
            return False

        # Also extract and save cookies from the browser session
        browser_cookies = context.cookies("https://www.linkedin.com")
        cookie_data = {}
        for c in browser_cookies:
            if c["name"] in ["li_at", "JSESSIONID", "bcookie", "bscookie", "lidc", "lang"]:
                cookie_data[c["name"]] = c["value"]

        if cookie_data.get("li_at"):
            DEFAULT_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            cookie_data["_extracted_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            COOKIE_FILE.write_text(
                json.dumps(cookie_data, indent=2),
                encoding="utf-8"
            )
            COOKIE_FILE.chmod(0o600)
            print(f"Cookies also saved to {COOKIE_FILE}")

        print("Login successful. Session saved.")
        context.close()
        return True


def post_via_browser(text, profile_dir, headless=True):
    """Post via Playwright browser (fallback)."""
    sync_playwright = ensure_playwright()

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            profile_dir, headless=headless,
            viewport={"width": 1280, "height": 900}
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(5000)

        if "login" in page.url or "authwall" in page.url:
            print("ERROR: Not logged in. Run --setup first.", file=sys.stderr)
            context.close()
            return False

        try:
            # Find "Start a post" — try multiple selector strategies
            post_button = None
            for selector in [
                "a:has-text('Start a post')",
                "button:has-text('Start a post')",
                "div[role='button']:has-text('Start a post')",
                ".share-box-feed-entry__trigger",
            ]:
                try:
                    post_button = page.wait_for_selector(selector, timeout=5000)
                    if post_button:
                        break
                except Exception:
                    continue

            if not post_button:
                print("ERROR: Could not find 'Start a post' button.", file=sys.stderr)
                context.close()
                return False

            post_button.click()
            page.wait_for_timeout(3000)

            # Find the contenteditable editor
            editor = None
            for selector in [
                "div[contenteditable='true'][role='textbox']",
                "div.ql-editor[contenteditable='true']",
                "div[contenteditable='true']",
            ]:
                try:
                    editor = page.wait_for_selector(selector, timeout=5000)
                    if editor:
                        break
                except Exception:
                    continue

            if not editor:
                print("ERROR: Could not find post editor.", file=sys.stderr)
                context.close()
                return False

            editor.click()
            page.wait_for_timeout(500)

            # Type the post text
            editor.type(text, delay=10)
            page.wait_for_timeout(1000)

            # Verify content was entered
            content = editor.inner_text().strip()
            if not content or len(content) < 5:
                # Fallback: try clipboard paste
                print("Typing didn't work, trying clipboard paste...", file=sys.stderr)
                page.evaluate(f"navigator.clipboard.writeText({json.dumps(text)})")
                editor.click()
                page.keyboard.press("Meta+V")
                page.wait_for_timeout(1000)
                content = editor.inner_text().strip()
                if not content or len(content) < 5:
                    print("ERROR: Post content appears empty.", file=sys.stderr)
                    context.close()
                    return False

            # Find and click the "Post" button
            publish_button = None
            for selector in [
                "button:has-text('Post'):not(:has-text('Start'))",
                "button[class*='share-actions']",
                "button[type='submit']",
            ]:
                try:
                    publish_button = page.wait_for_selector(selector, timeout=5000)
                    if publish_button:
                        break
                except Exception:
                    continue

            if not publish_button:
                print("ERROR: Could not find Post button.", file=sys.stderr)
                context.close()
                return False

            publish_button.click()

            # Wait for the post to publish
            page.wait_for_timeout(5000)
            print("Posted via browser successfully!")
            context.close()
            return True

        except Exception as e:
            print(f"ERROR during browser posting: {e}", file=sys.stderr)
            try:
                screenshot_path = str(Path(profile_dir).parent / "post_error.png")
                page.screenshot(path=screenshot_path)
                print(f"Screenshot: {screenshot_path}", file=sys.stderr)
            except Exception:
                pass
            context.close()
            return False


# ─── Main ─────────────────────────────────────────────────────────────────────

def check_auth() -> str:
    """Check auth status. Returns: 'cookies', 'browser', or 'none'."""
    cookies = load_cookies()
    if cookies and cookies.get("li_at"):
        return "cookies"

    # Check if browser profile exists
    if Path(DEFAULT_PROFILE_DIR).exists():
        return "browser"

    return "none"


def post_text(text: str, method: str = "auto", headless: bool = True) -> bool:
    """Post text to LinkedIn using the best available method."""

    if method in ("auto", "http"):
        # Try cookie-based HTTP posting first
        cookies = load_cookies()
        if not cookies:
            # Try to extract cookies
            cookies = try_extract_cookies()

        if cookies and cookies.get("li_at"):
            print("Posting via HTTP (cookie-based)...")
            success, message = post_via_http(text, cookies)

            if success:
                print(message)
                return True

            # If 401 (expired), try share API, then fall back to browser
            print(f"HTTP post failed: {message}", file=sys.stderr)

            if "401" not in message and "403" not in message:
                # Non-auth error — try alternative API
                print("Trying alternative API...")
                success, message = post_via_share_api(text, cookies)
                if success:
                    print(message)
                    return True
                print(f"Alternative API failed: {message}", file=sys.stderr)

            # Fall through to browser
            if method == "http":
                return False

    if method in ("auto", "browser"):
        print("Posting via browser (fallback)...")
        return post_via_browser(text, DEFAULT_PROFILE_DIR, headless=headless)

    return False


def main():
    parser = argparse.ArgumentParser(
        description="Post to LinkedIn via cookies (HTTP) or browser session."
    )
    parser.add_argument("--setup", action="store_true", help="Setup browser session login")
    parser.add_argument("--check", action="store_true", help="Check auth status")
    parser.add_argument("--extract-cookies", action="store_true", help="Extract cookies from browser")
    parser.add_argument("--file", "-f", help="Post text from file")
    parser.add_argument("--stdin", action="store_true", help="Read from stdin")
    parser.add_argument("--text", "-t", help="Post text directly")
    parser.add_argument("--headed", action="store_true", help="Visible browser for browser mode")
    parser.add_argument(
        "--method", choices=["auto", "http", "browser"], default="auto",
        help="Force a specific posting method"
    )
    args = parser.parse_args()

    if args.extract_cookies:
        cookies = try_extract_cookies()
        if cookies:
            print(f"Cookies extracted: {list(cookies.keys())}")
        else:
            print("Cookie extraction failed.")
        return

    if args.check:
        auth = check_auth()
        if auth == "cookies":
            print("Auth: COOKIES (li_at found) — HTTP posting available")
            print(f"Cookie file: {COOKIE_FILE}")
        elif auth == "browser":
            print("Auth: BROWSER SESSION — browser posting available")
            print(f"Profile: {DEFAULT_PROFILE_DIR}")
        else:
            print("Auth: NONE — run --extract-cookies or --setup")
        return

    if args.setup:
        Path(DEFAULT_PROFILE_DIR).mkdir(parents=True, exist_ok=True)
        setup_browser_session(DEFAULT_PROFILE_DIR)
        return

    # Get text
    if args.file:
        text = Path(args.file).read_text(encoding="utf-8").strip()
    elif args.stdin:
        text = sys.stdin.read().strip()
    elif args.text:
        text = args.text
    else:
        parser.error("Provide text via --file, --stdin, --text, or use --setup / --check")
        return

    if not text or len(text) < 5:
        print("ERROR: Post text is too short.", file=sys.stderr)
        sys.exit(1)

    if len(text) > 3000:
        print(f"WARNING: Post is {len(text)} chars — LinkedIn truncates at ~3000.", file=sys.stderr)

    success = post_text(text, method=args.method, headless=not args.headed)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
