
import os
import base64
import re
from unittest import result
import joblib
from email.mime.text import MIMEText
from datetime import datetime, timezone
from datetime import time



from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# ==========================
# SYSTEM MODE
# ==========================
MODE = "production"  # change to "production" when ready


SUMMARY_HOUR = 21   # 9 PM
SUMMARY_MINUTE = 0


ENABLE_PENDING_REPLY = False
ENABLE_DAILY_SUMMARY = False

SCOPES = [
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/calendar'
]


# ==========================
# Gmail Authentication
# ==========================
def authenticate_gmail():
    creds = None
    token_path = os.path.join(BASE_DIR, "token.json")

    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)

   
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            credentials_path = os.path.join(BASE_DIR, "credentials.json")

            flow = InstalledAppFlow.from_client_secrets_file(
                credentials_path, SCOPES)

            creds = flow.run_local_server(port=0)

        with open(token_path, 'w') as token:
            token.write(creds.to_json())


    return build('gmail', 'v1', credentials=creds)


def get_or_create_label(service, label_name):
    labels = service.users().labels().list(userId='me').execute()

    for label in labels['labels']:
        if label['name'].lower() == label_name.lower():
            return label['id']

    label_body = {
        "name": label_name,
        "labelListVisibility": "labelShow",
        "messageListVisibility": "show"
    }

    created_label = service.users().labels().create(
        userId='me',
        body=label_body
    ).execute()

    return created_label['id']


# ==========================
# Load ML Model
# ==========================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

model_path = os.path.join(BASE_DIR, "email_classifier.pkl")
vectorizer_path = os.path.join(BASE_DIR, "tfidf_vectorizer.pkl")

model = joblib.load(model_path)
vectorizer = joblib.load(vectorizer_path)

# ==========================
# Text Cleaning
# ==========================
def clean_text(text):
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"[^a-zA-Z ]", " ", text)
    text = text.lower()
    text = re.sub(r"\s+", " ", text).strip()
    return text


# ==========================
# Priority Detection
# ==========================
def analyze_email_priority(text, category):
    high_priority_keywords = [
        "urgent",
        "immediately",
        "asap",
        "action required",
        "deadline",
        "account suspended",
        "verify immediately",
        "payment failed"
    ]

    text_lower = text.lower()

    # If strong urgency words found → High
    for word in high_priority_keywords:
        if word in text_lower:
            return "High"

    # Otherwise use category-based priority
    if category == "Security":
        return "High"

    if category in ["Job", "Education", "Personal"]:
        return "Medium"

    return "Low"



# ==========================
# Follow-Up Detection
# ==========================
def detect_follow_up(text, category):
    follow_up_phrases = [
        "please confirm",
        "let me know",
        "kindly send",
        "please share",
        "can you",
        "could you",
        "please respond",
        "waiting for your reply",
        "need your response",
        "send me",
        "confirm your availability"
    ]

    text_lower = text.lower()

    # Strong phrase-based detection (applies to all categories)
    for phrase in follow_up_phrases:
        if phrase in text_lower:
            return True

    # Question-based detection only for meaningful categories
    if category in ["Personal", "Job", "Education"]:
        if "?" in text:
            return True

    return False



CATEGORY_THRESHOLDS = {
    "Security": 2,
    "Job": 6,
    "Personal": 12,
    "Education": 12
}


import dateparser
import re
from datetime import timedelta


def extract_datetime_from_text(text):
    text_lower = text.lower()

    # Handle relative phrases
    match = re.search(r"in (the next )?(\d+)\s*(minute|minutes|hour|hours)", text_lower)
    if match:
        value = int(match.group(2))
        unit = match.group(3)

        now = datetime.now().astimezone()

        if "minute" in unit:
            return now + timedelta(minutes=value)
        elif "hour" in unit:
            return now + timedelta(hours=value)

    # Fallback to dateparser
    settings = {
        'PREFER_DATES_FROM': 'future',
        'RELATIVE_BASE': datetime.now(),
        'RETURN_AS_TIMEZONE_AWARE': True
    }

    parsed_date = dateparser.parse(text, settings=settings)

    if parsed_date:
        parsed_date = parsed_date.astimezone()

        # 🚨 Prevent past events
        if parsed_date < datetime.now().astimezone():
            return None

        return parsed_date

    return None


def detect_event_type(text):
    meeting_keywords = ["meeting", "call", "discussion", "demo", "interview", "zoom", "teams"]
    deadline_keywords = ["submit", "deadline", "due", "last date", "assignment", "exam"]

    text_lower = text.lower()

    for word in meeting_keywords:
        if word in text_lower:
            return "Meeting"

    for word in deadline_keywords:
        if word in text_lower:
            return "Deadline"

    return None


def extract_meeting_link(text):
    # Match common meeting platforms
    pattern = r"(https?://[^\s]+)"
    links = re.findall(pattern, text)

    for link in links:
        if any(keyword in link.lower() for keyword in [
            "teams.microsoft.com",
            "zoom.us",
            "meet.google.com",
            "webex.com"
        ]):
            return link

    return None



def create_calendar_event(service, title, event_datetime, event_type, meeting_link=None):
    calendar_service = build('calendar', 'v3', credentials=service._http.credentials)

    if event_type == "Meeting":
        end_time = event_datetime + timedelta(minutes=30)
    else:
        end_time = event_datetime + timedelta(hours=1)

    description_text = f"Auto-created from Email ({event_type})"

    if meeting_link:
        description_text += f"\n\nJoin Meeting:\n{meeting_link}"

    event = {
        'summary': title,
        'description': description_text,
        'start': {
            'dateTime': event_datetime.isoformat(),
            'timeZone': 'Asia/Kolkata',
        },
        'end': {
            'dateTime': end_time.isoformat(),
            'timeZone': 'Asia/Kolkata',
        },
        'reminders': {
            'useDefault': False,
            'overrides': [
                {'method': 'popup', 'minutes': 30},
                {'method': 'popup', 'minutes': 10},
            ],
        },
    }

    calendar_service.events().insert(calendarId='primary', body=event).execute()

    print("📅 Calendar Event Created!")






# ==========================
# Main Execution
# ==========================
def run_email_classifier():
    service = authenticate_gmail()
    profile = service.users().getProfile(userId='me').execute()
    MY_EMAIL = profile['emailAddress']


    results = service.users().messages().list(
        userId='me',
        q="in:inbox is:unread -label:AI-Processed -label:Calendar-Added",
        maxResults=5
    ).execute()

    


    messages = results.get('messages', [])

    print("\n📩 Latest Emails Classification:\n")

    for msg in messages:
        msg_data = service.users().messages().get(
            userId='me',
            id=msg['id']
        
        ).execute()

        

        payload = msg_data['payload']
        headers = payload.get("headers")

        subject = ""
        for header in headers:
            if header["name"] == "Subject":
                subject = header["value"]

        parts = payload.get("parts")
        body = ""

        if parts:
            for part in parts:
                if part["mimeType"] == "text/plain":
                    data = part["body"]["data"]
                    body = base64.urlsafe_b64decode(data).decode("utf-8")
                    break

        email_text = clean_text(subject + " " + body)

        text_vector = vectorizer.transform([email_text])
        prediction = model.predict(text_vector)[0]

        full_text = subject + " " + body

        event_datetime = extract_datetime_from_text(full_text)
        event_type = detect_event_type(full_text)
        meeting_link = extract_meeting_link(full_text)


        calendar_label_id = get_or_create_label(service, "Calendar-Added")

        labels = msg_data.get("labelIds", [])

        event_datetime = extract_datetime_from_text(subject + " " + body)
        event_type = detect_event_type(subject + " " + body)

        if event_datetime and event_type and calendar_label_id not in labels:
            create_calendar_event(service, subject, event_datetime, event_type, meeting_link)

            service.users().messages().modify(
                userId='me',
                id=msg['id'],
                body={'addLabelIds': [calendar_label_id]}
            ).execute()

            print("📌 Calendar-Added label applied")

        print(f"Subject: {subject}")
        print(f"Predicted Category: {prediction}")

        priority = analyze_email_priority(email_text, prediction)
        print(f"Priority Level: {priority}")

        follow_up_needed = detect_follow_up(email_text, prediction)
        print(f"Follow-Up Needed: {follow_up_needed}")


        if MODE == "development":
            print(f"Action: Would apply label '{prediction}'")

        elif MODE == "production":

            # Create predicted category label
            predicted_label_id = get_or_create_label(service, prediction)

            # Create AI-Processed label
            ai_processed_label_id = get_or_create_label(service, "AI-Processed")

            # Start label list
            add_labels = [predicted_label_id, ai_processed_label_id]

            # Add priority labels
            if priority == "High":
                high_priority_label_id = get_or_create_label(service, "High-Priority")
                add_labels.append(high_priority_label_id)

             # Add follow up labels
            if follow_up_needed:
                follow_up_label_id = get_or_create_label(service, "Follow-Up")
                add_labels.append(follow_up_label_id)

           
            service.users().messages().modify(
                userId='me',
                id=msg['id'],
                body={
                    'addLabelIds': add_labels,
                    'removeLabelIds': ['UNREAD']
                }
            ).execute()

            print(f"Action: Applied labels {add_labels} ✅")



        print("-" * 60)

def generate_daily_summary():
    service = authenticate_gmail()

    profile = service.users().getProfile(userId='me').execute()
    MY_EMAIL = profile['emailAddress']

    now = datetime.now()

    # ⏰ Only run after scheduled time
    scheduled_time = time(SUMMARY_HOUR, SUMMARY_MINUTE)

    if now.time() < scheduled_time:
        print("⏳ Not summary time yet. Skipping...")
        return

    # 🔒 Check if summary already sent today
    today_str = now.strftime("%Y/%m/%d")

    existing_summary = service.users().messages().list(
        userId='me',
        q=f'subject:"📊 Daily Email Intelligence Report" after:{today_str}'
    ).execute()

    if existing_summary.get("messages"):
        print("⚠ Daily summary already sent today. Skipping...")
        return

    # ✅ FETCH TODAY'S EMAILS HERE
    results = service.users().messages().list(
        userId='me',
        q="in:inbox newer_than:1d",
        maxResults=200
    ).execute()

    messages = results.get('messages', [])

    total_count = 0
    high_priority_subjects = []
    follow_up_subjects = []
    category_counts = {}

    # Get label mapping (ID → Name)
    label_results = service.users().labels().list(userId='me').execute()
    label_map = {label['id']: label['name'] for label in label_results['labels']}

    for msg in messages:
        msg_data = service.users().messages().get(
            userId='me',
            id=msg['id']
        ).execute()

        labels = msg_data.get("labelIds", [])
        headers = msg_data["payload"]["headers"]

        subject = ""
        for header in headers:
            if header["name"] == "Subject":
                subject = header["value"]

        total_count += 1

        # Count categories
        for label_id in labels:
            label_name = label_map.get(label_id)
            if label_name in ["Job", "Security", "Shopping", "Social", "Personal", "Education", "Promotions"]:
                category_counts[label_name] = category_counts.get(label_name, 0) + 1

        # Collect High Priority
        if any(label_map.get(lid) == "High-Priority" for lid in labels):
            high_priority_subjects.append(subject)

        # Collect Follow-Up
        if any(label_map.get(lid) == "Follow-Up" for lid in labels):
            follow_up_subjects.append(subject)

    # ===== Build Summary Text =====

    summary = f"""
📊 DAILY EMAIL INTELLIGENCE REPORT

Total Emails Today: {total_count}

Category Breakdown:
"""

    for category, count in category_counts.items():
        summary += f"\n{category}: {count}"

    summary += f"""

🔴 High Priority Emails: {len(high_priority_subjects)}
"""

    # Ignore Promotions in detailed preview automatically
    for s in high_priority_subjects[:3]:
        summary += f"\n• {s}"

    summary += f"""

🟡 Follow-Up Required: {len(follow_up_subjects)}
"""

    for s in follow_up_subjects[:3]:
        summary += f"\n• {s}"

    summary += "\n\nStay productive 🚀"

    # ===== Send Email =====

    message = MIMEText(summary)
    message['to'] = MY_EMAIL
    message['subject'] = "📊 Daily Email Intelligence Report"

    raw_message = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode()  

    service.users().messages().send(
        userId='me',
        body={'raw': raw_message}
    ).execute()

    print("✅ Daily summary sent successfully!")


def scan_pending_replies():
    service = authenticate_gmail()
    profile = service.users().getProfile(userId='me').execute()
    MY_EMAIL = profile['emailAddress']

    CATEGORY_THRESHOLDS = {
        "Security": 2,
        "Job": 6,
        "Personal": 12,
        "Education": 12
    }

    # Get label mapping
    label_results = service.users().labels().list(userId='me').execute()
    label_map = {label['id']: label['name'] for label in label_results['labels']}
    reverse_label_map = {v: k for k, v in label_map.items()}

    pending_label_id = get_or_create_label(service, "Pending-Reply")
    followup_label_id = get_or_create_label(service, "Follow-Up")

    results = service.users().threads().list(
        userId='me',
        q="in:inbox newer_than:3d",
        maxResults=100
    ).execute()

    threads = results.get("threads", [])

    print("\n🔎 Scanning Pending Replies...\n")

    for thread in threads:
        thread_data = service.users().threads().get(
            userId='me',
            id=thread['id']
        ).execute()

        messages = thread_data.get("messages", [])
        if not messages:
            continue

        last_message = messages[-1]
        labels = last_message.get("labelIds", [])
        headers = last_message["payload"]["headers"]

        # Detect category from labels
        category = None
        for label_id in labels:
            label_name = label_map.get(label_id)
            if label_name in CATEGORY_THRESHOLDS:
                category = label_name
                break

        if not category:
            continue

        threshold_hours = CATEGORY_THRESHOLDS[category]

        # Extract sender
        sender = ""
        for header in headers:
            if header["name"] == "From":
                sender = header["value"]

        sender_lower = sender.lower()

        if "no-reply" in sender_lower or "noreply" in sender_lower:
            continue

        internal_date = last_message.get("internalDate")
        if not internal_date:
            continue

        email_time = datetime.fromtimestamp(
            int(internal_date) / 1000,
            tz=timezone.utc
        )

        now = datetime.now(timezone.utc)
        diff_hours = (now - email_time).total_seconds() / 3600

        # CASE 1 — You replied
        if MY_EMAIL.lower() in sender_lower:
            remove_labels = []

            if pending_label_id in labels:
                remove_labels.append(pending_label_id)

            if followup_label_id in labels:
                remove_labels.append(followup_label_id)

            if remove_labels:
                service.users().messages().modify(
                    userId='me',
                    id=last_message['id'],
                    body={'removeLabelIds': remove_labels}
                ).execute()

                print("Removed Pending & Follow-Up (You replied)")

            continue

        # CASE 2 — Waiting for reply
        if diff_hours >= threshold_hours:
            if pending_label_id not in labels:
                service.users().messages().modify(
                    userId='me',
                    id=last_message['id'],
                    body={'addLabelIds': [pending_label_id]}
                ).execute()

                print("Added Pending-Reply")

def get_dashboard_data(days=10):

    service = authenticate_gmail()

    results = service.users().messages().list(
        userId='me',
        q=f"in:inbox newer_than:{days}d",

        maxResults=50
    ).execute()

    messages = results.get("messages", [])

    category_counts = {}

    high_priority = 0
    pending_replies = 0
    upcoming_meetings = 0

    high_priority_list = []
    pending_list = []

    label_results = service.users().labels().list(userId='me').execute()
    label_map = {label['id']: label['name'] for label in label_results['labels']}

    for msg in messages:
        msg_data = service.users().messages().get(
            userId='me',
            id=msg['id']
        ).execute()

        labels = msg_data.get("labelIds", [])
        headers = msg_data["payload"]["headers"]

        subject = ""
        sender = ""

        for header in headers:
            if header["name"] == "Subject":
                subject = header["value"]
            if header["name"] == "From":
                sender = header["value"]

        # -------------------------
        # CATEGORY COUNTING (FIXED)
        # -------------------------
        for lid in labels:
            label_name = label_map.get(lid)
            if label_name and label_name in [
                "Job", "Security", "Education",
                "Personal", "Promotions", "Social"
            ]:
                category_counts[label_name] = category_counts.get(label_name, 0) + 1

        # High Priority
        if any(label_map.get(lid) == "High-Priority" for lid in labels):
            high_priority += 1
            gmail_link = f"https://mail.google.com/mail/#search/{msg_data['id']}"

            high_priority_list.append({
                "subject": subject,
                "sender": sender,
                "time": "Recent",
                "gmail_link": gmail_link
            })

        # Pending Reply
        if any(label_map.get(lid) == "Pending-Reply" for lid in labels):
            pending_replies += 1
            gmail_link = f"https://mail.google.com/mail/#search/{msg_data['id']}"

            pending_list.append({
                "subject": subject,
                "sender": sender,
                "time": "Waiting",
                "gmail_link": gmail_link
            })

        # Calendar Added
        if any(label_map.get(lid) == "Calendar-Added" for lid in labels):
            upcoming_meetings += 1

    return {
        "high_priority": high_priority,
        "pending_replies": pending_replies,
        "upcoming_meetings": upcoming_meetings,
        "high_priority_list": high_priority_list[:5],
        "pending_list": pending_list[:5],
        "categories": category_counts
    }


if __name__ == "__main__":
    RUN_PROCESSOR = True
    RUN_PENDING = True
    RUN_SUMMARY = True

    if RUN_PROCESSOR:
        run_email_classifier()

    if RUN_PENDING:
        scan_pending_replies()

    if RUN_SUMMARY:
        generate_daily_summary()


