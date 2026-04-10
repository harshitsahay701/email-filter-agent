# Directive: Fetch Emails from Gmail

## Objective
Connect to Gmail via API and fetch recent emails for classification.

## Inputs
- `days_lookback`: Number of days to look back (from `config.json`)
- `max_emails_per_fetch`: Max emails to fetch per run (from `config.json`)
- `token.json`: OAuth2 token (created by `setup_gmail.py`)

## Steps
1. Load OAuth2 credentials from `token.json`
2. Build Gmail API service
3. Query inbox for emails from the last N days
4. For each email, extract: id, subject, sender, date, snippet, body preview
5. Build a direct Gmail link: `https://mail.google.com/mail/u/0/#inbox/{message_id}`
6. Return list of email dicts

## Scripts to Use
- `execution/gmail_client.py`

## Outputs
- List of email dicts with fields: `id`, `subject`, `sender`, `date`, `snippet`, `body_preview`, `mail_link`

## Edge Cases
- If `token.json` is missing or expired, trigger re-auth flow
- If Gmail API quota is hit, wait and retry
- Handle emails with no subject or sender gracefully
- HTML-only emails: strip tags to get plain text preview

## Notes / Learned Constraints
- Use scope `gmail.readonly` for safety
- Gmail message IDs are URL-safe, can be used directly in links
- The `after:` query filter uses YYYY/MM/DD format
