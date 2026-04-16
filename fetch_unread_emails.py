"""
fetch_unread_emails.py
======================
Connects to Gmail via the Gmail API, fetches all unread email IDs
in the specified account, and saves them to unread_emails.json.

Setup instructions are in README.md.
"""

import json
import os

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# If you change these scopes, delete token.json and re-authenticate.
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

OUTPUT_FILE = "unread_emails.json"


def get_gmail_service():
    """Authenticate and return a Gmail API service object."""
    creds = None

    # token.json stores the user's access/refresh tokens and is created
    # automatically on first login.
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    # If there are no valid credentials, prompt the user to log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            # credentials.json is the OAuth client secret downloaded from
            # Google Cloud Console (see README.md for instructions).
            flow = InstalledAppFlow.from_client_secrets_file(
                "credentials.json", SCOPES
            )
            creds = flow.run_local_server(port=0)

        # Save the credentials for the next run.
        with open("token.json", "w") as token_file:
            token_file.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def fetch_unread_email_ids(service, user_id="me"):
    """Return a list of message IDs for all unread emails."""
    email_ids = []
    page_token = None

    print("Fetching unread emails...")

    while True:
        kwargs = {
            "userId": user_id,
            "q": "is:unread",
            "maxResults": 500,
        }
        if page_token:
            kwargs["pageToken"] = page_token

        response = service.users().messages().list(**kwargs).execute()
        messages = response.get("messages", [])
        email_ids.extend(messages)

        page_token = response.get("nextPageToken")
        if not page_token:
            break

    return email_ids


def main():
    service = get_gmail_service()
    messages = fetch_unread_email_ids(service)

    print(f"Found {len(messages)} unread email(s).")

    with open(OUTPUT_FILE, "w") as f:
        json.dump(messages, f, indent=2)

    print(f"Email IDs saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
