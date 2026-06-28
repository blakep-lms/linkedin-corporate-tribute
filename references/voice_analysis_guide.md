# Voice Analysis Guide

How to read a voice fingerprint and apply it when generating posts.

## Core principle

The voice fingerprint is the LAW. Your job is not to write a good LinkedIn post — it's to write a post that sounds like THIS PERSON wrote it. A brilliantly written post in the wrong voice is a failure.

## How to read each field

### avg_post_length_words
Target ±20% of this number. If the user averages 150 words, write between 120-180 words.

### avg_sentences_per_post
Gives you the rhythm. If they average 8 sentences, aim for 6-10.

### avg_words_per_sentence
Sentence complexity. If this is low (<12), use short sentences. If high (>18), they write in longer, more complex structures.

### fragment_ratio
Percentage of sentences that are fragments (<5 words). High fragment ratio = punchy, staccato style. Low = complete sentences throughout.

### paragraph_style
- `single_block`: Write everything in one paragraph. Rare.
- `short_blocks_with_line_breaks`: 2-3 sentences per paragraph, blank lines between. Most common.
- `many_short_paragraphs`: 4-7 paragraphs, often 1-2 sentences each. Storytelling style.

### opening_patterns
HOW THE USER STARTS POSTS. This is critical — the opening is the most recognizable part of voice. Match one of the top patterns exactly:
- "First-person announcement": Start with "I'm..." or "I've..."
- "Question": Start with a question
- "Bold statement": Start with a short, punchy statement
- "Gratitude opener": Start by thanking someone
- "Context-setting": Start with time/place ("Today...", "After 3 years...")
- "Number/data opener": Start with a statistic or number

### closing_patterns
HOW THE USER ENDS POSTS. Match one of the top patterns:
- "Thank you": End with gratitude
- "Forward-looking statement": End with excitement about what's next
- "Call to action / question": End by asking the reader something
- "Hashtag close": End with hashtags (only if they do this)
- "Reflection": End with a philosophical note
- "Direct close": End plainly with a statement

### emoji_usage.frequency
- `none`: Zero emoji. Adding any breaks voice.
- `light`: One emoji, placed at the end or a key moment.
- `moderate`: 1-3 emoji, at paragraph ends or after emphasis.
- `heavy`: Mirror their actual count. Place throughout.

### emoji_usage.types
The specific emoji they use. Use THESE ones, not random ones. If they always use 🚀, don't use 🔥.

### tone.enthusiasm / tone.humility / tone.humor / tone.formality
Each is low/moderate/high. These determine the emotional register:
- High enthusiasm + high humility = "Thrilled and so grateful!"
- Low enthusiasm + high formality = "I am pleased to announce..."
- Moderate enthusiasm + moderate humility + moderate formality = the LinkedIn default

**Calibrate the language to ALL four tone dimensions together.** They interact.

### vocabulary_level
- `casual-accessible`: Simple words, conversational, like talking to a friend
- `accessible-professional`: Clear, professional, not stuffy
- `professional`: Industry-standard vocabulary, polished
- `formal-academic`: Elevated vocabulary, complex sentences

### signature_phrases
Phrases the user actually uses across multiple posts. If they exist, work 1-2 of them into the generated post naturally. These are the strongest voice signals — they're what makes the post feel authentic.

## Generation procedure

1. Load the fingerprint JSON
2. Read the event details (type, company, role, people, specifics)
3. Load the matching template for the post type
4. Load the phrase bank
5. Filter the phrase bank by the fingerprint's tone dimensions
6. Write 3 variants:
   - **Variant A**: Closest match to their average style (safest)
   - **Variant B**: Slightly more expressive/creative (uses a different opening pattern)
   - **Variant C**: Slightly more understated (if they have high enthusiasm, tone it down slightly for contrast)
7. Check each variant against the fingerprint:
   - [ ] Word count within ±20% of average?
   - [ ] Opening pattern matches?
   - [ ] Closing pattern matches?
   - [ ] Emoji style matches?
   - [ ] Paragraph rhythm matches?
   - [ ] Vocabulary level matches?
   - [ ] Tone dimensions respected?
   - [ ] Signature phrases included (if any exist)?
   - [ ] No fabricated achievements or fake quotes?
8. Present all 3 with a one-line note on what distinguishes each variant.

## Iteration feedback — raw beats polished

When generating posts for users with casual/direct voices (low formality, moderate enthusiasm), the first generation is almost always TOO polished and TOO safe. Real feedback from end-to-end testing:

**What gets rejected:**
- "Built something today that solves a problem nobody wants to admit they have." — too sanitized, sounds like a product page
- Corporate-safe euphemisms for the user's actual language
- Hedging or softening the user's natural bluntness
- Phrases that sound like they could be in a LinkedIn template

**What gets approved:**
- Raw, direct language that matches how the person actually talks
- Humor that's slightly edgy but not trying too hard
- Specific, relatable pain points stated bluntly ("every promotion post, every 'I'm humbled and honored'")
- The user's actual vocabulary — if they use casual or blunt language, don't replace it with sanitized corporate speak. Match their register.

**The correction cycle:**
The user asked for "more raw," "more funny," "closer to home" across 3 iterations. Each time the fix was: stop sanitizing, stop adding polish, lean into the user's actual register. The voice fingerprint already tells you this person writes casually — TRUST the fingerprint instead of defaulting to safe professional language.

**Rule:** When the fingerprint shows low formality + low humor, that doesn't mean "write dry professional text." It means "write in the user's natural register without trying to be funny — which for casual writers is already more authentic than polished corporate speak."

## Common mistakes

1. **Writing too well.** If the user writes casually with fragments, don't polish every sentence. Match their imperfection.
2. **Over-tagging.** If they mention 1 person per post on average, don't tag 5.
3. **Ignoring emoji.** If they use emoji heavily and you generate a post with zero emoji, it won't feel like them.
4. **Wrong opening.** The opening is the strongest voice signal. Getting it wrong makes the whole post feel off.
5. **Too many hashtags.** Unless they use hashtags, don't add them. They're the #1 thing that makes a post feel generated.
6. **Generic gratitude.** "Thank you to the amazing team" means nothing. "Thank you to Sarah who stayed late every Thursday to review my demos" means everything. Always push for specifics.
7. **Sanitizing the user's voice.** The most common rejection reason. If the user writes bluntly, casually, or with edge, DO NOT soften it for LinkedIn. The whole point of the skill is to sound like THEM, not like a template. Default to the user's raw voice on the first generation, not the third iteration.
8. **Merging variants wrong.** When the user says "Variant A but with B's humor," that means take A's structure and inject B's comedic tone — not create a new hybrid that's neither. Keep the bones of the preferred variant, swap in the specific element they liked from the other.
