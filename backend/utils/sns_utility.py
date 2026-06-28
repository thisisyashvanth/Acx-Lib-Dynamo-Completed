import os
import boto3
from datetime import datetime, timedelta, timezone
from models import book_model, user_model
from models.borrow_model import TransactionStatus
from models import borrow_model

sns_client = boto3.client("sns", region_name=os.getenv("AWS_REGION", "ap-south-1"))

REMINDER_TOPIC_ARN = "arn:aws:sns:ap-south-1:320644769527:acxhange-library-reminders"

FRONTEND_URL = os.getenv("FRONTEND_URL", "https://d3szoiba1cw7de.cloudfront.net")

# Number of days past due_date to send each overdue escalation mail
OVERDUE_FIRST_REMINDER_DAY = 6
OVERDUE_SECOND_REMINDER_DAY = 13


def publish_reset_email(email: str, token: str):
    reset_link = f"{FRONTEND_URL}/reset-password?token={token}"
    message = f"Password reset requested for {email}.\nLink (valid 15 min): {reset_link}"

    sns_client.publish(
        TopicArn=REMINDER_TOPIC_ARN,
        Message=message,
        Subject="Wisdom Hub - Password Reset Request",
    )


def send_due_reminders():
    """
    Sends reminder emails for borrows due tomorrow.
    - If the borrow has been renewed at least once: sends a 'Return' reminder.
    - Otherwise: sends a 'Return or Renew' reminder.
    """
    now = datetime.now(timezone.utc)
    tomorrow_date = (now + timedelta(days=1)).date()

    active_borrows = borrow_model.get_borrows_by_status(TransactionStatus.ACTIVE.value)
    print("Total active borrows:", len(active_borrows))

    for borrow in active_borrows:
        try:
            due_dt = datetime.fromisoformat(borrow["due_date"])
            due_date = due_dt.date()

            if due_date != tomorrow_date:
                continue

            user = user_model.get_user_by_id(borrow["user_id"])
            if not user:
                print("User not found:", borrow["user_id"])
                continue

            book = book_model.get_book_by_id(borrow["book_id"])
            book_title = book["title"] if book else "Unknown"

            issue_dt = datetime.fromisoformat(borrow["issue_date"])
            formatted_issue_date = issue_dt.strftime("%d %b %Y")
            formatted_due_date = due_dt.strftime("%d %b %Y")

            renewal_count = int(borrow.get("renewal_count", 0))

            if renewal_count >= 1:
                # Book was renewed — only return is allowed now
                subject = "WisdomHub Reminder: Library Book Return Due Tomorrow"
                message = f"""Dear {user['name']},

This is a reminder regarding the library book you had taken on {formatted_issue_date} and subsequently renewed once.

Kindly ensure that the book "{book_title}" is returned tomorrow ({formatted_due_date}) in the second half to avoid any further action as per policy.

The timings will be communicated shortly. Kindly ensure the book is brought accordingly.

Thank you for your cooperation.

Best regards,
WisdomHub Library
Acxhange"""
            else:
                # First borrow, not yet renewed — return or renew
                subject = "WisdomHub Reminder: Library Book Due Tomorrow – Return or Renew"
                message = f"""Dear {user['name']},

This is to inform you that the book "{book_title}" issued on {formatted_issue_date} must be either returned or renewed tomorrow ({formatted_due_date}) during the second half of the day.

The timings will be communicated shortly. Kindly ensure the book is brought accordingly for return or renewal.

Thank you for your cooperation.

Best regards,
WisdomHub Library
Acxhange"""

            print(f"Sending due-tomorrow email to {user['email']} | Renewal count: {renewal_count}")

            sns_client.publish(
                TopicArn=REMINDER_TOPIC_ARN,
                Subject=subject,
                Message=message,
            )

        except Exception as e:
            print(f"Error processing borrow {borrow.get('id')}: {str(e)}")


def send_overdue_reminders():
    """
    Sends escalation emails for overdue borrows based on how many days have
    passed since the due_date:
    - Day 6 past due: first gentle reminder (failure to return/renew).
    - Day 13 past due: second escalation mail (non-compliance warning).
    """
    now = datetime.now(timezone.utc)
    today = now.date()

    overdue_borrows = borrow_model.get_borrows_by_status(TransactionStatus.OVERDUE.value)
    print("Total overdue borrows:", len(overdue_borrows))

    for borrow in overdue_borrows:
        try:
            due_dt = datetime.fromisoformat(borrow["due_date"])
            due_date = due_dt.date()
            days_overdue = (today - due_date).days

            if days_overdue not in (OVERDUE_FIRST_REMINDER_DAY, OVERDUE_SECOND_REMINDER_DAY):
                continue

            user = user_model.get_user_by_id(borrow["user_id"])
            if not user:
                print("User not found:", borrow["user_id"])
                continue

            book = book_model.get_book_by_id(borrow["book_id"])
            book_title = book["title"] if book else "Unknown"

            formatted_due_date = due_dt.strftime("%d %b %Y")

            if days_overdue == OVERDUE_FIRST_REMINDER_DAY:
                # First overdue escalation — gentle reminder
                subject = "WisdomHub: Action Required – Library Book Overdue"
                message = f"""Hi {user['name']},

This is a gentle reminder regarding the return or renewal of the issued book "{book_title}".

As informed earlier, the book was due for return on {formatted_due_date}. However, we have not yet received any confirmation from your end.

Kindly share the required confirmation at the earliest to avoid further escalation or policy-related actions.

Best regards,
WisdomHub Library
Acxhange"""

            else:
                # Second overdue escalation — non-compliance warning (day 13)
                subject = "WisdomHub: Urgent – Library Book Overdue (Escalation)"
                message = f"""Hi {user['name']},

This is to escalate that we have not received any official confirmation from your end regarding the return or renewal of the issued book "{book_title}", despite prior intimation.

Please note that the book was due for return on {formatted_due_date}. In the absence of action from your end, it will be treated as non-compliance, and necessary actions will be taken as per policy.

Best regards,
WisdomHub Library
Acxhange"""

            print(
                f"Sending overdue email (day {days_overdue}) to {user['email']} "
                f"| Borrow ID: {borrow.get('id')}"
            )

            sns_client.publish(
                TopicArn=REMINDER_TOPIC_ARN,
                Subject=subject,
                Message=message,
            )

        except Exception as e:
            print(f"Error processing overdue borrow {borrow.get('id')}: {str(e)}")