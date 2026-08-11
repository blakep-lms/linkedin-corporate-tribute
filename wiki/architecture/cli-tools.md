---
type: architecture
title: CLI Tools & Data Capture
description: Technical breakdown of linkedin_harvest.py, voice_fingerprint.py, and cookie_extractor.py.
tags: [architecture, cli, harvest, fingerprint, cookies]
authority: derived-noncanonical
canonical: false
xtrace_ingest: deny
generated_by: openwiki@0.3.1
source_commit: 21fd375a40bfb025e92e29cf6c7a79f0604a1795
---

# CLI Tools & Data Capture

The LinkedIn Corporate Tribute toolkit relies on three core command-line utility scripts located in `/scripts/`:
1. `linkedin_harvest.py`: Captures past LinkedIn posts.
2. `voice_fingerprint.py`: Analyzes writing patterns into a structured fingerprint JSON.
3. `cookie_extractor.py`: Extracts OS-level browser cookies for zero-browser HTTP posting.

---

## 1. LinkedIn Post Harvester (`linkedin_harvest.py`)

`linkedin_harvest.py` supports two primary operational modes: **Browser Mode** and **File Mode**.

```mermaid
sequenceDiagram
    participant User/Agent as CLI / Agent
    participant Harvester as linkedin_harvest.py
    participant Playwright as Playwright Browser
    participant File as Text / Stdin / JSONL

    alt File Mode
        User/Agent->>Harvester: --from-file posts.txt
        Harvester->>File: Read file content
        File--Y Harvester: Raw chunks separated by ---
        Harvester->>User/Agent: Outputs parsed post dictionaries
    else Browser Mode
        User/Agent->>Harvester: --profile-url URL
        Harvester->>Playwright: Launch Chromium (headed)
        Playwright->>Playwright: Navigate to recent-activity/posts/
        Note over Playwright: User logs in if authwall detected
        Playwright--Y Harvester: Scrape post DOM elements
        Harvester->>User/Agent: Save posts to voice_samples/posts.jsonl
    end
```

### Key Functions & Symbols
- `parse_file_posts(filepath: str) -> list[dict]`: Splits local text files by `---` lines or double newlines, filtering out chunks with fewer than 5 words.
- `harvest_browser(profile_url: str, max_posts: int) -> list[dict]`: Automatically installs Playwright if missing, launches a headed Chromium browser instance, navigates to LinkedIn recent activity, and extracts post text.

---

## 2. Voice Fingerprint Analyzer (`voice_fingerprint.py`)

The fingerprint analyzer ingests a corpus of past posts and computes quantitative metrics representing the author's writing style.

### Analyzed Metrics & Features
- **Length & Structure**: Average post length, sentence count, words per sentence, and paragraph rhythm.
- **Opener & Closer Classification**: Categorizes how posts start (e.g., first-person announcement, question, statement) and end.
- **Emoji Usage**: Frequency, distribution, and types of emojis extracted via Unicode regex patterns (`EMOJI_PATTERN`).
- **Tone & Readability**: Approximate syllable count per word (`count_syllables`), lexical variety, and readability heuristics.
- **Signature Phrases**: Identifies repeated multi-word phrases and idiomatic expressions across the corpus.

```json
{
  "metrics": {
    "avg_words_per_post": 85,
    "avg_sentence_length": 14.2,
    "emoji_frequency": "moderate",
    "formality": "casual"
  },
  "openers": ["Life update...", "So, this happened..."],
  "signature_phrases": ["Build great things with great people."]
}
```

---

## 3. Cookie Extractor (`cookie_extractor.py`)

To enable headless, zero-browser automated posting, `cookie_extractor.py` implements OS-level SQLite database querying and keychain decryption.

### Supported Browsers & Keychains
- **Chrome (macOS/Linux/Windows)**: Reads `Cookies` SQLite database, queries the OS keychain for `Chrome Safe Storage` password, derives AES-128-CBC keys via PBKDF2, and decrypts ciphertext cookie values.
- **Firefox (All Platforms)**: Directly reads unencrypted `cookies.sqlite`.
- **Safari (macOS)**: Parses binary cookie storage formats.

### Target Cookies
- **LinkedIn**: `li_at`, `JSESSIONID`, `bcookie`, `bscookie`, `lang`, `lidc`
- **X/Twitter**: `auth_token`, `ct0`, `twid`, `kdt`
