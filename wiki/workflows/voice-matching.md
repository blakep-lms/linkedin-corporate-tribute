---
type: workflow
title: Voice Matching & Fingerprint Analysis
description: Technical deep-dive into the voice fingerprint model, statistical style metrics, and phrase bank integration.
tags: [workflow, voice-matching, fingerprint, analysis, nlp]
authority: derived-noncanonical
canonical: false
xtrace_ingest: deny
generated_by: openwiki@0.3.1
source_commit: 21fd375a40bfb025e92e29cf6c7a79f0604a1795
---

# Voice Matching & Fingerprint Analysis

The core innovation of LinkedIn Corporate Tribute is replacing generic templates with **quantitative voice matching**. Instead of relying on a static AI persona, the system builds a mathematical and structural fingerprint of the user's actual past writing.

---

## The Voice Fingerprinting Pipeline

```mermaid
sequenceDiagram
    participant Agent as Agent / User
    participant Harvester as linkedin_harvest.py
    participant Analyzer as voice_fingerprint.py
    participant Output as voice_fingerprint.json
    participant LLM as Authoring Prompt

    Agent->>Harvester: Harvest past posts
    Harvester--Y Agent: posts.jsonl
    Agent->>Analyzer: python voice_fingerprint.py --input posts.jsonl
    Analyzer->>Analyzer: Compute sentence length, vocabulary, emojis, rhythm
    Analyzer--Y Output: Structured JSON fingerprint
    Agent->>LLM: Pass fingerprint + template + event details
    LLM--Y Agent: Voice-matched post variants (x3)
```

---

## Fingerprint Components & Metrics

The `voice_fingerprint.py` analyzer extracts and normalizes the following dimensions:

1. **Syntactic Metrics**:
   - Average sentence length and variance.
   - Paragraph count and average words per paragraph.
   - Use of short punchy one-sentence paragraphs versus dense prose.
2. **Opening & Closing Habits**:
   - How posts begin (e.g., direct statement, first-person narrative, rhetorical question).
   - Closing patterns (e.g., sign-offs, call-to-action, single-word takeaways).
3. **Punctuation & Emoji Profile**:
   - Frequency of exclamation marks, ellipses, and em-dashes.
   - Emoji frequency (none, moderate, heavy) and placement (inline vs. trailing line breaks).
4. **Lexical Tone**:
   - Enthusiasm level (high vs. moderate vs. restrained).
   - Formality level (formal corporate vs. casual peer-to-peer).
   - Humility markers and vulnerability indicators.

---

## Phrase Banks & Anti-Patterns

Referencing `references/phrase_bank.md` and `references/pitfalls.md`, the authoring agent uses the fingerprint to select appropriate building blocks while avoiding soul-crushing corporate cliches.

### Anti-Pattern Filtering
The system explicitly screens out unless specifically validated by the user's fingerprint:
- `"I am humbled and honored to..."` (overused cliche)
- `"Thrilled, humbled, AND excited..."` (emotion stuffing)
- Word fragments as standalone sentences (`"Grateful. Humbled. Excited."`)
- String of generic hashtags at the end of posts.
