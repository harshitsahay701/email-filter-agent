# Directive: Classify Emails (Hybrid)

## Objective
Classify each email into a category using a two-step hybrid approach: keywords first, then LLM fallback.

## Inputs
- Email dict: `{subject, sender, snippet, body_preview}`
- `config.json`: keyword lists and category definitions

## Steps
1. **Keyword Match (Step 1)**:
   - Check if sender is in `keep_senders` or `filter_out_senders` → instant classify
   - Check subject + snippet against each category's `keywords` list
   - If a confident match is found (2+ keyword hits), return category with `method: "keyword"`
2. **LLM Fallback (Step 2)**:
   - For ambiguous emails (0-1 keyword hits), send to Gemini API
   - Prompt includes the subject, snippet, and list of categories
   - Parse LLM response to extract category
   - Return category with `method: "llm"`

## Scripts to Use
- `execution/classifier.py`

## Outputs
- `{ category, confidence, method }` for each email

## Edge Cases
- If Gemini API fails, default to "other" category
- If email is empty/malformed, classify as "other"
- Rate limit Gemini calls (batch if possible)

## Notes / Learned Constraints
- Keyword matching is case-insensitive
- LLM prompt should be specific about returning ONLY the category key
- Gemini free tier: 15 RPM, 1M TPM — more than enough for email batches
