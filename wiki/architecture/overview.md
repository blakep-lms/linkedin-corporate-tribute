---
type: architecture
title: Architecture Overview
description: High-level architectural design, repository structure, and model-agnostic workflow of LinkedIn Corporate Tribute.
tags: [architecture, overview, design, model-agnostic]
authority: derived-noncanonical
canonical: false
xtrace_ingest: deny
generated_by: openwiki@0.3.1
source_commit: 21fd375a40bfb025e92e29cf6c7a79f0604a1795
---

# Architecture Overview

LinkedIn Corporate Tribute is designed as a **model-agnostic, zero-API-key skill** that bridges past professional writing style with new career milestone announcements. It operates entirely via local Python scripts and markdown reference guides, allowing any coding agent (Hermes, Claude Code, Codex, Cursor) or human user to generate authentic professional posts.

## System Boundaries & Philosophy

Unlike traditional enterprise tools requiring OAuth app registrations, developer tokens, or paid third-party APIs, LinkedIn Corporate Tribute leverages **session reuse** and **local behavioral analysis**.

```mermaid
flowchart LR
    subgraph Input Corpus
        A[Past LinkedIn Posts / File]
    end
    
    subgraph Analysis & Generation
        B[voice_fingerprint.py] --> C[voice_fingerprint.json]
        D[Templates & Reference Banks] --> E[Drafting Prompt / Agent]
        C --> E
    end
    
    subgraph Execution & Delivery
        E --> F[linkedin_post.py / x_post.py]
        G[cookie_extractor.py] --> F
    end

    A --> B
    F --> H([LinkedIn / X Feed])
```

### Core Architectural Pillars

1. **Model Agnostic**: No hardcoded dependency on any specific LLM provider. The intelligence resides in the markdown instructions (`SKILL.md`), reference materials (`references/`), and prompt guidelines executed by the host agent.
2. **Zero API Key Requirement**: Bypasses official developer platforms by reusing the user's existing authenticated browser session cookies.
3. **Voice Fingerprinting**: Moves beyond generic templates by quantifying sentence rhythm, lexical diversity, punctuation habits, and emoji frequency from real historical samples.
4. **Resilient Delivery**: Provides fallback mechanisms ranging from high-speed HTTP cookie posting to interactive Playwright browser sessions and CLI tools (`xurl`).

---

## Directory Layout & Component Ownership

| Directory / File | Owning Component | Primary Responsibility |
| :--- | :--- | :--- |
| `SKILL.md` | Skill Bootstrap | Agent entrypoint defining setup, phase execution, and tool orchestration. |
| `scripts/linkedin_harvest.py` | Data Capture | Scrapes profile activity via Playwright or parses manual text blocks. |
| `scripts/voice_fingerprint.py` | Style Analysis | Parses post corpora into statistical style vectors and phrase patterns. |
| `scripts/cookie_extractor.py` | Authentication | Decrypts browser cookie databases (Chrome/Firefox/Safari) using OS keychain. |
| `scripts/linkedin_post.py` | LinkedIn Delivery | Posts to LinkedIn via session cookies or Playwright persistent profile. |
| `scripts/x_post.py` | X/Twitter Delivery | Posts to X via `xurl`, GraphQL HTTP cookies, or Playwright fallback. |
| `templates/` | Authoring Structure | Markdown structural blueprints for promotions, job changes, anniversaries, etc. |
| `references/` | Guidance & Phrase Bank | Corporate vocabulary, anti-patterns, tone calibration, and anatomy rules. |

---

## Security & Trust Boundaries

- **Local Storage**: All session cookies, browser profiles, and voice fingerprints are stored locally under `~/.linkedin-corporate-tribute/`.
- **Credential Isolation**: Cookies are read directly from local browser sqlite databases (`Chrome/Default/Network/Cookies`) using OS keychain decryption keys (`Chrome Safe Storage`). No credentials ever leave the local machine.
- **Scope Compliance**: Follows strict `.openwikiignore` rules, ensuring no private data, environment secrets, or logs are indexed or documented.
