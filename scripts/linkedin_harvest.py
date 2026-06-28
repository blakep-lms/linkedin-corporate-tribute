#!/usr/bin/env python3
"""
LinkedIn Post Harvester
Captures recent LinkedIn posts from a user's profile or from a manually pasted text file.

Two modes:
  1. Browser mode: Opens a browser to the user's LinkedIn activity page and scrapes posts.
     Requires Playwright (auto-installs on first run).
  2. File mode: Reads posts from a text file (one post per --- separated block).

Usage:
  python linkedin_harvest.py --profile-url "https://linkedin.com/in/USERNAME"
  python linkedin_harvest.py --from-file past_posts.txt
  python linkedin_harvest.py --from-file -    # read from stdin
"""

import argparse
import json
import re
import sys
from pathlib import Path


def parse_file_posts(filepath: str) -> list[dict]:
    """Parse posts from a text file. Posts separated by --- on its own line, or double newlines."""
    if filepath == "-":
        text = sys.stdin.read()
    else:
        p = Path(filepath)
        if not p.exists():
            print(f"ERROR: File not found: {filepath}", file=sys.stderr)
            sys.exit(1)
        text = p.read_text(encoding="utf-8")

    # Split on --- separator
    if "\n---\n" in text or "\n---" in text:
        chunks = re.split(r"\n---\n?", text)
    else:
        # Split on double newline (paragraph break)
        chunks = text.split("\n\n")

    posts = []
    for chunk in chunks:
        chunk = chunk.strip()
        if not chunk or len(chunk.split()) < 5:
            continue
        posts.append({"text": chunk, "source": "manual"})

    return posts


def harvest_browser(profile_url: str, max_posts: int = 15) -> list[dict]:
    """Open browser and scrape recent posts from LinkedIn profile activity page."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright not found. Installing...")
        import subprocess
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

    # Normalize URL
    if not profile_url.startswith("http"):
        profile_url = "https://" + profile_url

    # Ensure we go to the activity page
    if "/in/" in profile_url and "recent-activity" not in profile_url:
        profile_url = profile_url.rstrip("/") + "/recent-activity/posts/"

    posts = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
        )
        page = context.new_page()

        print(f"Navigating to: {profile_url}")
        page.goto(profile_url, wait_until="networkidle", timeout=30000)

        # Wait for user to log in if needed
        if "login" in page.url or "authwall" in page.url:
            print("\n" + "=" * 60)
            print("LinkedIn login required.")
            print("Please log in in the browser window, then press Enter here.")
            print("=" * 60)
            input()
            # Navigate again after login
            page.goto(profile_url, wait_until="networkidle", timeout=30000)

        # Scroll to load posts
        print("Scrolling to load posts...")
        for i in range(max_posts * 2):
            page.evaluate("window.scrollBy(0, 800)")
            page.wait_for_timeout(1500)

        # Extract post text
        feed_items = page.query_selector_all("[data-urn*='activity'], .feed-shared-update-v2, .occludable-update")

        if not feed_items:
            # Try alternative selectors
            feed_items = page.query_selector_all("div.feed-shared-update-v2__description, div.update-components-text")

        for item in feed_items:
            try:
                # Try multiple selectors for post text
                text_el = item.query_selector(
                    ".feed-shared-update-v2__description, "
                    ".update-components-text, "
                    ".feed-shared-inline-show-more-text, "
                    "[dir='ltr']"
                )
                if text_el:
                    post_text = text_el.inner_text().strip()
                    if post_text and len(post_text.split()) >= 5:
                        # Clean up LinkedIn UI text
                        post_text = re.sub(r"\n{3,}", "\n\n", post_text)
                        posts.append({"text": post_text, "source": "browser"})
            except Exception:
                continue

        browser.close()

    return posts[:max_posts]


def main():
    parser = argparse.ArgumentParser(
        description="Harvest LinkedIn posts from a profile or text file."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--profile-url", "-u",
        help="LinkedIn profile URL (e.g., https://linkedin.com/in/username)"
    )
    group.add_argument(
        "--from-file", "-f",
        help="Path to text file with posts (one per --- separated block), or - for stdin"
    )
    parser.add_argument("--max-posts", "-n", type=int, default=15, help="Max posts to harvest (browser mode)")
    parser.add_argument(
        "--output", "-o",
        default="voice_samples/posts.jsonl",
        help="Output JSONL file path"
    )
    args = parser.parse_args()

    if args.from_file:
        print(f"Parsing posts from file: {args.from_file}")
        posts = parse_file_posts(args.from_file)
    else:
        print(f"Harvesting posts from: {args.profile_url}")
        posts = harvest_browser(args.profile_url, args.max_posts)

    if not posts:
        print("ERROR: No posts found.", file=sys.stderr)
        sys.exit(1)

    # Ensure output directory exists
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with open(out_path, "w", encoding="utf-8") as f:
        for post in posts:
            f.write(json.dumps(post, ensure_ascii=False) + "\n")

    print(f"\nHarvested {len(posts)} posts → {out_path}")

    # Preview
    print("\n--- Preview ---")
    for i, post in enumerate(posts[:3], 1):
        preview = post["text"][:200].replace("\n", " ")
        print(f"  [{i}] {preview}...")


if __name__ == "__main__":
    main()
