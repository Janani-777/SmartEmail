from .extensions import db
from datetime import datetime


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    access_token = db.Column(db.Text, nullable=True)
    refresh_token = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    emails = db.relationship("Email", backref="user", lazy=True)

    def __repr__(self):
        return f"<User {self.email}>"


class Email(db.Model):
    __tablename__ = "emails"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    sender = db.Column(db.String(200))
    subject = db.Column(db.String(500))
    body = db.Column(db.Text)

    category = db.Column(db.String(100))
    subcategory = db.Column(db.String(100))
    priority = db.Column(db.String(20))
    sentiment = db.Column(db.String(50))
    confidence = db.Column(db.Float)
    confidence = db.Column(db.Float) 

    deadline = db.Column(db.String(100))
    response_required = db.Column(db.Boolean, default=False)

    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Email {self.subject}>"
