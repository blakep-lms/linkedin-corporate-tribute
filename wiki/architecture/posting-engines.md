---
type: architecture
title: Posting Engines & Session Management
description: Detailed technical documentation for linkedin_post.py and x_post.py automated posting mechanisms.
tags: [architecture, posting, linkedin, twitter, session, cookies]
authority: derived-noncanonical
canonical: false
xtrace_ingest: deny
generated_by: openwiki@0.3.1
source_commit: 21fd375a40bfb025e92e29cf6c7a79f0604a1795
---

# Posting Engines & Session Management

Automated post delivery is handled by `linkedin_post.py` and `x_post.py`. Both scripts prioritize speed and reliability by attempting **direct HTTP requests with session cookies** before falling back to interactive Playwright browser sessions or CLI utilities.

---

## Architecture & Fallback Hierarchy

```mermaid
flowchart TD
    A[Post Request: Text / File / Stdin] --> B{Cookies Available?}
    B -->|Yes| C[Post via Direct HTTP / GraphQL API]
    B -->|No| D{Try Cookie Extractor}
    D -->|Success| C
    D -->|Failure| E{X/Twitter: xurl CLI available?}
    E -->|Yes| F[Post via xurl CLI]
    E -->|No| G[Playwright Browser Automation Fallback]
    C -->|Success| H([Post Published Successfully])
    F -->|Success| H
    G -->|Success| H
    C -->|Auth Expired / Error| G
```

---

## 1. LinkedIn Posting Engine (`linkedin_post.py`)

`linkedin_post.py` interfaces directly with LinkedIn's internal web application endpoints without requiring official developer APIs or OAuth credentials.

### Authentication Modes
1. **Cookie Mode (Preferred)**: Uses `li_at` and `JSESSIONID` cookies loaded from `~/.linkedin-corporate-tribute/cookies_linkedin_com.json`.
2. **Setup / Browser Fallback**: Runs `python3 linkedin_post.py --setup`, launching an interactive Playwright browser session for manual login and cookie persistence under `~/.linkedin-corporate-tribute/browser-profile/`.

### HTTP Payload & Headers
When posting via HTTP, the engine constructs requests mirroring the LinkedIn web client:
- Headers: `Cookie: li_at=...; JSESSIONID=...`, custom `User-Agent`, and CSRF token extraction from `JSESSIONID`.
- Endpoint: LinkedIn internal share/post creation APIs.

---

## 2. X/Twitter Posting Engine (`x_post.py`)

`x_post.py` provides three distinct posting pathways:

1. **`xurl` CLI**: If the `xurl` command-line tool is installed and authenticated in the environment, it provides the fastest headless path.
2. **Cookie-Based GraphQL HTTP**: Uses extracted `auth_token` and `ct0` cookies to submit GraphQL `CreateTweet` mutations directly to X's backend endpoints.
3. **Playwright Browser Session**: Uses a persistent browser profile stored at `~/.linkedin-corporate-tribute/x-browser-profile/` to automate tweet composition in a headless browser.

---

## Session Lifecycle & Expiration Handling

- Session cookies (`li_at` for LinkedIn, `auth_token` for X) typically remain valid for several weeks or months.
- When cookies expire (detected via HTTP 401/403 or redirect to login), the user re-authenticates once via `--setup` or re-runs `cookie_extractor.py`.
