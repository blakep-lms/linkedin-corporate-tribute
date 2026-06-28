# Working End-to-End Posting Sequence

The exact sequence that was proven to work in live testing (June 2026).
Read this if the scripts fail or you need to debug the posting flow.

## Prerequisites

- Python 3.9+ (3.14 tested)
- Playwright installed (`pip install playwright && playwright install chromium`)
- User present for one-time login step

## Step 1: One-time browser session setup

```bash
cd ~/.hermes/skills/social-media/linkedin-corporate-tribute
python3 scripts/linkedin_post.py --setup
```

This opens a VISIBLE Chromium browser. The user logs into LinkedIn manually,
completes any 2FA, and presses Enter in the terminal when they see their feed.

What happens behind the scenes:
- Playwright creates a persistent context at `~/.linkedin-corporate-tribute/browser-profile/`
- After login, the script navigates to `/feed/` to verify the session
- It extracts cookies from the browser context and saves them to `~/.linkedin-corporate-tribute/cookies_linkedin_com.json`
- The browser profile persists for future headless use

**If `--setup` fails with `networkidle` timeout:**
The script already uses `domcontentloaded` + `wait_for_timeout(5000)`. If it still fails, the page may not have loaded at all — check the user's network connection or LinkedIn status.

**If `pip install` fails with externally-managed-environment:**
The `ensure_playwright()` function tries `--user` first, then `--break-system-packages`. Both are in the code. If both fail, the user needs to create a venv manually.

## Step 2: Harvest user's posts (voice capture)

```python
# The /recent-activity/ page (NOT /recent-activity/posts/)
page.goto("https://www.linkedin.com/in/USERNAME/recent-activity/")
```

Key learnings:
- The `/posts/` sub-tab often redirects to `/articles/` and shows "Nothing to see for now" even when posts exist
- The "All activity" tab shows everything: posts, comments, reactions, reposts
- Must scroll 8-10 times with `page.evaluate("window.scrollBy(0, 1500)")` + 2s waits
- The `[data-urn*='activity']` selector captures all activity types
- Filter aggressively: strip LinkedIn UI chrome, require 20+ word minimum per post
- Posts by other people (reposts) will be included — that's OK for voice analysis, they still reflect what the user's feed looks like

## Step 3: Generate voice fingerprint

```bash
python3 scripts/voice_fingerprint.py --input voice_samples/posts.jsonl --output voice_fingerprint.json
```

Works on Python stdlib only — no external deps. Produces JSON with 15+ voice dimensions.

## Step 4: Generate post

The agent reads the fingerprint + templates + phrase bank and generates 3 variants.

Critical voice-matching rules (learned from real iteration):
- Match the user's opening pattern EXACTLY (number/data opener, direct statement, etc.)
- Match paragraph rhythm (many short paragraphs vs single block)
- Use the user's ACTUAL emoji set from the fingerprint, not generic ones
- Do NOT sanitize the user's voice. If they write bluntly, write bluntly.
- Default to RAW on first generation, not the third iteration
- 3 iterations of "more raw / more funny / closer to home" is the typical correction cycle

## Step 5: Post to LinkedIn (browser method — the reliable path)

```bash
python3 scripts/linkedin_post.py --file post.txt --method browser --headed
```

The working sequence inside `post_via_browser()`:
1. Launch persistent context (headless or headed)
2. Navigate to `/feed/` with `wait_until="domcontentloaded"` + 5s wait
3. Find "Start a post" — it's an `<a>` tag, NOT a `<button>`. Selector: `a:has-text('Start a post')`
4. Click it, wait 3s for the modal
5. Find the contenteditable editor: `div[contenteditable='true'][role='textbox']`
6. Click editor, type with `editor.type(text, delay=10)`
7. Verify content was entered (check `editor.inner_text()` length > 5)
8. If typing fails, fall back to clipboard paste: `navigator.clipboard.writeText()` + `Meta+V`
9. Find "Post" button — exact text match, not `:has-text` (too many false positives)
10. Click Post, wait 5-8s
11. Check for "Post successful" toast/modal confirmation
12. Screenshot the result for visual verification

**Why HTTP/Voyager API path fails:**
LinkedIn's Voyager API endpoints (`/voyager/api/voyagerFeedCreate`, `/voyager/api/voyagerPosts`) return 404 for most caller patterns. The endpoints change frequently and are undocumented. Cookie-based HTTP posting was attempted with 3 different endpoint variants — all 404. The browser path is the only reliable method as of June 2026.

## Step 6: Verify the post is live

```python
# Check activity feed
page.goto("https://www.linkedin.com/in/USERNAME/recent-activity/")
# Look for the post text in the first few activity items
```

Note: LinkedIn may take 10-30 seconds to index a new post in the activity feed. The "Post successful" toast is the primary confirmation — don't rely solely on the activity feed appearing immediately.

## Debugging checklist

If posting fails:
1. Is the browser profile still valid? Run `python3 scripts/linkedin_post.py --check`
2. Is the "Start a post" selector finding the element? Try `--headed` to see the browser
3. Did the content actually get typed? Check the screenshot at `~/.linkedin-corporate-tribute/post_error.png`
4. Did the right "Post" button get clicked? There are multiple buttons with "Post" in text — use exact match
5. Is LinkedIn showing a modal/overlay? Close it with `page.keyboard.press("Escape")` before finding the composer
