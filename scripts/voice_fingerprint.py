#!/usr/bin/env python3
"""
LinkedIn Voice Fingerprint Analyzer
Analyzes a set of LinkedIn posts and produces a structured voice fingerprint.

Usage:
  python voice_fingerprint.py --input voice_samples/posts.jsonl --output voice_fingerprint.json
  python voice_fingerprint.py --input posts.jsonl  # defaults to voice_fingerprint.json
"""

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path


def load_posts(path: str) -> list[str]:
    """Load posts from a JSONL file (one JSON object per line with 'text' field) or raw text file."""
    p = Path(path)
    if not p.exists():
        print(f"ERROR: Input file not found: {path}", file=sys.stderr)
        sys.exit(1)

    posts = []
    text = p.read_text(encoding="utf-8").strip()

    # Try JSONL first
    if text.endswith("}") or "\n{" in text:
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if isinstance(obj, dict) and "text" in obj:
                    posts.append(obj["text"])
                elif isinstance(obj, str):
                    posts.append(obj)
            except json.JSONDecodeError:
                # Not JSON, treat as raw text
                posts.append(line)
    else:
        # Raw text mode — split on --- separator or double newlines
        if "---" in text:
            chunks = text.split("---")
        else:
            chunks = text.split("\n\n")
        posts = [c.strip() for c in chunks if c.strip()]

    # Filter out empty or very short posts
    posts = [p for p in posts if len(p.split()) >= 5]
    return posts


def split_sentences(text: str) -> list[str]:
    """Split text into sentences."""
    # Remove emoji for sentence splitting
    clean = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF]", "", text)
    # Split on sentence-ending punctuation followed by space/newline
    sentences = re.split(r"[.!?]+[\s\n]+", clean)
    return [s.strip() for s in sentences if s.strip() and len(s.split()) >= 2]


EMOJI_PATTERN = re.compile(
    "["
    "\U0001F600-\U0001F64F"  # emoticons
    "\U0001F300-\U0001F5FF"  # symbols & pictographs
    "\U0001F680-\U0001F6FF"  # transport & map symbols
    "\U0001F1E0-\U0001F1FF"  # flags
    "\U0001F900-\U0001F9FF"  # supplemental symbols
    "\U0001FA70-\U0001FAFF"  # extended symbols
    "\u2600-\u27BF"          # misc symbols
    "]",
    flags=re.UNICODE,
)


def extract_emojis(text: str) -> list[str]:
    """Extract individual emoji characters (not runs)."""
    return EMOJI_PATTERN.findall(text)


def count_syllables(word: str) -> int:
    """Approximate syllable count for readability."""
    word = word.lower().strip(".,!?;:\"'")
    if not word:
        return 0
    # Simple heuristic
    count = len(re.findall(r"[aeiouy]+", word))
    if word.endswith("e") and count > 1:
        count -= 1
    return max(count, 1)


def classify_opening(text: str) -> str:
    """Classify how a post opens."""
    first_line = text.strip().split("\n")[0].strip()
    first_20 = first_line[:80].lower()

    if first_line.endswith("?"):
        return "Question"
    if first_line.startswith('"') or first_line.startswith("'"):
        return "Quote"
    if re.match(r"^(i['']m|i am|i was|i just|i couldn|thrilled|excited|honored|proud|happy|delighted)", first_20):
        return "First-person announcement"
    if re.match(r"^(today|this week|this month|yesterday|after|it['']s|here['']s|some news)", first_20):
        return "Context-setting"
    if re.match(r"^(thank|shoutout|big thanks|huge thanks|so grateful)", first_20):
        return "Gratitude opener"
    if re.match(r"^\d", first_line):
        return "Number/data opener"
    if first_line.isupper():
        return "Bold statement"
    return "Direct statement"


def classify_closing(text: str) -> str:
    """Classify how a post closes."""
    lines = [l.strip() for l in text.strip().split("\n") if l.strip()]
    if not lines:
        return "None"
    last = lines[-1][:120].lower()

    if re.search(r"(thank|grateful|appreciate)", last):
        return "Thank you"
    if re.search(r"(excited|looking forward|can['']t wait|stay tuned|here['']s to)", last):
        return "Forward-looking statement"
    if re.search(r"(what about you|how do you|let me know|share your|drop a)", last):
        return "Call to action / question"
    if re.search(r"#[a-zA-Z]", last):
        return "Hashtag close"
    if re.search(r"(proud|humbled|honored|blessed)", last):
        return "Reflection"
    return "Direct close"


def analyze_tone(posts: list[str]) -> dict:
    """Analyze overall tone markers."""
    all_text = " ".join(posts).lower()

    enthusiasm_markers = len(re.findall(
        r"(thrilled|excited|amazing|incredible|stoked|pumped|beyond|!\s|$|love|awesome|fantastic|wow|epic)",
        all_text
    ))
    humility_markers = len(re.findall(
        r"(humbled|grateful|blessed|lucky|fortunate|couldn't have|without|appreciate|thankful|owe)",
        all_text
    ))
    humor_markers = len(re.findall(
        r"(lol|haha|kidding|funny|joke| awkward | honestly | tbh | yolo|rip|fun fact)",
        all_text
    ))
    formality_markers = len(re.findall(
        r"(delighted|furthermore|moreover|pleased to announce|it is with|i am pleased|esteemed|regarding)",
        all_text
    ))

    word_count = len(all_text.split())
    if word_count == 0:
        word_count = 1

    def score(markers):
        return markers / word_count * 1000  # per 1000 words

    enthusiasm = score(enthusiasm_markers)
    humility = score(humility_markers)
    humor = score(humor_markers)
    formality = score(formality_markers)

    def bucket(val, low, high):
        if val < low:
            return "low"
        elif val < high:
            return "moderate"
        return "high"

    return {
        "enthusiasm": bucket(enthusiasm, 3, 8),
        "humility": bucket(humility, 2, 6),
        "humor": bucket(humor, 0.5, 3),
        "formality": bucket(formality, 1, 4),
        "enthusiasm_raw": round(enthusiasm, 1),
        "humility_raw": round(humility, 1),
        "humor_raw": round(humor, 1),
        "formality_raw": round(formality, 1),
    }


def find_signature_phrases(posts: list[str]) -> list[str]:
    """Find repeated multi-word phrases (2-4 grams) across posts."""
    all_phrases = Counter()
    for post in posts:
        words = re.findall(r"[a-zA-Z']+", post.lower())
        for n in (2, 3, 4):
            for i in range(len(words) - n + 1):
                phrase = " ".join(words[i : i + n])
                # Skip phrases that are just common words
                if phrase in ("i am", "i have", "thank you for", "i am so", "and i am"):
                    continue
                all_phrases[phrase] += 1

    # Phrases that appear in multiple posts
    repeated = [(p, c) for p, c in all_phrases.most_common(200) if c >= 2]
    # Take top meaningful ones
    signature = [p for p, c in repeated[:15] if len(p.split()) >= 2]
    return signature[:10]


def analyze_posts(posts: list[str]) -> dict:
    """Full voice analysis."""
    if not posts:
        print("ERROR: No valid posts found to analyze.", file=sys.stderr)
        sys.exit(1)

    total_words = 0
    total_sentences = 0
    total_emojis = 0
    all_sentence_lengths = []
    all_post_lengths = []
    all_openings = []
    all_closings = []
    all_emoji_types = []
    all_paragraph_counts = []
    fragment_count = 0
    hashtag_counts = []
    mention_counts = []
    all_syllables = 0
    all_words_for_readability = 0

    for post in posts:
        words = post.split()
        word_count = len(words)
        total_words += word_count
        all_post_lengths.append(word_count)

        sentences = split_sentences(post)
        sent_count = len(sentences)
        total_sentences += sent_count

        for s in sentences:
            sw = len(s.split())
            all_sentence_lengths.append(sw)
            if sw < 5:
                fragment_count += 1

        emojis = extract_emojis(post)
        total_emojis += len(emojis)
        all_emoji_types.extend(emojis)

        # Paragraphs (separated by \n\n or single \n with content)
        paragraphs = [p for p in re.split(r"\n\s*\n|\n", post) if p.strip()]
        all_paragraph_counts.append(len(paragraphs))

        # Hashtags
        hashtags = re.findall(r"#\w+", post)
        hashtag_counts.append(len(hashtags))

        # Mentions: count both @-handles and Named Persons (two consecutive Capitalized words)
        mentions = re.findall(r"@\w+", post)
        # Also detect "FirstName LastName" patterns as implicit mentions
        name_mentions = re.findall(
            r"\b([A-Z][a-z]+ [A-Z][a-z]+)\b", post
        )
        # Filter out common false positives
        stop_names = {"New York", "San Francisco", "Los Angeles", "Senior Account", "Director Sales"}
        name_mentions = [n for n in name_mentions if n not in stop_names]
        mention_count = len(mentions) + len(name_mentions)
        mention_counts.append(mention_count)

        # Readability
        for w in words:
            clean_w = re.sub(r"[^a-zA-Z]", "", w)
            if clean_w:
                all_syllables += count_syllables(clean_w)
                all_words_for_readability += 1

        all_openings.append(classify_opening(post))
        all_closings.append(classify_closing(post))

    n = len(posts)
    avg_words = total_words / n
    avg_sentences = total_sentences / n
    avg_words_per_sentence = total_sentences > 0 and total_words / total_sentences or 0
    avg_emojis = total_emojis / n
    avg_paragraphs = sum(all_paragraph_counts) / n
    fragment_ratio = total_sentences > 0 and fragment_count / total_sentences or 0
    avg_hashtags = sum(hashtag_counts) / n
    avg_mentions = sum(mention_counts) / n

    # Readability (Flesch Reading Ease approximation)
    if total_sentences > 0 and all_words_for_readability > 0:
        flesch = 206.835 - 1.015 * (all_words_for_readability / total_sentences) - 84.6 * (
            all_syllables / all_words_for_readability
        )
    else:
        flesch = 0

    # Opening/closing patterns
    opening_counter = Counter(all_openings)
    closing_counter = Counter(all_closings)

    def top_patterns(counter, top_n=3):
        return [p for p, _ in counter.most_common(top_n)]

    # Emoji analysis
    emoji_counter = Counter(all_emoji_types)
    emoji_frequency = "none"
    if avg_emojis == 0:
        emoji_frequency = "none"
    elif avg_emojis < 1:
        emoji_frequency = "light"
    elif avg_emojis < 3:
        emoji_frequency = "moderate"
    else:
        emoji_frequency = "heavy"

    # Determine paragraph style
    if avg_paragraphs <= 1.5:
        para_style = "single_block"
    elif avg_paragraphs <= 4:
        para_style = "short_blocks_with_line_breaks"
    else:
        para_style = "many_short_paragraphs"

    # Vocabulary level from readability
    if flesch >= 70:
        vocab = "casual-accessible"
    elif flesch >= 50:
        vocab = "accessible-professional"
    elif flesch >= 30:
        vocab = "professional"
    else:
        vocab = "formal-academic"

    fingerprint = {
        "sample_size": n,
        "avg_post_length_words": round(avg_words),
        "avg_post_length_chars": round(sum(len(p) for p in posts) / n),
        "avg_sentences_per_post": round(avg_sentences, 1),
        "avg_words_per_sentence": round(avg_words_per_sentence, 1),
        "fragment_ratio": round(fragment_ratio, 2),
        "avg_paragraphs_per_post": round(avg_paragraphs, 1),
        "paragraph_style": para_style,
        "opening_patterns": top_patterns(opening_counter),
        "closing_patterns": top_patterns(closing_counter),
        "emoji_usage": {
            "frequency": emoji_frequency,
            "avg_per_post": round(avg_emojis, 1),
            "types": [e for e, _ in emoji_counter.most_common(10)],
        },
        "hashtag_style": "none" if avg_hashtags < 0.3 else ("light" if avg_hashtags < 2 else "frequent"),
        "avg_hashtags_per_post": round(avg_hashtags, 1),
        "mention_frequency": "none" if avg_mentions < 0.3 else ("low" if avg_mentions < 1.5 else "high"),
        "avg_mentions_per_post": round(avg_mentions, 1),
        "tone": analyze_tone(posts),
        "vocabulary_level": vocab,
        "readability_score": round(flesch, 1),
        "signature_phrases": find_signature_phrases(posts),
        "post_length_range": {
            "min": min(all_post_lengths),
            "max": max(all_post_lengths),
            "median": sorted(all_post_lengths)[len(all_post_lengths) // 2],
        },
    }

    return fingerprint


def main():
    parser = argparse.ArgumentParser(
        description="Analyze LinkedIn posts and produce a voice fingerprint."
    )
    parser.add_argument(
        "--input", "-i", required=True, help="Path to posts JSONL or raw text file"
    )
    parser.add_argument(
        "--output", "-o", default="voice_fingerprint.json", help="Output fingerprint JSON path"
    )
    args = parser.parse_args()

    posts = load_posts(args.input)
    print(f"Loaded {len(posts)} posts from {args.input}")

    if len(posts) < 3:
        print("WARNING: Fewer than 3 posts. Voice fingerprint will be less reliable.", file=sys.stderr)

    fingerprint = analyze_posts(posts)

    out_path = Path(args.output)
    out_path.write_text(json.dumps(fingerprint, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nVoice fingerprint written to {out_path}")
    print(f"\nSummary:")
    print(f"  Avg post length: {fingerprint['avg_post_length_words']} words")
    print(f"  Avg sentences/post: {fingerprint['avg_sentences_per_post']}")
    print(f"  Paragraph style: {fingerprint['paragraph_style']}")
    print(f"  Emoji usage: {fingerprint['emoji_usage']['frequency']} ({fingerprint['emoji_usage']['avg_per_post']}/post)")
    print(f"  Tone: enthusiasm={fingerprint['tone']['enthusiasm']}, humility={fingerprint['tone']['humility']}")
    print(f"  Vocabulary: {fingerprint['vocabulary_level']} (Flesch {fingerprint['readability_score']})")
    print(f"  Opening patterns: {', '.join(fingerprint['opening_patterns'])}")
    print(f"  Signature phrases: {', '.join(fingerprint['signature_phrases'][:5])}")


if __name__ == "__main__":
    main()
