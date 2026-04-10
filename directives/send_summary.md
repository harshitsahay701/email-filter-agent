# Directive: Send Summary via Telegram

## Objective
Generate a formatted email summary grouped by category and deliver it via Telegram Bot API.

## Inputs
- Classified emails from the database
- Telegram bot token and chat ID (from `.env`)

## Steps
1. Query the database for emails classified since the requested date
2. Group emails by category, sort by priority (high → medium → low)
3. Format each entry: subject, sender, direct Gmail link
4. Split into Telegram-safe chunks (max 4000 chars per message)
5. Send via Telegram Bot API

## Scripts to Use
- `execution/summary_generator.py`
- `execution/telegram_bot.py`

## Outputs
- Formatted summary message(s) sent to Telegram
- Each email includes a clickable link to open it directly in Gmail

## Edge Cases
- If no emails found, send "No new emails in the requested period"
- If message is too long, split into multiple Telegram messages
- If Telegram API fails, retry without Markdown formatting

## Notes / Learned Constraints
- Telegram message limit: ~4096 characters
- Bot token obtained from @BotFather
- Chat ID discovered via `python app.py --chatid` after sending /start to bot
- Gmail links format: `https://mail.google.com/mail/u/0/#inbox/{message_id}`
