# Email Filter Agent 🤖📧

An AI-powered agent that connects to your Gmail, classifies emails using a hybrid keyword + LLM approach, and delivers on-demand summaries with direct mail links via Telegram.

## Features

- **Gmail Integration** — Fetches emails via Gmail API (read-only, safe)
- **Hybrid Classification** — Keywords first (fast, free), Gemini LLM fallback (smart)
- **6 Categories** — Jobs, Opportunities, Important, Sales, Newsletter, Other
- **Telegram Bot** — Receive summaries in Telegram with clickable Gmail links
- **CLI Mode** — Also works from the terminal without Telegram
- **SQLite Storage** — Local database, no cloud dependency
- **Customizable** — Edit `config.json` to add keywords, senders, categories

## Architecture

```
Telegram Bot → Gmail API → Hybrid Classifier → SQLite → Summary → Telegram Reply
```

Follows a 3-layer architecture:
- **Directives** (`directives/`) — SOPs for each workflow
- **Orchestration** (`app.py`) — Routes commands to execution scripts
- **Execution** (`execution/`) — Deterministic Python scripts

---

## Quick Setup (15 minutes)

### 1. Install Dependencies

```bash
cd email-filter-agent
pip install -r requirements.txt
```

### 2. Set Up Gmail API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select existing)
3. Navigate to **APIs & Services → Library**
4. Search for **Gmail API** → Enable it
5. Go to **APIs & Services → Credentials**
6. Click **Create Credentials → OAuth 2.0 Client ID**
   - Application type: **Desktop App**
   - Name: anything (e.g., "Email Filter Agent")
7. Download the JSON file → save as `credentials.json` in this folder
8. Go to **OAuth consent screen** → Add your Gmail as a test user

Then run the setup:
```bash
python setup_gmail.py
```
This opens a browser for Google Sign-In. After authorizing, a `token.json` is saved.

### 3. Get Gemini API Key (Free)

1. Go to [Google AI Studio](https://aistudio.google.com/apikey)
2. Click **Create API Key**
3. Copy the key

### 4. Set Up Telegram Bot (Free)

1. Open Telegram and search for **@BotFather**
2. Send `/newbot` and follow the prompts:
   - Choose a name (e.g., "Email Filter Agent")
   - Choose a username (e.g., `my_email_filter_bot`)
3. BotFather gives you a **bot token** — copy it
4. Send `/start` to your new bot (search for it by username)
5. Find your **chat ID** by running:
   ```bash
   python app.py --chatid
   ```

### 5. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your credentials:
```
GEMINI_API_KEY=your-actual-key
TELEGRAM_BOT_TOKEN=your-bot-token-from-botfather
TELEGRAM_CHAT_ID=your-chat-id
```

---

## Usage

### CLI Mode (Terminal)

```bash
# Get today's email summary
python app.py --summary

# Get last 3 days
python app.py --summary 3

# Get summary AND send to Telegram
python app.py --summary --telegram

# Show processing stats
python app.py --status

# Find your Telegram chat ID
python app.py --chatid
```

### Telegram Bot Mode (On-Demand)

Start the bot:
```bash
python app.py --bot
```

Then send commands in Telegram:

| Command | Action |
|---------|--------|
| `/summary` | Today's email summary |
| `/summary 3` | Last 3 days |
| `/refresh` | Force re-fetch emails |
| `/status` | Processing statistics |
| `/help` | Show commands |

No ngrok or public URL needed — the bot uses polling mode.

---

## Customizing Filters

Edit `config.json` to customize:

```json
{
  "keep_keywords": ["job", "internship", ...],
  "filter_out_keywords": ["sale", "discount", ...],
  "keep_senders": ["important@company.com"],
  "filter_out_senders": ["spam@store.com"],
  "max_emails_per_fetch": 50,
  "days_lookback": 1
}
```

### Adding a New Category

Add to the `categories` object in `config.json`:
```json
"research": {
  "label": "🔬 Research",
  "priority": "high",
  "keywords": ["paper", "publication", "journal", "conference", "peer review"]
}
```

---

## Example Summary Output

```
📬 Email Summary (March 10, 2026)
5 email(s) from the last 1 day(s)

🎯 Jobs & Internships (2)
1. Software Engineer Internship at Google
   Google Careers
   🔗 https://mail.google.com/mail/u/0/#inbox/abc123
2. Data Analyst Position — Apply Now
   HR Team
   🔗 https://mail.google.com/mail/u/0/#inbox/def456

🚀 Opportunities (1)
1. MLH Hackathon — Register Today
   MLH
   🔗 https://mail.google.com/mail/u/0/#inbox/ghi789

❌ Filtered Out: 2 sales/promo/newsletter email(s)
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `No valid token found` | Run `python setup_gmail.py` |
| `Token expired` | Delete `token.json` and re-run setup |
| Gmail API not enabled | Enable it in Google Cloud Console |
| Bot not responding | Make sure `python app.py --bot` is running |
| Can't find chat ID | Send `/start` to bot first, then `python app.py --chatid` |
| LLM classification slow | Gemini free tier has rate limits (15 RPM) |

---

## File Structure

```
email-filter-agent/
├── CLAUDE.md              ← Agent instructions (3-layer architecture)
├── directives/            ← Layer 1: SOPs (what to do)
│   ├── fetch_emails.md
│   ├── classify_emails.md
│   └── send_summary.md
├── execution/             ← Layer 3: Scripts (how to do it)
│   ├── gmail_client.py    ← Gmail API integration
│   ├── classifier.py      ← Hybrid keyword + LLM classifier
│   ├── database.py        ← SQLite storage
│   ├── summary_generator.py ← Format summaries
│   └── telegram_bot.py   ← Telegram Bot helpers
├── config.json            ← Filter rules (customizable)
├── .env                   ← Your API keys (not committed)
├── app.py                 ← Telegram bot + CLI entry point
├── setup_gmail.py         ← One-time Gmail OAuth setup
├── requirements.txt       ← Python dependencies
└── outputs/               ← Logs and exports
```
