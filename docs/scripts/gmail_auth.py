#!/usr/bin/env python3
"""
One-time (or refresh-as-needed) OAuth authorization for Gmail read-only access.

Usage:
    python scripts/gmail_auth.py --credentials /path/to/credentials.json --token /path/to/token.json

On first run this opens a browser window for the user to sign in to their Google
account and grant read-only Gmail access. The resulting token is cached to
--token so future runs (including fetch_emails.py) don't need to re-authorize
until the token is revoked or expires without a refresh token.

Requires a Google Cloud OAuth "Desktop app" client. See SETUP.md for how to
create credentials.json.
"""
import argparse
import os
import sys

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


def main():
    parser = argparse.ArgumentParser(description="Authorize Gmail read-only access")
    parser.add_argument(
        "--credentials",
        default="credentials.json",
        help="Path to the OAuth client secrets file downloaded from Google Cloud Console",
    )
    parser.add_argument(
        "--token",
        default="token.json",
        help="Path where the resulting access/refresh token will be cached",
    )
    args = parser.parse_args()

    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        print(
            "Missing dependencies. Install them with:\n"
            "  pip install -r requirements.txt",
            file=sys.stderr,
        )
        sys.exit(1)

    if not os.path.exists(args.credentials):
        print(
            f"Credentials file not found at {args.credentials}.\n"
            "Download an OAuth 'Desktop app' client secrets file from Google Cloud "
            "Console, rename it to credentials.json, and put it in this folder. "
            "See SETUP.md (Step 3) for step-by-step instructions.",
            file=sys.stderr,
        )
        sys.exit(1)

    creds = None
    if os.path.exists(args.token):
        creds = Credentials.from_authorized_user_file(args.token, SCOPES)

    if creds and creds.valid:
        print(f"Existing token at {args.token} is still valid. Nothing to do.")
        return

    # Try a silent refresh first; fall back to a fresh browser sign-in.
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except Exception:
            print("Saved sign-in expired or was revoked. Starting a fresh sign-in...")
            creds = None

    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file(args.credentials, SCOPES)
        creds = flow.run_local_server(port=0)

    with open(args.token, "w") as f:
        f.write(creds.to_json())
    print(f"Authorization successful. Token saved to {args.token}")


if __name__ == "__main__":
    main()
