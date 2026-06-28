# LinkedIn Corporate Tribute

Generate voice-matched LinkedIn corporate posts — promotions, job changes, anniversaries, gratitude posts — that actually sound like you wrote them.

## The problem

Every professional needs to post career milestones on LinkedIn. Most people either procrastinate, copy a template that sounds nothing like them, or spend 30 minutes editing and still feel it's "not quite right."

This skill fixes that by learning how YOU actually write, then generating new posts in your voice for any career event.

## How it works

1. **Capture** — Feed it 5-10 of your recent LinkedIn posts (auto-harvest from your profile or paste manually)
2. **Analyze** — The voice fingerprint analyzer extracts your writing patterns: sentence length, emoji style, opening/closing patterns, tone, paragraph rhythm, signature phrases
3. **Generate** — Tell it the event (promotion, job change, anniversary, layoff) and key details. It generates 3 variants in your voice.
4. **Post** — Review the post, then either copy-paste manually OR use the auto-posting scripts to post directly to LinkedIn and X/Twitter.

## Model agnostic

Pure markdown + Python. Works with any coding agent:
- Hermes
- Claude Code
- Codex
- Cursor
- Or just run the scripts directly from terminal

No API keys. No LinkedIn OAuth. No proprietary integrations. No lock-in.

## Quick start

```bash
# 1. Save your recent LinkedIn posts to a text file (one per --- separated block)
# 2. Harvest them into structured format
python scripts/linkedin_harvest.py --from-file my_posts.txt

# 3. Generate your voice fingerprint
python scripts/voice_fingerprint.py --input voice_samples/posts.jsonl --output voice_fingerprint.json

# 4. Ask your agent: "Write me a LinkedIn post about my promotion to Senior SDR at Acme Corp"
```

## What's in the box

```
├── SKILL.md                         # The workflow — any agent reads this
├── scripts/
│   ├── linkedin_harvest.py          # Capture posts (browser or file)
│   ├── voice_fingerprint.py         # Analyze voice → JSON fingerprint
│   ├── linkedin_post.py             # Auto-post to LinkedIn (persistent browser session)
│   ├── x_post.py                    # Auto-post to X/Twitter (xurl or browser session)
│   └── requirements.txt             # Python deps
├── templates/                       # Structural templates for each post type
│   ├── promotion.md
│   ├── job_change.md
│   ├── anniversary.md
│   ├── gratitude.md
│   ├── project_launch.md
│   └── layoff.md                    # Layoff / open-to-work posts
└── references/                      # Agent reads these during generation
    ├── phrase_bank.md               # Corporate vocabulary (with anti-patterns)
    ├── layoff_phrase_bank.md        # Layoff-specific vocabulary and guidance
    ├── post_anatomy.md              # How a LinkedIn post works mechanically
    └── voice_analysis_guide.md      # How to apply the fingerprint
```

## Voice fingerprint fields

The analyzer captures:
- Average post length, sentence count, words per sentence
- Paragraph rhythm and structure
- Opening and closing patterns (how you start/end posts)
- Emoji usage (frequency, types, placement)
- Tone (enthusiasm, humility, humor, formality levels)
- Vocabulary level and readability score
- Signature phrases you reuse across posts
- Mention and hashtag patterns

## Auto-posting (optional)

The skill includes scripts that post directly to LinkedIn and X/Twitter using persistent browser sessions. Log in once (headed browser), then future posts run headlessly — no human in the loop.

- LinkedIn: `python scripts/linkedin_post.py --setup` (one-time), then `--file post.txt`
- X/Twitter: `python scripts/x_post.py --setup` (one-time) or use `xurl` CLI if installed
- Sessions persist locally in `~/.linkedin-corporate-tribute/browser-profile/`
- No API keys needed — uses the same browser session you'd use manually
- Re-auth needed every few weeks/months when sessions expire

## Requirements

- Python 3.8+
- (Optional) Playwright for browser-based post harvesting — auto-installs on first run

## License

MIT
