---
type: workflow
title: Templates & Authoring Guidance
description: Structural templates for promotions, job changes, anniversaries, gratitude, project launches, and layoffs.
tags: [workflow, templates, authoring, guidance, corporate]
authority: derived-noncanonical
canonical: false
xtrace_ingest: deny
generated_by: openwiki@0.3.1
source_commit: 21fd375a40bfb025e92e29cf6c7a79f0604a1795
---

# Templates & Authoring Guidance

To maintain structure and professional relevance, LinkedIn Corporate Tribute provides markdown templates in `/templates/` paired with comprehensive authoring guidelines in `/references/`.

---

## Available Post Templates

| Template File | Career Event | Key Structural Elements |
| :--- | :--- | :--- |
| `promotion.md` | Internal Promotion | Opening announcement, role transition context, specific mentor gratitude, forward look. |
| `job_change.md` | Company Transition | Reflection on past tenure, gratitude to colleagues, teaser for new adventure. |
| `anniversary.md` | Work Anniversary | Multi-year evolution, key lessons learned, people who shaped the journey. |
| `gratitude.md` | Team / Peer Recognition | Spotlighting specific teammates, highlighting collaborative wins, humility. |
| `project_launch.md` | Product / Feature Ship | Problem statement, shipping energy, customer impact, team credit. |
| `layoff.md` | Layoff / Open-to-Work | Transparent context, skills highlight, gracious sign-off, network call-to-action. |

---

## Anatomy of a Successful LinkedIn Post

As documented in `references/post_anatomy.md`, high-performing professional posts follow a precise psychological arc:

```mermaid
stateDiagram-v2
    [*] --> Hook: The First 2 Lines (Mobile Preview)
    Hook --> Context: The Journey / Story
    Context --> Value: Key Win / Lesson Learned
    Value --> Gratitude: Naming Real People
    Gratitude --> ForwardLook: What's Next
    ForwardLook --> [*]: Clean Sign-off (Optional Tags)
```

1. **The Hook**: Must capture attention within the 3-line mobile preview truncation window without resorting to clickbait.
2. **The Context**: Establishes timelines, transitions, and the human story behind the metric.
3. **The Gratitude**: Names specific individuals rather than generic departments, citing concrete actions or mentorship.
4. **The Forward Look**: Expresses genuine excitement about upcoming challenges or focus areas.
5. **The Sign-off**: Concludes cleanly in alignment with the user's voice fingerprint.
