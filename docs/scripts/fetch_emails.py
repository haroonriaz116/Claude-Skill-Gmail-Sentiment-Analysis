#!/usr/bin/env python3
"""
Fetch Gmail messages within a date range, grouped by thread, and write them
to a JSON file for downstream sentiment analysis.

Usage:
    python scripts/fetch_emails.py --start 2026-06-01 --end 2026-06-30 \\
        --output emails.json \\
        [--query "from:boss@company.com"] \\
        [--max-messages 200] \\
        [--credentials credentials.json] [--token token.json]

--start / --end are inclusive calendar dates in YYYY-MM-DD format, interpreted
in the Gmail account's local time. Combine with --query to further narrow
results using any valid Gmail search operator (from:, to:, subject:,
label:, has:attachment, etc.) exactly as you'd type it into Gmail search.

Output JSON shape:
{
  "date_range": {"start": "...", "end": "..."},
  "query": "...",
  "thread_count": N,
  "message_count": N,
  "truncated": false,
  "threads": [
    {
      "thread_id": "...",
      "subject": "...",
      "participants": ["alice@example.com", "bob@example.com"],
      "message_count": 3,
      "messages": [
        {
          "id": "...",
          "from": "...",
          "to": "...",
          "date": "2026-06-04T15:22:00Z",
          "body": "plain-text body, truncated to ~3000 chars"
        }
      ]
    }
  ]
}
"""
import argparse
import base64
import datetime
import json
import re
import sys

MAX_BODY_CHARS = 3000


def die(msg):
    print(msg, file=sys.stderr)
    sys.exit(1)


def get_service(credentials_path, token_path):
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
    except ImportError:
        die(
            "Missing dependencies. Install them with:\n"
            "  pip install -r requirements.txt"
        )

    import os

    scopes = ["https://www.googleapis.com/auth/gmail.readonly"]
    if not os.path.exists(token_path):
        die(
            f"No token found at {token_path}. Run scripts/gmail_auth.py first to authorize "
            "access (see SETUP.md)."
        )

    creds = Credentials.from_authorized_user_file(token_path, scopes)
    if not creds.valid:
        if creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception:
                die(
                    f"Your saved sign-in ({token_path}) has expired or been revoked.\n"
                    f"Delete {token_path} and run: python scripts/gmail_auth.py"
                )
            with open(token_path, "w") as f:
                f.write(creds.to_json())
        else:
            die(
                f"Token at {token_path} is invalid and can't be refreshed.\n"
                f"Delete {token_path} and run: python scripts/gmail_auth.py"
            )

    return build("gmail", "v1", credentials=creds)


def strip_html(html):
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"</p>", "\n\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_body(payload):
    """Walk the MIME tree and return the best-effort plain text body."""
    plain, html = None, None

    def walk(part):
        nonlocal plain, html
        mime_type = part.get("mimeType", "")
        body_data = part.get("body", {}).get("data")
        if body_data:
            try:
                decoded = base64.urlsafe_b64decode(body_data.encode("utf-8")).decode(
                    "utf-8", errors="replace"
                )
            except Exception:
                decoded = None
            if decoded:
                if mime_type == "text/plain" and plain is None:
                    plain = decoded
                elif mime_type == "text/html" and html is None:
                    html = decoded
        for sub in part.get("parts", []) or []:
            walk(sub)

    walk(payload)

    if plain:
        text = plain
    elif html:
        text = strip_html(html)
    else:
        text = ""

    text = text.strip()
    if len(text) > MAX_BODY_CHARS:
        text = text[:MAX_BODY_CHARS] + "\n[...truncated...]"
    return text


def header(headers, name):
    for h in headers:
        if h.get("name", "").lower() == name.lower():
            return h.get("value", "")
    return ""


def main():
    parser = argparse.ArgumentParser(description="Fetch Gmail messages within a date range")
    parser.add_argument("--start", required=True, help="Start date, inclusive, YYYY-MM-DD")
    parser.add_argument("--end", required=True, help="End date, inclusive, YYYY-MM-DD")
    parser.add_argument("--query", default="", help="Additional Gmail search operators")
    parser.add_argument("--output", required=True, help="Path to write output JSON")
    parser.add_argument("--max-messages", type=int, default=200, help="Cap on messages fetched")
    parser.add_argument("--credentials", default="credentials.json")
    parser.add_argument("--token", default="token.json")
    args = parser.parse_args()

    try:
        start_date = datetime.datetime.strptime(args.start, "%Y-%m-%d")
        end_date = datetime.datetime.strptime(args.end, "%Y-%m-%d")
    except ValueError:
        die("--start and --end must be in YYYY-MM-DD format")

    # Gmail's 'before:' is exclusive, so add one day to make --end inclusive.
    end_date_exclusive = end_date + datetime.timedelta(days=1)
    date_query = f"after:{start_date.strftime('%Y/%m/%d')} before:{end_date_exclusive.strftime('%Y/%m/%d')}"
    full_query = f"{date_query} {args.query}".strip()

    service = get_service(args.credentials, args.token)

    message_ids = []
    page_token = None
    truncated = False
    while len(message_ids) < args.max_messages:
        resp = (
            service.users()
            .messages()
            .list(
                userId="me",
                q=full_query,
                pageToken=page_token,
                maxResults=min(100, args.max_messages - len(message_ids)),
            )
            .execute()
        )
        message_ids.extend(m["id"] for m in resp.get("messages", []))
        page_token = resp.get("nextPageToken")
        if not page_token:
            break
    else:
        truncated = True

    threads = {}
    for msg_id in message_ids:
        msg = (
            service.users()
            .messages()
            .get(userId="me", id=msg_id, format="full")
            .execute()
        )
        headers = msg.get("payload", {}).get("headers", [])
        thread_id = msg.get("threadId")
        entry = threads.setdefault(
            thread_id,
            {"thread_id": thread_id, "subject": header(headers, "Subject") or "(no subject)",
             "participants": set(), "messages": []},
        )
        from_addr = header(headers, "From")
        to_addr = header(headers, "To")
        entry["participants"].add(from_addr)
        for addr in re.split(r",\s*", to_addr):
            if addr:
                entry["participants"].add(addr)

        internal_ts = int(msg.get("internalDate", "0")) / 1000
        date_iso = datetime.datetime.fromtimestamp(
            internal_ts, datetime.timezone.utc
        ).strftime("%Y-%m-%dT%H:%M:%SZ")

        entry["messages"].append(
            {
                "id": msg_id,
                "from": from_addr,
                "to": to_addr,
                "date": date_iso,
                "body": extract_body(msg.get("payload", {})),
            }
        )

    thread_list = []
    for t in threads.values():
        t["messages"].sort(key=lambda m: m["date"])
        t["participants"] = sorted(t["participants"])
        t["message_count"] = len(t["messages"])
        thread_list.append(t)
    thread_list.sort(key=lambda t: t["messages"][0]["date"] if t["messages"] else "")

    output = {
        "date_range": {"start": args.start, "end": args.end},
        "query": args.query,
        "thread_count": len(thread_list),
        "message_count": len(message_ids),
        "truncated": truncated,
        "threads": thread_list,
    }

    with open(args.output, "w") as f:
        json.dump(output, f, indent=2)

    print(f"Wrote {len(thread_list)} threads ({len(message_ids)} messages) to {args.output}")
    if truncated:
        print(
            f"Warning: hit --max-messages cap of {args.max_messages}; results may be incomplete. "
            "Narrow the date range/query or raise --max-messages.",
            file=sys.stderr,
        )


if __name__ == "__main__":
    main()
