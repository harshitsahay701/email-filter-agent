"""
telegram_bot.py — Telegram Bot messaging helpers.

Handles sending messages via Telegram Bot API,
including splitting long messages into chunks.
Also runs the bot in polling mode to receive commands.
"""

import os
import asyncio
from dotenv import load_dotenv

load_dotenv()

# Telegram message size limit
MAX_MESSAGE_LENGTH = 4000  # Telegram allows 4096, leave buffer


def get_bot_token():
    """Get Telegram Bot token from environment."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token or token == "your-telegram-bot-token-here":
        raise RuntimeError(
            "Telegram bot token not found. Set TELEGRAM_BOT_TOKEN in .env file.\n"
            "Get one from @BotFather on Telegram: https://t.me/BotFather"
        )
    return token


def get_chat_id():
    """Get the default Telegram chat ID for sending summaries."""
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not chat_id or chat_id == "your-chat-id-here":
        raise RuntimeError(
            "Telegram chat ID not found. Set TELEGRAM_CHAT_ID in .env file.\n"
            "Send /start to your bot, then run: python app.py --chatid"
        )
    return chat_id


def split_message(text, max_length=MAX_MESSAGE_LENGTH):
    """
    Split a long message into Telegram-safe chunks.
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
            split_point = max_length

        chunk = remaining[:split_point]
        remaining = remaining[split_point:].lstrip("\n")
        messages.append(chunk)

    return messages


def send_telegram_message(chat_id, text):
    """
    Send a single Telegram message.

    Args:
        chat_id: Telegram chat ID
        text: Message text

    Returns:
        True if successful
    """
    import requests

    token = get_bot_token()
    url = f"https://api.telegram.org/bot{token}/sendMessage"

    # Split into chunks if needed
    chunks = split_message(text)

    for chunk in chunks:
        payload = {
            "chat_id": chat_id,
            "text": chunk,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True,
        }

        try:
            resp = requests.post(url, json=payload, timeout=10)
            if resp.status_code != 200:
                # Retry without Markdown if parsing fails
                payload["parse_mode"] = ""
                resp = requests.post(url, json=payload, timeout=10)

            if resp.status_code != 200:
                print(f"  ❌ Telegram API error: {resp.text}")
                return False
        except Exception as e:
            print(f"  ❌ Failed to send Telegram message: {e}")
            return False

    return True


def send_telegram_messages(chat_id, messages):
    """
    Send multiple Telegram messages.

    Args:
        chat_id: Telegram chat ID
        messages: List of message strings

    Returns:
        Number of successfully sent messages
    """
    sent = 0
    for i, msg in enumerate(messages):
        success = send_telegram_message(chat_id, msg)
        if success:
            sent += 1
            print(f"  ✅ Sent message {i + 1}/{len(messages)}")
        else:
            print(f"  ❌ Failed to send message {i + 1}")

    return sent


def send_summary_to_telegram(messages, chat_id=None):
    """
    Send summary messages to the configured Telegram chat.

    Args:
        messages: List of formatted message strings
        chat_id: Optional override for chat ID

    Returns:
        Number of successfully sent messages
    """
    if chat_id is None:
        chat_id = get_chat_id()

    print(f"📱 Sending {len(messages)} message(s) to Telegram...")
    return send_telegram_messages(chat_id, messages)


def get_updates_for_chat_id():
    """
    Fetch recent updates to find your chat ID.
    Send any message to your bot first, then run this.
    """
    import requests

    token = get_bot_token()
    url = f"https://api.telegram.org/bot{token}/getUpdates"

    try:
        resp = requests.get(url, timeout=10)
        data = resp.json()

        if not data.get("ok") or not data.get("result"):
            print("No messages found. Send /start to your bot first, then try again.")
            return None

        # Get the most recent chat ID
        for update in reversed(data["result"]):
            message = update.get("message", {})
            chat = message.get("chat", {})
            chat_id = chat.get("id")
            name = chat.get("first_name", "") + " " + chat.get("last_name", "")

            if chat_id:
                print(f"✅ Found your chat!")
                print(f"   Name: {name.strip()}")
                print(f"   Chat ID: {chat_id}")
                print(f"\n   Add this to your .env file:")
                print(f"   TELEGRAM_CHAT_ID={chat_id}")
                return chat_id

        print("No chat ID found. Send /start to your bot first.")
        return None

    except Exception as e:
        print(f"❌ Error: {e}")
        return None


def run_telegram_bot():
    """
    Run the Telegram bot in polling mode.
    Listens for commands and responds with email summaries.
    """
    from telegram import Update
    from telegram.ext import (
        ApplicationBuilder,
        CommandHandler,
        MessageHandler,
        ContextTypes,
        filters,
    )

    token = get_bot_token()

    # ─── Command Handlers ────────────────────────────────────────

    async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command."""
        chat_id = update.effective_chat.id
        await update.message.reply_text(
            f"🤖 *Email Filter Agent* is ready!\n\n"
            f"Your Chat ID: `{chat_id}`\n"
            f"(Add this to .env as TELEGRAM_CHAT_ID)\n\n"
            f"*Commands:*\n"
            f"/summary — Today's email summary\n"
            f"/summary 3 — Last 3 days\n"
            f"/refresh — Force re-fetch emails\n"
            f"/status — Processing statistics\n"
            f"/help — Show this message",
            parse_mode="Markdown",
        )

    async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command."""
        await update.message.reply_text(
            "🤖 *Email Filter Agent — Commands*\n\n"
            "📬 /summary — Today's email summary\n"
            "📬 /summary 3 — Last 3 days\n"
            "🔄 /refresh — Force re-fetch emails\n"
            "📊 /status — Processing statistics\n"
            "❓ /help — Show this message",
            parse_mode="Markdown",
        )

    async def cmd_summary(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /summary command."""
        # Import here to avoid circular imports
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

        days_back = 1
        if context.args:
            try:
                days_back = min(int(context.args[0]), 30)
            except ValueError:
                pass

        await update.message.reply_text(f"⏳ Fetching emails from the last {days_back} day(s)...")

        try:
            from app import run_pipeline
            messages = run_pipeline(days_back=days_back)

            for msg in messages:
                chunks = split_message(msg)
                for chunk in chunks:
                    try:
                        await update.message.reply_text(chunk, parse_mode="Markdown",
                                                         disable_web_page_preview=True)
                    except Exception:
                        await update.message.reply_text(chunk, disable_web_page_preview=True)
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")

    async def cmd_refresh(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /refresh command."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

        await update.message.reply_text("🔄 Refreshing...")

        try:
            from app import run_pipeline
            messages = run_pipeline(days_back=1)

            await update.message.reply_text("🔄 Refreshed!\n")
            for msg in messages:
                chunks = split_message(msg)
                for chunk in chunks:
                    try:
                        await update.message.reply_text(chunk, parse_mode="Markdown",
                                                         disable_web_page_preview=True)
                    except Exception:
                        await update.message.reply_text(chunk, disable_web_page_preview=True)
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")

    async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /status command."""
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

        try:
            from execution.database import get_stats
            from execution.summary_generator import generate_stats_message

            stats = get_stats()
            msg = generate_stats_message(stats)
            try:
                await update.message.reply_text(msg, parse_mode="Markdown")
            except Exception:
                await update.message.reply_text(msg)
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")

    async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle plain text messages (treat as summary request)."""
        text = update.message.text.strip().lower()

        if text in ("summary", "refresh", "status", "help"):
            # Redirect to appropriate command handler
            if text == "summary":
                await cmd_summary(update, context)
            elif text == "refresh":
                await cmd_refresh(update, context)
            elif text == "status":
                await cmd_status(update, context)
            elif text == "help":
                await cmd_help(update, context)
        else:
            await update.message.reply_text(
                "🤖 Send /help to see available commands.",
                parse_mode="Markdown",
            )

    # ─── Build and Run ───────────────────────────────────────────

    print("🤖 Starting Email Filter Agent Telegram bot...")
    print("   Send /start or /help in Telegram to begin.")
    print("   Press Ctrl+C to stop.\n")

    app = ApplicationBuilder().token(token).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("summary", cmd_summary))
    app.add_handler(CommandHandler("refresh", cmd_refresh))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    app.run_polling()


if __name__ == "__main__":
    run_telegram_bot()
