from flask import Blueprint, render_template, redirect, url_for
from .services.gmail_service import authenticate_gmail, get_gmail_service, fetch_emails
from .models import User, Email
from .extensions import db
import pandas as pd


# ✅ Blueprint must be defined BEFORE routes
main = Blueprint("main", __name__)

@main.route("/")
def dashboard():
    emails = Email.query.order_by(Email.timestamp.desc()).all()
    return render_template("dashboard.html", emails=emails)


@main.route("/login")
def login():
    creds = authenticate_gmail()

    user = User(
        email="myemail@gmail.com",
        access_token=creds.to_json()
    )

    db.session.add(user)
    db.session.commit()

    return redirect(url_for("main.fetch"))


@main.route("/fetch")
def fetch():
    user = User.query.first()
    from .services.classifier import classify_email
    from .services.priority_engine import assign_priority


    from google.oauth2.credentials import Credentials
    import json

    creds = Credentials.from_authorized_user_info(
        json.loads(user.access_token)
    )

    service = get_gmail_service(creds)
    emails = fetch_emails(service)

    for mail in emails:
        combined_text = mail["subject"] + " " + mail["body"]

        category = "Uncategorized"
        confidence = 0.0

        # Temporary simple priority rule
        if "urgent" in combined_text.lower():
            priority = "High"
        else:
            priority = "Low"

        new_email = Email(
            user_id=user.id,
            sender=mail["sender"],
            subject=mail["subject"],
            body=mail["body"],
            category=category,
            confidence=confidence,
            priority=priority
        )

        db.session.add(new_email)

    db.session.commit()

    return f"{len(emails)} emails fetched and stored successfully!"



@main.route("/export_dataset")
def export_dataset():
    user = User.query.first()
    if not user:
        return "No user found. Please login first."


    from google.oauth2.credentials import Credentials
    import json
    

    creds = Credentials.from_authorized_user_info(
        json.loads(user.access_token)
    )
    user = User.query.first()

    

    service = get_gmail_service(creds)
    emails = fetch_emails(service, max_results=1000)

    data = []
    for mail in emails:
        sender = mail["sender"]
        subject = mail["subject"]
        body = mail["body"]

        sender_domain = sender.split("@")[-1] if "@" in sender else ""

        body_short = body[:300]   # 250–300 is ideal

        combined_text = f"[FROM_{sender_domain}] SUBJECT: {subject} BODY: {body_short}"

        data.append({
            "sender": sender_domain,
            "subject": subject,
            "text": combined_text,
            "label": ""
        })


        data.append({
                "sender": sender_domain,
            "subject": subject,
            "text": body,
            "label": ""
        })


    df = pd.DataFrame(data)
    df.to_csv("ml_model/raw_training_data.csv", index=False)

    return "Dataset exported successfully!"