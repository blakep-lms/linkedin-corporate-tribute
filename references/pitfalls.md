# Pitfalls — LinkedIn Corporate Tribute

Learned from real end-to-end testing. Read before running any script.

## 1. Playwright `networkidle` hangs on LinkedIn

LinkedIn maintains persistent WebSocket connections (notifications, messaging) that prevent `networkidle` from ever firing. Every `page.goto()` and `page.wait_for_load_state("networkidle")` will time out at 15-30s.

**Fix:** Always use `wait_until="domcontentloaded"` followed by `page.wait_for_timeout(N)` where N is 3000-5000ms. Never use `networkidle` anywhere in LinkedIn automation.

## 2. macOS Keychain blocks headless cookie decryption

`cookie_extractor.py` needs the "Chrome Safe Storage" key from macOS Keychain to decrypt Chrome cookies. The `security find-generic-password -w -s "Chrome Safe Storage"` command triggers a GUI prompt that blocks in headless/terminal contexts. This is a known macOS security feature, not a bug.

**Fix:** When cookie extraction fails with keychain errors, immediately fall back to `python scripts/linkedin_post.py --setup` (browser-based session capture). Playwright can read cookies from the browser context directly — no keychain needed. Do NOT try multiple programmatic workarounds for keychain.

## 3. `pip install` fails on externally-managed Python (Homebrew, PEP 668)

Homebrew Python on macOS rejects `pip install` without `--break-system-packages` or a venv. The error is `error: externally-managed-environment`.

**Fix:** All auto-install code in the scripts uses a two-attempt strategy: try `pip install --user` first, then fall back to `pip install --break-system-packages`. This pattern is already baked into `ensure_playwright()` in all three scripts.

## 4. Voyager API endpoints 404

LinkedIn's internal Voyager API (`/voyager/api/voyagerFeed/...`, `/voyager/api/voyagerIdentity/...`) endpoints change frequently, are undocumented, and return 404 for most caller patterns. The HTTP-based posting path (`post_via_http` and `post_via_share_api` in linkedin_post.py) uses guessed endpoints that do not work as of June 2026.

**Fix:** Use Playwright browser automation for posting, not direct HTTP. The browser path (`post_via_browser`) is the reliable method. Cookie extraction still works for auth — just use the cookies in a browser context, not raw HTTP.

## 5. "Posts" tab shows empty — use "All activity"

LinkedIn's `/recent-activity/posts/` sub-page often redirects to `/articles/` and shows "Nothing to see for now" even when the user has recent posts. The `/recent-activity/` (All activity) page shows everything including posts, comments, reactions, and reposts.

**Fix:** Always harvest from `https://www.linkedin.com/in/USERNAME/recent-activity/` and filter results. Click "All activity" tab if visible.

## 6. "Start a post" is an `<a>` tag, not a `<button>`

The "Start a post" composer trigger on LinkedIn's feed is an `<a>` element, not a `<button>`. CSS selectors using `button:has-text('Start a post')` will fail silently.

**Fix:** The primary selector must be `a:has-text('Start a post')`. Use a multi-selector fallback strategy trying `<a>`, then `<button>`, then `div[role='button']`.

## 7. Python 3.9 type hint incompatibility

`dict | None` and `tuple[bool, str]` union type hints require Python 3.10+. On systems where the default `python3` is 3.9 (common on macOS with Xcode tools), these cause `TypeError` at import time.

**Fix:** All function signatures use bare parameter names without modern union type hints. No `dict | None`, no `tuple[bool, str]`.

## 8. LinkedIn activity scraping noise

When harvesting posts via browser, the `[data-urn*='activity']` selector captures ALL activity types (posts, comments, reactions, reposts). The raw text includes LinkedIn UI chrome: navigation, sidebars, "People you may know", messaging dock.

**Fix:** Filter aggressively: strip lines matching known UI patterns (navigation labels, "Connect" buttons, "Show more", etc.). Require minimum 20 words per post to filter out reactions and short comments. Remove "…more" truncation markers.

## 9. Post "success" without actual publish

The Playwright browser can click the "Post" button and report success, but if the selector matched the wrong button or the modal wasn't fully loaded, the post doesn't actually publish. Always verify by checking the activity feed or looking for LinkedIn's "Post successful" toast confirmation.

**Fix:** After clicking Post, wait 5-8 seconds, then check for the "Post successful" toast/modal. Screenshot the result for visual confirmation.

## 10. Content voice: raw beats polished

When generating posts for users with casual/direct writing styles, overly polished or corporate-safe language feels inauthentic. The user explicitly rejected sanitized versions in favor of raw, direct language. Match the user's actual voice — if they're blunt, be blunt.

**Fix:** When the voice fingerprint shows low formality and moderate/low enthusiasm, lean into the user's actual register. Don't sanitize. The phrase bank's anti-patterns section exists to prevent generic LinkedIn slop, not to censor the user's authentic voice.

## 11. `if __name__ == "main"` missing double underscores

A subtle bug where `if __name__ == "main"` (no double underscores) passes silently — Python doesn't error, but the `main()` call never executes. The script appears to do nothing with no error.

**Fix:** Always use `if __name__ == "__main__"`. Add a lint check to verification scripts that greps for `== "main"` without double underscores.

## 12. Pre-GitHub security audit — scrub before pushing

Before pushing this (or any) skill to a public repo, run a thorough security sweep. The skill handles session cookies — mistakes here leak credentials.

**What to grep:**
- Real names: `grep -rin "yourname\|username" . --include="*.py" --include="*.md"`
- Absolute paths: `grep -rn "/Users/" .`
- Hardcoded tokens: `grep -rn "Bearer \|auth_token.*=\|li_at.*=" .`
- Runtime files: `find . -name "*.json" -o -name "*.jsonl"`
- Real emails: `grep -rn "@.*\.com" .`

**Remove before pushing:**
- `voice_samples/` (user's actual LinkedIn posts)
- `voice_fingerprint.json` (personal voice analysis)
- `cookies_*.json` (session tokens)
- `browser-profile/` (Playwright persistent session)
- `__pycache__/`

**Keep:**
- The X Bearer token in x_post.py is X's public web client token (embedded in x.com JavaScript, same one bird uses). Not personal. Add a comment so auditors don't flag it.
