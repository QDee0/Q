import os
import smtplib
import imaplib
import email
from email.mime.text import MIMEText
import urllib.request
import json

def send_gmail(username, password, to_email, subject, body):
    """Sends an email using Gmail SMTP server. Username is your gmail, password is a Gmail App Password."""
    try:
        msg = MIMEText(body)
        msg['Subject'] = subject
        msg['From'] = username
        msg['To'] = to_email
        
        # Connect to Gmail SMTP
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(username, password)
            server.sendmail(username, to_email, msg.as_string())
        return True, "Лист успішно надіслано!"
    except Exception as e:
        return False, f"Помилка надсилання листа: {e}"

def get_gmail_unread_count(username, password):
    """Returns the count of unread messages in inbox using Gmail IMAP."""
    try:
        # Connect to Gmail IMAP
        with imaplib.IMAP4_SSL("imap.gmail.com") as mail:
            mail.login(username, password)
            mail.select("inbox")
            status, response = mail.search(None, "UNSEEN")
            unread_msg_nums = response[0].split()
            count = len(unread_msg_nums)
            return True, count
    except Exception as e:
        return False, f"Помилка перевірки пошти: {e}"

def send_discord_webhook(webhook_url, content, username="Q Assistant"):
    """Sends a message to Discord channel via Webhook using built-in urllib."""
    try:
        data = {
            "content": content,
            "username": username
        }
        json_data = json.dumps(data).encode("utf-8")
        req = urllib.request.Request(
            webhook_url,
            data=json_data,
            headers={"Content-Type": "application/json", "User-Agent": "Q-Assistant-Agent"}
        )
        with urllib.request.urlopen(req) as response:
            return True, "Повідомлення надіслано в Discord!"
    except Exception as e:
        return False, f"Помилка надсилання в Discord: {e}"
