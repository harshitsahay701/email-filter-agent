# Agent Instructions — Email Filter Agent

You operate within a 3-layer architecture for filtering Gmail emails using hybrid AI classification and delivering summaries via Telegram.

## 3-Layer Architecture

### Layer 1: Directives (`directives/`)
- SOPs defining how to fetch, classify, and summarize emails
- Natural-language instructions for each workflow

### Layer 2: Orchestration (`app.py`)
- Telegram bot polling + CLI entry point
- Routes Telegram commands to the right execution scripts
- Handles errors and retries

### Layer 3: Execution (`execution/`)
- Deterministic Python scripts for Gmail API, classification, DB, Telegram
- Environment variables in `.env`
- Well-commented, testable, reliable

## File Structure

```
email-filter-agent/
├── CLAUDE.md                  ← You are here
├── directives/
│   ├── fetch_emails.md        ← How to fetch and parse Gmail
│   ├── classify_emails.md     ← Hybrid classification rules
│   └── send_summary.md        ← Summary generation + Telegram delivery
├── execution/
│   ├── gmail_client.py        ← Gmail API integration
│   ├── classifier.py          ← Hybrid keyword + LLM classifier
│   ├── database.py            ← SQLite storage layer
│   ├── summary_generator.py   ← Format summaries with mail links
│   └── telegram_bot.py        ← Telegram Bot helpers
├── config.json                ← Filter rules & preferences
├── .env                       ← API keys & secrets
├── app.py                     ← Telegram bot + CLI
├── setup_gmail.py             ← One-time OAuth setup
├── requirements.txt           ← Dependencies
└── outputs/                   ← Logs, exported summaries
```

## Self-Correction Loop

1. Fix the error
2. Update the execution script
3. Update the directive with what you learned
4. Continue the task
