import os
import base64
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from bs4 import BeautifulSoup
import re
import base64

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']


def authenticate_gmail():
    flow = InstalledAppFlow.from_client_secrets_file(
        'credentials.json',
        SCOPES
    )
    creds = flow.run_local_server(port=0)
    return creds


def get_gmail_service(creds):
    service = build('gmail', 'v1', credentials=creds)
    return service



def clean_text(text):
    # Remove URLs
    text = re.sub(r'http\S+', '', text)

    # Remove unsubscribe lines
    text = re.sub(r'unsubscribe.*', '', text, flags=re.IGNORECASE)

    # Remove non-ASCII junk
    text = re.sub(r'[^\x00-\x7F]+', ' ', text)

    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)

    return text.strip()


def extract_body(payload):
    """Recursively extract best text from Gmail payload."""
    body = ""

    if payload.get("mimeType") == "text/plain":
        data = payload.get("body", {}).get("data")
        if data:
            return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")

    if payload.get("mimeType") == "text/html":
        data = payload.get("body", {}).get("data")
        if data:
            html = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
            soup = BeautifulSoup(html, "html.parser")

            for tag in soup(["script", "style"]):
                tag.decompose()

            return soup.get_text(separator=" ")

    # If multipart, recurse
    for part in payload.get("parts", []):
        text = extract_body(part)
        if text:
            return text

    return body


def fetch_emails(service, max_results=1000):
    messages = []
    request = service.users().messages().list(
        userId='me',
        q="in:anywhere",
        maxResults=100
    )

    while request and len(messages) < max_results:
        response = request.execute()
        messages.extend(response.get('messages', []))
        request = service.users().messages().list_next(request, response)

    messages = messages[:max_results]

    email_data = []

    for msg in messages:
        msg_detail = service.users().messages().get(
            userId='me',
            id=msg['id'],
            format='full'
        ).execute()

        # your extraction logic continues...


        headers = msg_detail['payload'].get('headers', [])

        subject = ""
        sender = ""
        date = ""

        for header in headers:
            if header['name'] == 'Subject':
                subject = header['value']
            if header['name'] == 'From':
                raw_sender = header['value']
                match = re.search(r'<(.+?)>', raw_sender)
                if match:
                    sender = match.group(1)
                else:
                    sender = raw_sender
            if header['name'] == 'Date':
                date = header['value']

        body = extract_body(msg_detail['payload'])
        body = clean_text(body)[:300]  # limit length

        email_data.append({
            "sender": sender,
            "subject": subject,
            "body": body,
            "date": date
        })

    return email_data
