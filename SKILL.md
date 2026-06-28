---
name: linkedin-corporate-tribute
title: "LinkedIn Corporate Tribute — Voice-Matched Corporate Post Generator"
description: "Generate voice-matched LinkedIn corporate posts (promotions, job changes, anniversaries, gratitude posts) that read like the user actually wrote them. Model-agnostic — works with any coding agent that reads markdown and runs Python."
version: 1.0.0
author: Open Source
license: MIT
platforms: [macos, linux, windows]
metadata:
  hermes:
    tags: [linkedin, corporate, social-media, voice-matching, career, promotion, tribute]
    category: social-media
    requires_toolsets: []
---

# LinkedIn Corporate Tribute

Generate LinkedIn posts that sound like the user wrote them — for promotions, job changes, work anniversaries, project launches, and those "thank you to the team" gratitude posts everyone needs to write but dreads.

The skill captures the user's actual LinkedIn voice from their past posts, then generates new posts in that voice for any career event.

## Why this exists

Every professional needs to post corporate milestones on LinkedIn. Most people:
1. Procrastinate because they don't know what to say
2. Copy a template that sounds nothing like them
3. Spend 30 minutes editing and still feel it's "not quite right"

This skill fixes that by learning how the person actually writes, then generating in their voice.

## Model agnostic — works anywhere

This skill is pure markdown + Python scripts. Any agent that can:
- Read markdown files
- Run Python 3.8+
- Execute shell commands

...can use this skill. Tested with Hermes, Claude Code, Codex, Cursor. The agent reads SKILL.md, follows the workflow, runs the scripts, and produces the post.

No API keys, no proprietary integrations, no lock-in.

## Phase 0: Agent setup instructions (automatic)

When a user gives an agent this skill (via GitHub link or cloned folder), the agent MUST run Phase 0 automatically before anything else. The agent handles all of this — the user should not need to manually install anything.

### Step 1: Verify Python

```bash
python3 --version
```

If Python 3.8+ is not found, tell the user to install it:
- macOS: `brew install python@3.14`
- Linux: `sudo apt install python3` or equivalent
- Windows: Download from python.org

### Step 2: Install dependencies

The agent should run this automatically:

```bash
pip3 install --user playwright cryptography 2>/dev/null || pip3 install --break-system-packages playwright cryptography
python3 -m playwright install chromium
```

Note: On macOS with Homebrew Python, `--break-system-packages` may be needed. Try `--user` first.

### Step 3: Create the skill directory

The agent should know where its own skills live. If the skill was given via GitHub link and isn't already in the agent's skills folder, the agent should:

```bash
# Hermes: ~/.hermes/skills/social-media/linkedin-corporate-tribute/
# Claude Code: .claude/skills/ or project .skills/
# Cursor: just read from wherever it was cloned
git clone https://github.com/blakep-lms/linkedin-corporate-tribute.git <skill-dir>
```

### Step 4: One-time LinkedIn login

The agent CANNOT do this step — it requires the user. The agent should:

1. Tell the user: "I need you to log into LinkedIn once so I can capture your session."
2. Run the setup script:
   ```bash
   cd <skill-dir> && python3 scripts/linkedin_post.py --setup
   ```
3. This opens a browser window. The user logs into LinkedIn, completes any 2FA, and presses Enter in the terminal when they see their feed.
4. The session is saved automatically. The user never needs to do this again unless cookies expire (weeks/months).

### Step 5: Harvest posts and build voice fingerprint

The agent runs both automatically:

```bash
cd <skill-dir>
python3 scripts/linkedin_harvest.py --profile-url "https://linkedin.com/in/USERNAME"
python3 scripts/voice_fingerprint.py --input voice_samples/posts.jsonl --output voice_fingerprint.json
```

If the user doesn't know their LinkedIn URL, the agent can find it by navigating to their profile via the browser session.

### Step 6: Ready

The agent confirms: "Voice captured. Tell me what happened (promotion, job change, layoff, etc.) and I'll generate posts in your voice."

**The user experience should be:** give the GitHub link to your agent, say "set this up," follow one prompt to log into LinkedIn, and you're done.

## Prerequisites

- Python 3.8+ on PATH
- The user's LinkedIn profile accessible (either logged-in browser session or manually exported post history)
- For auto-harvest: a Chromium browser installed (Playwright will be installed on first run)

## Workflow — 4 phases

### Phase 1: Capture voice (first run, ~5 minutes)

The user needs 5-10 of their recent LinkedIn posts as raw text. Two paths:

**Path A — Auto-harvest (preferred):**
1. Run: `python scripts/linkedin_harvest.py --profile-url "https://linkedin.com/in/USERNAME"`
2. The script opens a browser, navigates to the profile's activity page, scrolls, and extracts recent post text.
3. User solves any LinkedIn login/auth in the browser window if prompted.
4. Output: `voice_samples/posts.jsonl`

**Path B — Manual paste:**
1. User copies 5-10 of their recent LinkedIn posts into a text file, one per line or separated by `---`.
2. Run: `python scripts/linkedin_harvest.py --from-file past_posts.txt`
3. Output: `voice_samples/posts.jsonl`

**Path C — Just paste inline:**
If the agent has the posts in conversation context already, skip file creation and go straight to Phase 2 with the raw text.

### Phase 2: Analyze voice (~10 seconds)

1. Run: `python scripts/voice_fingerprint.py --input voice_samples/posts.jsonl --output voice_fingerprint.json`
2. The script analyzes:
   - Average post length (words, sentences, paragraphs)
   - Sentence structure (avg words/sentence, fragment ratio)
   - Opening line patterns (how they start posts)
   - Closing line patterns (how they end posts)
   - Emoji usage (frequency, types, placement)
   - Hashtag patterns
   - Mentions (@person, @company frequency)
   - Tone markers (enthusiasm level, formality, humility patterns)
   - Paragraph rhythm (1-liners vs blocks, line breaks)
   - Signature phrases or words they reuse
3. Output: `voice_fingerprint.json` — structured voice profile

### Phase 3: Generate post (~5 seconds)

1. Tell the agent:
   - **Event type**: promotion, job change, anniversary, gratitude, project launch, layoff/career pivot
   - **Key details**: company, role, team members to thank, specific achievements, duration
   - **Tone**: celebration, humble, excited, reflective (or "match my usual tone")
2. The agent reads `voice_fingerprint.json` + `templates/` + `references/phrase_bank.md`
3. The agent generates 3 variants in the user's voice
4. Output: 3 post options, each matching the user's:
   - Post length and paragraph rhythm
   - Opening and closing patterns
   - Emoji style
   - Sentence structure and vocabulary level
   - Mention/tag patterns

### Phase 4: Review and post

1. User picks a variant (or asks for edits/merges)
2. Agent applies edits
3. **Two posting modes:**

**Manual mode (default):** The user copies the final text and posts it themselves. Takes 10 seconds.

**Auto-post mode:** The agent posts directly to LinkedIn and/or X using the auto-posting scripts. No human in the loop after one-time setup.

### Phase 4b: Auto-posting (cookie-based or browser)

The skill supports **three auth tiers**, tried in priority order:

**Tier 1 — Cookie extraction (preferred, no browser process):**
Reverse-engineered from steipete/bird's approach. Extracts session cookies directly from Chrome/Firefox's encrypted cookie database.
- `python scripts/cookie_extractor.py --domain linkedin.com --save`
- `python scripts/cookie_extractor.py --domain x.com --save`
- Cookies saved to `~/.linkedin-corporate-tribute/cookies_linkedin_com.json` (chmod 600)
- Posting then uses direct HTTP calls to LinkedIn/X APIs — no browser, no Playwright, milliseconds fast
- LinkedIn key cookies: `li_at`, `JSESSIONID`
- X key cookies: `auth_token`, `ct0`

**Tier 2 — xurl CLI (X only):**
- If `xurl` is installed and authenticated, uses that automatically

**Tier 3 — Persistent browser session (fallback):**
- `python scripts/linkedin_post.py --setup` — one-time login in visible browser
- Session persists in `~/.linkedin-corporate-tribute/browser-profile/`
- Used when cookie extraction fails or `cryptography` isn't installed

**Posting commands:**
```bash
# LinkedIn
python scripts/linkedin_post.py --file post.txt        # tries cookies → browser
python scripts/linkedin_post.py --check                 # check auth status
python scripts/linkedin_post.py --extract-cookies       # extract from Chrome/Firefox

# X/Twitter
python scripts/x_post.py --file post.txt               # tries xurl → cookies → browser
python scripts/x_post.py --check                        # check all methods
```

**Why cookie extraction over OAuth APIs:**
- LinkedIn's posting API is restricted to approved Partner apps
- X's API costs $100/month for basic posting
- Cookie extraction works with ANY account, no API keys, no cost
- Same approach proven by steipete/bird (X) and browser-cli tools
- Trade-off: cookies expire (weeks/months) — re-run `--extract-cookies` or `--setup`

**Full one-command pipeline:**
```bash
# One-time setup
python scripts/cookie_extractor.py --domain linkedin.com --save
python scripts/cookie_extractor.py --domain x.com --save

# Every time after
python scripts/voice_fingerprint.py --input voice_samples/posts.jsonl
# Agent generates post → writes to post.txt
python scripts/linkedin_post.py --file post.txt
python scripts/x_post.py --file post.txt
# Done. Posted to both platforms, zero human interaction, no browser process.
```

## Post types supported

| Type | When to use |
|---|---|
| `promotion` | Internal promotion or title change |
| `job_change` | New company, new role |
| `anniversary` | Work anniversary at current company |
| `gratitude` | Thanking team/mentor/leader |
| `project_launch` | Shipping a project/product |
| `layoff` | Layoff / open-to-work announcement |
| `career_pivot` | Changing careers/industries |
| `milestone` | Hitting a number (years, deals, revenue, team size) |

See `templates/` for the structural template of each type. The `layoff` type also has a dedicated phrase bank at `references/layoff_phrase_bank.md`.

## Voice fingerprint fields

The `voice_fingerprint.json` contains these fields. The agent uses ALL of them when generating:

```json
{
  "avg_post_length_words": 150,
  "avg_sentences_per_post": 7,
  "avg_words_per_sentence": 12,
  "fragment_ratio": 0.3,
  "opening_patterns": ["Question", "Bold statement", "Quote"],
  "closing_patterns": ["Forward-looking statement", "Thank you", "Call to action"],
  "emoji_usage": {
    "frequency": "moderate",
    "avg_per_post": 2,
    "types": ["🚀", "💡", "🙌"],
    "placement": "end_of_paragraph"
  },
  "hashtag_style": "none",
  "mention_frequency": "high",
  "tone": {
    "formality": "casual-professional",
    "enthusiasm": "moderate-high",
    "humility": "high",
    "humor": "low"
  },
  "paragraph_style": "short_blocks_with_line_breaks",
  "signature_phrases": ["couldn't have done it without", "thrilled to share"],
  "vocabulary_level": "accessible-professional"
}
```

## File map

```
linkedin-corporate-tribute/
├── SKILL.md                          # this file — the workflow
├── scripts/
│   ├── linkedin_harvest.py           # Phase 1: capture posts from LinkedIn or file
│   ├── voice_fingerprint.py          # Phase 2: analyze voice into fingerprint
│   ├── cookie_extractor.py           # Phase 4b: extract session cookies from Chrome/Firefox
│   ├── linkedin_post.py              # Phase 4b: post to LinkedIn (HTTP+cookie or browser)
│   ├── x_post.py                     # Phase 4b: post to X/Twitter (xurl, HTTP+cookie, or browser)
│   └── requirements.txt              # Python deps (stdlib for fingerprint, cryptography/playwright for posting)
├── templates/
│   ├── promotion.md                  # structural template for promotion posts
│   ├── job_change.md                 # structural template for job change posts
│   ├── anniversary.md                # structural template for anniversary posts
│   ├── gratitude.md                  # structural template for gratitude posts
│   ├── project_launch.md             # structural template for project launch posts
│   └── layoff.md                     # structural template for layoff / open-to-work posts
├── references/
│   ├── phrase_bank.md                # corporate phrase library
│   ├── layoff_phrase_bank.md         # layoff-specific vocabulary and guidance
│   ├── post_anatomy.md               # anatomical breakdown of a LinkedIn post
│   ├── voice_analysis_guide.md       # how to read and apply a voice fingerprint
│   ├── working-posting-sequence.md   # the exact step-by-step that works (proven June 2026)
│   └── pitfalls.md                   # technical pitfalls from real end-to-end testing
└── voice_samples/                    # created at runtime, gitignored
    └── posts.jsonl                   # harvested posts
```

## Agent instructions — how to generate

When the user asks for a LinkedIn post:

1. **Check for voice fingerprint.** If `voice_fingerprint.json` exists in the skill dir, load it. If not, run Phase 1 + 2 first.
2. **Read the event details.** Ask for: event type, company, role, who to thank, any specifics.
3. **Load the matching template** from `templates/`.
4. **Load the phrase bank** from `references/phrase_bank.md`.
5. **Generate 3 variants** that match the voice fingerprint. Each must:
   - Match average post length ±20%
   - Use the user's opening pattern
   - Use the user's closing pattern
   - Match emoji style exactly
   - Match paragraph rhythm
   - Include appropriate mentions/tags
6. **Present the 3 variants** and let the user pick.
7. **Iterate** if asked. Common edits: make it shorter, more humble, more excited, add specific person, remove emoji.
8. **Post after explicit approval.** The user reviews and approves the text, THEN the auto-post script runs. Never generate and post in one step.

## Important guardrails

- **Never fabricate achievements.** Only include details the user provided.
- **Never invent quotes from colleagues.** Only mention real people the user named.
- **Never auto-post without explicit review.** The user always reads and approves the final text before the auto-post script runs. The scripts post what the user approved — they don't generate and post in one step.
- **Respect the voice.** If the user never uses hashtags, don't add them. If they use 5 emojis per post, match that. The voice fingerprint is the law.
- **LinkedIn limits:** Posts over 3,000 characters get truncated in feed. Keep under 2,500 for full visibility.
- **Browser sessions are local.** The persistent profile lives in `~/.linkedin-corporate-tribute/` — it's tied to this machine, not cloud. If the user switches machines, they run --setup again.
- **Session expiry.** LinkedIn/X sessions expire eventually (weeks to months). If auto-post fails, run `--check` to verify, then `--setup` to re-auth.

## Quick start (for any agent reading this)

```
# First run — capture voice
python scripts/linkedin_harvest.py --from-file my_posts.txt
python scripts/voice_fingerprint.py --input voice_samples/posts.jsonl --output voice_fingerprint.json

# Then ask the agent: "Write me a LinkedIn post about my promotion to Senior SDR at Acme Corp"
```

## Pitfalls — read before running scripts

See `references/pitfalls.md` for the full list with fixes. Key ones:

1. **Playwright `networkidle` hangs on LinkedIn** — always use `wait_until="domcontentloaded"` + `page.wait_for_timeout()`. LinkedIn's persistent connections prevent `networkidle` from firing.
2. **macOS Keychain blocks headless cookie decryption** — if `cookie_extractor.py` fails, immediately fall back to `--setup` browser path. Do NOT try multiple programmatic workarounds for keychain.
3. **pip install fails on externally-managed Python** — all auto-install code uses `--user` then `--break-system-packages` fallback.
4. **Voyager API 404s** — use Playwright to scrape `/recent-activity/` (All activity tab), NOT the `/posts/` sub-tab which often shows empty.
5. **"Posts" tab empty** — some profiles redirect `/posts/` to `/articles/`. Always harvest from `/recent-activity/` and filter.

## Agent workflow guidance

When testing the skill with a user for the first time:
- Go directly to `--setup` browser path if cookie extraction hits keychain. Do not try multiple workarounds.
- One prompt, one path. If something fails, fix it and give the user ONE command to run. Do not enumerate 8 different options.
- The user is the one who needs to interact with login windows — give them the single command, wait for their paste of the result.

## Verification checklist

- [ ] Voice fingerprint exists and was loaded
- [ ] 3 variants generated, each matching voice fingerprint
- [ ] Post length within fingerprint range
- [ ] No fabricated achievements or fake quotes
- [ ] User reviewed and approved before posting
- [ ] Final post is plain text the user can copy-paste
