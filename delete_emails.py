"""
delete_emails.py
================
Reads a JSON file of Gmail message IDs (produced by fetch_unread_emails.py)
and permanently deletes every email in that list using the Gmail API.

WARNING: Deletion via the Gmail API is PERMANENT and bypasses Trash.
         Make sure you have reviewed unread_emails.json before running.

Usage:
    python delete_emails.py                        # uses unread_emails.json
    python delete_emails.py my_emails.json         # uses a custom file

Setup instructions are in README.md.
"""

import json
import os
import sys
import time

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Requires the full modify/delete scope (not readonly).
SCOPES = ["https://mail.google.com/"]

DEFAULT_INPUT_FILE = "unread_emails.json"

# Gmail batch-delete accepts up to 1 000 IDs per request.
BATCH_SIZE = 1000


def get_gmail_service():
    """Authenticate and return a Gmail API service object."""
    creds = None

    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                "credentials.json", SCOPES
            )
            creds = flow.run_local_server(port=0)

        with open("token.json", "w") as token_file:
            token_file.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def load_email_ids(filepath):
    """Load message IDs from a JSON file.

    Accepts both formats:
        - [{"id": "abc123", "threadId": "..."}, ...]   (output of fetch script)
        - ["abc123", "def456", ...]                     (plain list of IDs)
    """
    with open(filepath) as f:
        data = json.load(f)

    if not data:
        return []

    if isinstance(data[0], dict):
        return [item["id"] for item in data]

    return list(data)


def batch_delete(service, message_ids, user_id="me"):
    """Delete messages in batches of up to BATCH_SIZE."""
    total = len(message_ids)
    deleted = 0

    for start in range(0, total, BATCH_SIZE):
        chunk = message_ids[start : start + BATCH_SIZE]
        try:
            service.users().messages().batchDelete(
                userId=user_id,
                body={"ids": chunk},
            ).execute()
            deleted += len(chunk)
            print(f"Deleted {deleted}/{total} emails...")
        except HttpError as err:
            print(f"Error deleting batch starting at index {start}: {err}")
            # Wait briefly before continuing to the next batch.
            time.sleep(2)

    return deleted


def confirm_deletion(count):
    """Ask the user to confirm before deleting."""
    answer = input(
        f"\nAbout to PERMANENTLY delete {count} email(s).\n"
        "This cannot be undone. Type 'yes' to continue: "
    ).strip().lower()
    return answer == "yes"


def main():
    input_file = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_INPUT_FILE

    if not os.path.exists(input_file):
        print(f"Error: '{input_file}' not found.")
        print(
            "Run fetch_unread_emails.py first to generate the email ID list,\n"
            "or provide a JSON file as the first argument."
        )
        sys.exit(1)

    email_ids = load_email_ids(input_file)

    if not email_ids:
        print("No email IDs found in the file. Nothing to delete.")
        sys.exit(0)

    print(f"Loaded {len(email_ids)} email ID(s) from '{input_file}'.")

    if not confirm_deletion(len(email_ids)):
        print("Deletion cancelled.")
        sys.exit(0)

    service = get_gmail_service()
    deleted = batch_delete(service, email_ids)

    print(f"\nDone. {deleted} email(s) permanently deleted.")


if __name__ == "__main__":
    main()
