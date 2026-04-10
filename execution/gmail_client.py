"""
gmail_client.py — Gmail API integration.

Fetches emails from Gmail, extracts metadata, and builds direct links.
Uses read-only access (gmail.readonly scope).
"""

import os
import base64
import re
from datetime import datetime, timedelta
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from dotenv import load_dotenv

load_dotenv()

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


def get_gmail_service():
    """Build and return an authenticated Gmail API service."""
    token_path = "token.json"
    creds_path = os.getenv("GOOGLE_CREDENTIALS_PATH", "credentials.json")

    creds = None
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            # Save refreshed token
            with open(token_path, "w") as f:
                f.write(creds.to_json())
        else:
            raise RuntimeError(
                "No valid token found. Run 'python setup_gmail.py' first."
            )

    return build("gmail", "v1", credentials=creds)


def strip_html(html_text):
    """Remove HTML tags and decode entities for plain text preview."""
    # Remove HTML tags
    clean = re.sub(r"<[^>]+>", " ", html_text)
    # Collapse whitespace
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean[:500]  # Limit preview length


def extract_email_data(service, msg_id):
    """Extract structured data from a single Gmail message."""
    msg = service.users().messages().get(
        userId="me", id=msg_id, format="full"
    ).execute()

    headers = msg.get("payload", {}).get("headers", [])

    # Extract headers
    subject = ""
    sender = ""
    date = ""
    for header in headers:
        name = header.get("name", "").lower()
        if name == "subject":
            subject = header.get("value", "(No Subject)")
        elif name == "from":
            sender = header.get("value", "(Unknown Sender)")
        elif name == "date":
            date = header.get("value", "")

    # Extract body preview
    snippet = msg.get("snippet", "")
    body_preview = snippet  # Default to snippet

    # Try to get actual body text
    payload = msg.get("payload", {})
    body_data = ""

    if "body" in payload and payload["body"].get("data"):
        body_data = payload["body"]["data"]
    elif "parts" in payload:
        for part in payload["parts"]:
            mime_type = part.get("mimeType", "")
            if mime_type == "text/plain" and part.get("body", {}).get("data"):
                body_data = part["body"]["data"]
                break
            elif mime_type == "text/html" and part.get("body", {}).get("data"):
                body_data = part["body"]["data"]

    if body_data:
        try:
            decoded = base64.urlsafe_b64decode(body_data).decode("utf-8", errors="ignore")
            body_preview = strip_html(decoded) if "<" in decoded else decoded[:500]
        except Exception:
            body_preview = snippet

    # Build direct Gmail link
    mail_link = build_mail_link(msg_id)

    return {
        "id": msg_id,
        "subject": subject,
        "sender": sender,
        "date": date,
        "snippet": snippet,
        "body_preview": body_preview,
        "mail_link": mail_link,
    }


def build_mail_link(message_id):
    """Build a direct Gmail link that opens the specific email."""
    return f"https://mail.google.com/mail/u/0/#inbox/{message_id}"


def fetch_emails(days_back=1, max_results=50):
    """
    Fetch recent emails from Gmail inbox.

    Args:
        days_back: Number of days to look back
        max_results: Maximum number of emails to fetch

    Returns:
        List of email dicts with id, subject, sender, date, snippet,
        body_preview, and mail_link
    """
    service = get_gmail_service()

    # Build date query
    after_date = (datetime.now() - timedelta(days=days_back)).strftime("%Y/%m/%d")
    query = f"in:inbox after:{after_date}"

    print(f"📧 Fetching emails from the last {days_back} day(s)...")

    # Get message IDs
    results = service.users().messages().list(
        userId="me", q=query, maxResults=max_results
    ).execute()

    messages = results.get("messages", [])

    if not messages:
        print("No new emails found.")
        return []

    print(f"Found {len(messages)} email(s). Extracting details...")

    # Extract data for each email
    emails = []
    for i, msg in enumerate(messages):
        try:
            email_data = extract_email_data(service, msg["id"])
            emails.append(email_data)
            if (i + 1) % 10 == 0:
                print(f"  Processed {i + 1}/{len(messages)} emails...")
        except Exception as e:
            print(f"  ⚠️ Error processing email {msg['id']}: {e}")
            continue

    print(f"✅ Successfully fetched {len(emails)} email(s)")
    return emails


if __name__ == "__main__":
    # Quick test: fetch last day's emails
    emails = fetch_emails(days_back=1, max_results=5)
    for email in emails:
        print(f"\n📬 {email['subject']}")
        print(f"   From: {email['sender']}")
        print(f"   Link: {email['mail_link']}")
        print(f"   Preview: {email['snippet'][:100]}...")
