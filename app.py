"""
app.py — Main entry point for the Email Filter Agent.

Three modes:
  1. CLI: python app.py --summary [days]
  2. Telegram Bot: python app.py --bot (polling mode)
  3. Send to Telegram: python app.py --summary --telegram

Telegram Commands (in bot mode):
  - /summary → Today's email summary
  - /summary 3 → Last 3 days
  - /refresh → Force re-fetch and classify
  - /status → Show processing stats
  - /help → Show available commands
"""

import sys
import os
import argparse

# Add project root to path so execution/ modules can be imported
sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv

load_dotenv()


# ─── Core Pipeline ───────────────────────────────────────────────────────────

def run_pipeline(days_back=1, max_emails=50):
    """
    Full pipeline: Fetch → Classify → Save → Generate Summary.

    Args:
        days_back: Number of days to look back
        max_emails: Max emails to fetch

    Returns:
        List of summary message strings
    """
    from execution.gmail_client import fetch_emails
    from execution.classifier import classify_emails, load_config
    from execution.database import save_emails_batch, is_processed, get_emails_since
    from execution.summary_generator import generate_summary

    config = load_config()

    # Step 1: Fetch emails from Gmail
    print("\n" + "=" * 50)
    print("📧 STEP 1: Fetching emails from Gmail...")
    print("=" * 50)
    emails = fetch_emails(days_back=days_back, max_results=max_emails)

    if not emails:
        return generate_summary([], days_back=days_back)

    # Step 2: Filter out already-processed emails
    new_emails = [e for e in emails if not is_processed(e["id"])]
    print(f"\n📥 {len(new_emails)} new email(s) to process ({len(emails) - len(new_emails)} already processed)")

    # Step 3: Classify new emails
    if new_emails:
        print("\n" + "=" * 50)
        print("🔍 STEP 2: Classifying emails...")
        print("=" * 50)
        classified = classify_emails(new_emails, config)

        # Step 4: Save to database
        print("\n" + "=" * 50)
        print("💾 STEP 3: Saving to database...")
        print("=" * 50)
        save_emails_batch(classified)

    # Step 5: Generate summary from all recent emails (including previously processed)
    print("\n" + "=" * 50)
    print("📝 STEP 4: Generating summary...")
    print("=" * 50)
    all_recent = get_emails_since(days_back=days_back)
    messages = generate_summary(all_recent, days_back=days_back)

    return messages


def run_pipeline_and_reply(days_back=1):
    """Run pipeline and return summary messages."""
    try:
        messages = run_pipeline(days_back=days_back)
        return messages
    except RuntimeError as e:
        return [f"❌ Error: {str(e)}"]
    except Exception as e:
        return [f"❌ Unexpected error: {str(e)}\n\nPlease check the server logs."]


# ─── CLI Mode ────────────────────────────────────────────────────────────────

def cli_mode():
    """Run the agent from the command line."""
    parser = argparse.ArgumentParser(
        description="AI Email Filter Agent — Filter and summarize your Gmail inbox"
    )
    parser.add_argument(
        "--summary",
        type=int,
        nargs="?",
        const=1,
        default=None,
        help="Generate summary for last N days (default: 1)",
    )
    parser.add_argument(
        "--telegram",
        action="store_true",
        help="Send summary to Telegram (in addition to printing)",
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Show processing statistics",
    )
    parser.add_argument(
        "--bot",
        action="store_true",
        help="Start the Telegram bot in polling mode",
    )
    parser.add_argument(
        "--chatid",
        action="store_true",
        help="Find your Telegram chat ID (send a message to your bot first)",
    )

    args = parser.parse_args()

    if args.chatid:
        from execution.telegram_bot import get_updates_for_chat_id
        get_updates_for_chat_id()

    elif args.status:
        from execution.database import get_stats
        from execution.summary_generator import generate_stats_message

        stats = get_stats()
        print(generate_stats_message(stats))

    elif args.summary is not None:
        days = args.summary
        print(f"🚀 Running email filter agent (last {days} day(s))...\n")

        messages = run_pipeline(days_back=days)

        # Print to terminal
        print("\n" + "=" * 50)
        print("📬 SUMMARY")
        print("=" * 50)
        for msg in messages:
            print(msg)

        # Optionally send to Telegram
        if args.telegram:
            from execution.telegram_bot import send_summary_to_telegram

            print("\n📱 Sending to Telegram...")
            sent = send_summary_to_telegram(messages)
            print(f"✅ Sent {sent} message(s)!")

    elif args.bot:
        from execution.telegram_bot import run_telegram_bot
        run_telegram_bot()

    else:
        parser.print_help()


if __name__ == "__main__":
    cli_mode()
