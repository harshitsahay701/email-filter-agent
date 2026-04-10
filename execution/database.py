"""
database.py — SQLite storage layer.

Stores processed emails and their classifications to prevent
duplicate processing and enable summary queries.
"""

import os
import sqlite3
from datetime import datetime, timedelta

# Database path (in project root)
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "emails.db")


def get_connection():
    """Get a SQLite connection with row factory."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create the database tables if they don't exist."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS processed_emails (
            id TEXT PRIMARY KEY,
            subject TEXT,
            sender TEXT,
            date TEXT,
            category TEXT,
            confidence REAL,
            method TEXT,
            matched_keywords TEXT,
            mail_link TEXT,
            snippet TEXT,
            processed_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_processed_at 
        ON processed_emails(processed_at)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_category 
        ON processed_emails(category)
    """)

    conn.commit()
    conn.close()
    print(f"✅ Database initialized at {os.path.abspath(DB_PATH)}")


def is_processed(email_id):
    """Check if an email has already been processed."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM processed_emails WHERE id = ?", (email_id,))
    result = cursor.fetchone()
    conn.close()
    return result is not None


def save_email(email_data, classification):
    """
    Save a processed email and its classification to the database.

    Args:
        email_data: dict with id, subject, sender, date, snippet, mail_link
        classification: dict with category, confidence, method, matched_keywords
    """
    conn = get_connection()
    cursor = conn.cursor()

    matched_kw = ", ".join(classification.get("matched_keywords", []))

    cursor.execute("""
        INSERT OR REPLACE INTO processed_emails 
        (id, subject, sender, date, category, confidence, method, 
         matched_keywords, mail_link, snippet, processed_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        email_data.get("id"),
        email_data.get("subject"),
        email_data.get("sender"),
        email_data.get("date"),
        classification.get("category"),
        classification.get("confidence"),
        classification.get("method"),
        matched_kw,
        email_data.get("mail_link"),
        email_data.get("snippet"),
        datetime.now().isoformat(),
    ))

    conn.commit()
    conn.close()


def save_emails_batch(classified_emails):
    """
    Save a batch of classified emails.

    Args:
        classified_emails: list of (email_data, classification) tuples
    """
    conn = get_connection()
    cursor = conn.cursor()

    saved = 0
    skipped = 0

    for email_data, classification in classified_emails:
        matched_kw = ", ".join(classification.get("matched_keywords", []))

        try:
            cursor.execute("""
                INSERT OR IGNORE INTO processed_emails 
                (id, subject, sender, date, category, confidence, method, 
                 matched_keywords, mail_link, snippet, processed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                email_data.get("id"),
                email_data.get("subject"),
                email_data.get("sender"),
                email_data.get("date"),
                classification.get("category"),
                classification.get("confidence"),
                classification.get("method"),
                matched_kw,
                email_data.get("mail_link"),
                email_data.get("snippet"),
                datetime.now().isoformat(),
            ))

            if cursor.rowcount > 0:
                saved += 1
            else:
                skipped += 1
        except Exception as e:
            print(f"  ⚠️ Error saving email {email_data.get('id')}: {e}")

    conn.commit()
    conn.close()
    print(f"💾 Saved {saved} new email(s), skipped {skipped} duplicate(s)")


def get_emails_since(days_back=1, category=None):
    """
    Get processed emails since N days ago.

    Args:
        days_back: Number of days to look back
        category: Optional category filter

    Returns:
        List of email dicts
    """
    conn = get_connection()
    cursor = conn.cursor()

    since = (datetime.now() - timedelta(days=days_back)).isoformat()

    if category:
        cursor.execute(
            "SELECT * FROM processed_emails WHERE processed_at >= ? AND category = ? ORDER BY processed_at DESC",
            (since, category),
        )
    else:
        cursor.execute(
            "SELECT * FROM processed_emails WHERE processed_at >= ? ORDER BY processed_at DESC",
            (since,),
        )

    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]


def get_stats():
    """Get overall statistics."""
    conn = get_connection()
    cursor = conn.cursor()

    stats = {}

    # Total emails
    cursor.execute("SELECT COUNT(*) as total FROM processed_emails")
    stats["total"] = cursor.fetchone()["total"]

    # By category
    cursor.execute("""
        SELECT category, COUNT(*) as count 
        FROM processed_emails 
        GROUP BY category 
        ORDER BY count DESC
    """)
    stats["by_category"] = {row["category"]: row["count"] for row in cursor.fetchall()}

    # By method
    cursor.execute("""
        SELECT method, COUNT(*) as count 
        FROM processed_emails 
        GROUP BY method
    """)
    stats["by_method"] = {row["method"]: row["count"] for row in cursor.fetchall()}

    # Today's count
    today = datetime.now().replace(hour=0, minute=0, second=0).isoformat()
    cursor.execute(
        "SELECT COUNT(*) as count FROM processed_emails WHERE processed_at >= ?",
        (today,),
    )
    stats["today"] = cursor.fetchone()["count"]

    conn.close()
    return stats


# Initialize DB on import
init_db()


if __name__ == "__main__":
    # Quick test
    init_db()

    # Insert a test email
    test_email = {
        "id": "test123",
        "subject": "Test Job Opening",
        "sender": "hr@test.com",
        "date": "2026-03-10",
        "snippet": "Exciting opportunity...",
        "mail_link": "https://mail.google.com/mail/u/0/#inbox/test123",
    }
    test_classification = {
        "category": "jobs",
        "confidence": 0.9,
        "method": "keyword",
        "matched_keywords": ["job", "opportunity"],
    }

    save_email(test_email, test_classification)
    print(f"Is processed: {is_processed('test123')}")

    emails = get_emails_since(days_back=1)
    print(f"Emails since yesterday: {len(emails)}")

    stats = get_stats()
    print(f"Stats: {stats}")
