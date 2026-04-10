"""
setup_gmail.py — One-time Gmail OAuth2 setup helper.

Run this script first to authenticate with your Gmail account.
It will open a browser window for Google sign-in, then save 
the token locally for future use.

Prerequisites:
  1. Go to https://console.cloud.google.com/
  2. Create a new project (or use existing)
  3. Enable the Gmail API
  4. Go to Credentials → Create OAuth 2.0 Client ID (Desktop App)
  5. Download the JSON and save it as 'credentials.json' in this folder
"""

import os
import sys
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from dotenv import load_dotenv

load_dotenv()

# Read-only Gmail access — safe, cannot modify emails
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

def setup():
    """Run the OAuth2 flow and save token.json."""
    creds_path = os.getenv("GOOGLE_CREDENTIALS_PATH", "credentials.json")

    if not os.path.exists(creds_path):
        print("=" * 60)
        print("ERROR: credentials.json not found!")
        print("=" * 60)
        print()
        print("Follow these steps to get it:")
        print("  1. Go to https://console.cloud.google.com/")
        print("  2. Create a project (or select existing)")
        print("  3. Enable 'Gmail API' in APIs & Services")
        print("  4. Go to Credentials → Create Credentials")
        print("     → OAuth 2.0 Client ID → Desktop App")
        print("  5. Download JSON → save as 'credentials.json' here")
        print(f"     Expected path: {os.path.abspath(creds_path)}")
        sys.exit(1)

    creds = None
    token_path = "token.json"

    # Check if we already have a valid token
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)

    # If no valid creds, run the OAuth flow
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("Token expired, refreshing...")
            creds.refresh(Request())
        else:
            print("Opening browser for Google Sign-In...")
            print("(Allow access to read your Gmail)")
            flow = InstalledAppFlow.from_client_secrets_file(creds_path, SCOPES)
            creds = flow.run_local_server(port=0)

        # Save the token for future runs
        with open(token_path, "w") as token_file:
            token_file.write(creds.to_json())
        print(f"\n✅ Token saved to {os.path.abspath(token_path)}")
    else:
        print("✅ Valid token already exists!")

    print("\nSetup complete. You can now run the agent.")
    return creds

if __name__ == "__main__":
    setup()
