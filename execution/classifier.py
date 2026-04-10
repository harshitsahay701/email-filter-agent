"""
classifier.py — Hybrid email classifier.

Step 1: Keyword matching (fast, free, deterministic)
Step 2: LLM fallback via Google Gemini (smart, handles ambiguous emails)
"""

import os
import json
import re
from dotenv import load_dotenv

load_dotenv()

# Load config
CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.json")


def load_config():
    """Load filter configuration from config.json."""
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def keyword_classify(email, config):
    """
    Step 1: Classify email using keyword matching.

    Returns:
        (category, confidence, matched_keywords) or None if no confident match
    """
    subject = (email.get("subject", "") or "").lower()
    snippet = (email.get("snippet", "") or "").lower()
    sender = (email.get("sender", "") or "").lower()
    body = (email.get("body_preview", "") or "").lower()

    text = f"{subject} {snippet} {body}"

    # Check sender blocklist/allowlist first
    keep_senders = [s.lower() for s in config.get("keep_senders", [])]
    filter_senders = [s.lower() for s in config.get("filter_out_senders", [])]

    for s in filter_senders:
        if s in sender:
            return ("sales", 0.95, [f"sender:{s}"])

    for s in keep_senders:
        if s in sender:
            return ("important", 0.90, [f"sender:{s}"])

    # Check each category's keywords
    category_scores = {}
    for cat_key, cat_info in config.get("categories", {}).items():
        keywords = cat_info.get("keywords", [])
        if not keywords:
            continue

        matched = []
        for kw in keywords:
            # Use word boundary matching for better accuracy
            pattern = re.compile(r'\b' + re.escape(kw.lower()) + r'\b')
            if pattern.search(text):
                matched.append(kw)
            elif kw.lower() in subject.lower():
                # Direct subject match gets extra weight
                matched.append(kw)

        if matched:
            # Score based on number of matches and location (subject > body)
            subject_matches = sum(1 for kw in matched if kw.lower() in subject)
            score = len(matched) + (subject_matches * 0.5)  # Subject matches weigh more
            category_scores[cat_key] = {
                "score": score,
                "matched": list(set(matched)),
            }

    if not category_scores:
        return None  # No keyword matches — needs LLM

    # Get the best category
    best_cat = max(category_scores, key=lambda k: category_scores[k]["score"])
    best_info = category_scores[best_cat]

    # Need at least some confidence to avoid false positives
    if best_info["score"] >= 1.0:
        confidence = min(0.95, 0.6 + (best_info["score"] * 0.1))
        return (best_cat, confidence, best_info["matched"])

    return None  # Low confidence — fall through to LLM


def llm_classify(email, config):
    """
    Step 2: Classify email using Google Gemini LLM.

    Only called when keyword matching is inconclusive.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "your-gemini-api-key-here":
        print("  ⚠️ No Gemini API key — defaulting to 'other'")
        return ("other", 0.5, [])

    try:
        import google.generativeai as genai

        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.0-flash")

        # Build the category descriptions
        categories = config.get("categories", {})
        cat_descriptions = "\n".join(
            f"- {key}: {info['label']} (priority: {info['priority']})"
            for key, info in categories.items()
        )

        prompt = f"""Classify the following email into exactly ONE of these categories.
Respond with ONLY the category key (e.g., "jobs", "sales", "other"). No explanation.

Categories:
{cat_descriptions}

Email:
Subject: {email.get('subject', '(No Subject)')}
From: {email.get('sender', '(Unknown)')}
Preview: {email.get('snippet', '')[:300]}

Category:"""

        response = model.generate_content(prompt)
        result = response.text.strip().lower().replace('"', "").replace("'", "")

        # Validate the response is a known category
        if result in categories:
            return (result, 0.80, ["llm"])
        else:
            # Try to find partial match
            for key in categories:
                if key in result:
                    return (key, 0.70, ["llm"])
            return ("other", 0.50, ["llm-unknown"])

    except Exception as e:
        print(f"  ⚠️ LLM classification failed: {e}")
        return ("other", 0.3, ["llm-error"])


def classify_email(email, config=None):
    """
    Classify a single email using the hybrid approach.

    Step 1: Try keyword matching
    Step 2: If inconclusive, use LLM

    Returns:
        dict with: category, confidence, method, matched_keywords
    """
    if config is None:
        config = load_config()

    # Step 1: Keyword match
    keyword_result = keyword_classify(email, config)

    if keyword_result:
        category, confidence, matched = keyword_result
        return {
            "category": category,
            "confidence": confidence,
            "method": "keyword",
            "matched_keywords": matched,
        }

    # Step 2: LLM fallback
    llm_result = llm_classify(email, config)
    category, confidence, matched = llm_result
    return {
        "category": category,
        "confidence": confidence,
        "method": "llm",
        "matched_keywords": matched,
    }


def classify_emails(emails, config=None):
    """
    Classify a batch of emails.

    Returns:
        List of (email_dict, classification_dict) tuples
    """
    if config is None:
        config = load_config()

    results = []
    keyword_count = 0
    llm_count = 0

    print(f"🔍 Classifying {len(emails)} email(s)...")

    for i, email in enumerate(emails):
        classification = classify_email(email, config)

        if classification["method"] == "keyword":
            keyword_count += 1
        else:
            llm_count += 1

        results.append((email, classification))

        if (i + 1) % 10 == 0:
            print(f"  Classified {i + 1}/{len(emails)}...")

    print(f"✅ Classification complete: {keyword_count} keyword, {llm_count} LLM")
    return results


if __name__ == "__main__":
    # Quick test with sample emails
    test_emails = [
        {
            "subject": "Software Engineer Internship at Google",
            "sender": "careers@google.com",
            "snippet": "We are excited to invite you to apply for our summer internship program",
            "body_preview": "Apply now for our software engineer internship position",
        },
        {
            "subject": "50% OFF Everything — Flash Sale!",
            "sender": "deals@store.com",
            "snippet": "Don't miss our biggest sale of the year. Use coupon BIG50 at checkout",
            "body_preview": "Limited time offer. Buy now and save big!",
        },
        {
            "subject": "Meeting tomorrow at 3pm",
            "sender": "colleague@company.com",
            "snippet": "Hi, just confirming our meeting for tomorrow afternoon",
            "body_preview": "Let me know if the time still works for you",
        },
    ]

    config = load_config()
    for email in test_emails:
        result = classify_email(email, config)
        cat_info = config["categories"].get(result["category"], {})
        label = cat_info.get("label", result["category"])
        print(f"\n{label}")
        print(f"  Subject: {email['subject']}")
        print(f"  Method: {result['method']} | Confidence: {result['confidence']:.0%}")
        if result["matched_keywords"]:
            print(f"  Matched: {', '.join(result['matched_keywords'])}")
