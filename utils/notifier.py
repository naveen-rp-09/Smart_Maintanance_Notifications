# utils/notifier.py
import os
import smtplib
from twilio.rest import Client
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# === Cooldown Tracker ===
last_sms_time = None

# === Twilio Credentials from Environment Variables ===
account_sid = os.getenv("TWILIO_ACCOUNT_SID")
auth_token = os.getenv("TWILIO_AUTH_TOKEN")
twilio_number = os.getenv("TWILIO_PHONE_NUMBER")
admin_number = os.getenv("ADMIN_PHONE_NUMBER")

# === Email Credentials from Environment Variables ===
EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASS = os.getenv("EMAIL_PASS")
EMAIL_TO = os.getenv("EMAIL_TO")