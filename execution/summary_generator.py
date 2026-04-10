"""
summary_generator.py — Generate formatted email summaries.

Groups classified emails by category, prioritizes them, and formats
a WhatsApp-friendly message with direct Gmail links.
"""

import json
import os
from datetime import datetime

CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.json")

# WhatsApp message size limit
MAX_MESSAGE_LENGTH = 1500  # Leave buffer under 1600 limit


def load_config():
    """Load config for category labels."""
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def truncate_subject(subject, max_len=50):
    """Truncate long subjects for clean display."""
    if len(subject) <= max_len:
        return subject
    return subject[: max_len - 3] + "..."


def extract_sender_name(sender):
    """Extract clean sender name from email header."""
    # "John Doe <john@example.com>" → "John Doe"
    if "<" in sender:
        name = sender.split("<")[0].strip().strip('"').strip("'")
        if name:
            return name
    # "john@example.com" → "john@example.com"
    return sender[:40]


def generate_summary(classified_emails, days_back=1):
    """
    Generate a formatted summary from classified emails.

    Args:
        classified_emails: List of email dicts (from database or fresh classification)
                          Each should have: subject, sender, category, mail_link
        days_back: How many days this summary covers

    Returns:
        List of message strings (split to fit WhatsApp limits)
    """
    config = load_config()
    categories = config.get("categories", {})

    if not classified_emails:
        today = datetime.now().strftime("%B %d, %Y")
        return [f"📬 *Email Summary* ({today})\n\nNo new emails in the last {days_back} day(s). Your inbox is clean! ✨"]

    # Group by category
    grouped = {}
    for email in classified_emails:
        cat = email.get("category", "other")
        if cat not in grouped:
            grouped[cat] = []
        grouped[cat].append(email)

    # Sort categories by priority: high → medium → low
    priority_order = {"high": 0, "medium": 1, "low": 2}
    sorted_categories = sorted(
        grouped.keys(),
        key=lambda c: priority_order.get(
            categories.get(c, {}).get("priority", "medium"), 1
        ),
    )

    # Build the summary
    today = datetime.now().strftime("%B %d, %Y")
    header = f"📬 *Email Summary* ({today})\n"
    header += f"_{len(classified_emails)} email(s) from the last {days_back} day(s)_\n"

    sections = []
    filtered_count = 0

    for cat_key in sorted_categories:
        cat_emails = grouped[cat_key]
        cat_info = categories.get(cat_key, {"label": cat_key, "priority": "medium"})
        priority = cat_info.get("priority", "medium")

        # For low-priority categories, just show count
        if priority == "low":
            filtered_count += len(cat_emails)
            continue

        # Build section for high/medium priority
        section = f"\n{cat_info.get('label', cat_key)} ({len(cat_emails)})\n"

        for i, email in enumerate(cat_emails[:10], 1):  # Show max 10 per category
            subject = truncate_subject(email.get("subject", "(No Subject)"))
            sender = extract_sender_name(email.get("sender", "Unknown"))
            link = email.get("mail_link", "")

            section += f"{i}. *{subject}*\n"
            section += f"   _{sender}_\n"
            if link:
                section += f"   🔗 {link}\n"

        if len(cat_emails) > 10:
            section += f"   _...and {len(cat_emails) - 10} more_\n"

        sections.append(section)

    # Add filtered count
    if filtered_count > 0:
        sections.append(f"\n❌ *Filtered Out*: {filtered_count} sales/promo/newsletter email(s)\n")

    # Combine and split into WhatsApp-safe chunks
    full_message = header + "".join(sections)
    messages = split_message(full_message)

    return messages


def split_message(text, max_length=MAX_MESSAGE_LENGTH):
    """
    Split a long message into WhatsApp-safe chunks.

    Tries to split at newlines to avoid breaking mid-sentence.
    """
    if len(text) <= max_length:
        return [text]

    messages = []
    remaining = text

    while remaining:
        if len(remaining) <= max_length:
            messages.append(remaining)
            break

        # Find the best split point (newline before the limit)
        split_point = remaining[:max_length].rfind("\n")
        if split_point < max_length // 2:
            # No good newline found, split at limit
            split_point = max_length

        chunk = remaining[:split_point]
        remaining = remaining[split_point:].lstrip("\n")

        messages.append(chunk)

    return messages


def generate_stats_message(stats):
    """
    Generate a formatted stats message.

    Args:
        stats: dict from database.get_stats()

    Returns:
        Formatted stats string
    """
    msg = "📊 *Email Filter Stats*\n\n"
    msg += f"Total Processed: *{stats.get('total', 0)}*\n"
    msg += f"Today: *{stats.get('today', 0)}*\n"

    by_cat = stats.get("by_category", {})
    if by_cat:
        msg += "\n*By Category:*\n"
        config = load_config()
        categories = config.get("categories", {})
        for cat, count in by_cat.items():
            label = categories.get(cat, {}).get("label", cat)
            msg += f"  {label}: {count}\n"

    by_method = stats.get("by_method", {})
    if by_method:
        msg += "\n*By Method:*\n"
        for method, count in by_method.items():
            msg += f"  {method.capitalize()}: {count}\n"

    return msg


if __name__ == "__main__":
    # Test with sample data
    sample_emails = [
        {
            "subject": "Software Engineer Internship at Google",
            "sender": "Google Careers <careers@google.com>",
            "category": "jobs",
            "mail_link": "https://mail.google.com/mail/u/0/#inbox/abc123",
        },
        {
            "subject": "Data Analyst Position — Apply Now",
            "sender": "HR Team <hr@company.com>",
            "category": "jobs",
            "mail_link": "https://mail.google.com/mail/u/0/#inbox/def456",
        },
        {
            "subject": "MLH Hackathon — Register Today",
            "sender": "MLH <events@mlh.io>",
            "category": "opportunities",
            "mail_link": "https://mail.google.com/mail/u/0/#inbox/ghi789",
        },
        {
            "subject": "MEGA SALE — 70% OFF!!",
            "sender": "Store <deals@store.com>",
            "category": "sales",
            "mail_link": "https://mail.google.com/mail/u/0/#inbox/jkl012",
        },
        {
            "subject": "Weekly Tech Newsletter",
            "sender": "TechDigest <news@tech.com>",
            "category": "newsletter",
            "mail_link": "https://mail.google.com/mail/u/0/#inbox/mno345",
        },
    ]

    messages = generate_summary(sample_emails, days_back=1)
    for msg in messages:
        print(msg)
        print("---")
