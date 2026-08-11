---
type: quickstart
title: Quickstart & Navigation
description: Entry point, high-level map, quick reference, and task routing table for LinkedIn Corporate Tribute.
tags: [quickstart, navigation, overview]
authority: derived-noncanonical
canonical: false
xtrace_ingest: deny
generated_by: openwiki@0.3.1
source_commit: 21fd375a40bfb025e92e29cf6c7a79f0604a1795
---

# Quickstart & Navigation

Welcome to the **LinkedIn Corporate Tribute** wiki. This documentation covers the architecture, CLI tools, posting engines, voice fingerprint analyzer, and authoring templates that enable model-agnostic, voice-matched professional posts without API keys or platform lock-in.

## High-Level System Map

```mermaid
graph TD
    A[User / Agent] -->|1. Harvest Past Posts| B[scripts/linkedin_harvest.py]
    A -->|2. Build Voice Fingerprint| C[scripts/voice_fingerprint.py]
    A -->|3. Select Template & Draft| D[templates/*.md & references/*]
    A -->|4. Post via Session Cookies| E[scripts/linkedin_post.py / x_post.py]
    
    subgraph Credential Extraction
    F[scripts/cookie_extractor.py] -->|OS Keychain / Browser DB| E
    end
```

## Core Concepts & Pages

- **Architecture Overview**: Learn about the model-agnostic, pure markdown + Python design in [Architecture Overview](architecture/overview.md).
- **CLI Tools**: Explore data harvesting and voice analysis in [CLI Tools](architecture/cli-tools.md).
- **Posting Engines**: Understand browserless HTTP posting and session cookie management in [Posting Engines](architecture/posting-engines.md).
- **Voice Matching**: Master the quantitative voice fingerprint analysis in [Voice Matching Workflow](workflows/voice-matching.md).
- **Templates & Guidance**: Review post structures and professional tone guidelines in [Templates & Guidance](workflows/templates-and-guidance.md).

## Task Routing Table

| Engineering Intent / Change Area | Owning Page | Key Entrypoints & Symbols | Focused Tests / Validation | Minimal Validation Command |
| :--- | :--- | :--- | :--- | :--- |
| **Post Capture / Scraping** | [CLI Tools](architecture/cli-tools.md) | `scripts/linkedin_harvest.py`, `parse_file_posts()`, `harvest_browser()` | Manual file parsing & Playwright DOM selector verification | `python3 scripts/linkedin_harvest.py --from-file -` |
| **Voice Analysis & Metrics** | [Voice Matching](workflows/voice-matching.md) | `scripts/voice_fingerprint.py`, `load_posts()`, `split_sentences()` | Statistical metrics extraction over JSONL/text corpora | `python3 scripts/voice_fingerprint.py --input voice_samples/posts.jsonl` |
| **Zero-Browser Cookie Extraction** | [Posting Engines](architecture/posting-engines.md) | `scripts/cookie_extractor.py`, `get_chrome_key_macos()`, `decrypt_chrome_cookie_macos()` | SQLite cookie querying & OS keychain decryption | `python3 scripts/cookie_extractor.py --domain linkedin.com` |
| **LinkedIn Automated Posting** | [Posting Engines](architecture/posting-engines.md) | `scripts/linkedin_post.py`, `post_via_http()`, `load_cookies()` | HTTP API payload construction & session cookie validation | `python3 scripts/linkedin_post.py --check` |
| **X/Twitter Automated Posting** | [Posting Engines](architecture/posting-engines.md) | `scripts/x_post.py`, `try_xurl()`, `post_via_graphql()` | xurl CLI execution & GraphQL request formatting | `python3 scripts/x_post.py --check` |
| **Post Authoring & Templates** | [Templates & Guidance](workflows/templates-and-guidance.md) | `templates/*.md`, `references/phrase_bank.md` | Markdown structural validation & anti-pattern checks | Review via markdown viewer or agent prompt |

## Backlog & Scope Boundaries

- **Official Upstream**: LMS-Vault owner `silas/products/linkedin-corporate-tribute` remains canonical project authority.
- **External Dependencies**: Playwright (optional browser automation), cryptography (cookie decryption), and OS keychain utilities (`security` on macOS).
- **Unverified Runtime State**: Automated posting endpoints rely on internal LinkedIn and X web APIs (`CreatePost`, GraphQL Tweet creation) which are present in tracked source but subject to upstream platform changes; runtime verified only against active local browser sessions.
