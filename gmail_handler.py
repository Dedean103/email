"""
Gmail email handler using SMTP/IMAP with app passwords.

Setup instructions:
1. Enable 2FA on your Gmail account (accounts.google.com/security)
2. Generate an app password (accounts.google.com/apppasswords)
3. Store credentials in environment variables:
   - GMAIL_ADDRESS: your email@gmail.com
   - GMAIL_APP_PASSWORD: your app password
"""

import smtplib
import imaplib
import email
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import decode_header
from typing import List, Dict, Optional


class GmailHandler:
    """Handle Gmail send and receive operations."""

    GMAIL_SMTP_SERVER = "smtp.gmail.com"
    GMAIL_SMTP_PORT = 587
    GMAIL_IMAP_SERVER = "imap.gmail.com"
    GMAIL_IMAP_PORT = 993

    def __init__(self, email_address: str = None, app_password: str = None):
        """
        Initialize Gmail handler with credentials.

        Args:
            email_address: Gmail address (or set GMAIL_ADDRESS env var)
            app_password: App password (or set GMAIL_APP_PASSWORD env var)
        """
        self.email_address = email_address or os.getenv("GMAIL_ADDRESS")
        self.app_password = app_password or os.getenv("GMAIL_APP_PASSWORD")

        if not self.email_address or not self.app_password:
            raise ValueError(
                "Email address and app password required. "
                "Set GMAIL_ADDRESS and GMAIL_APP_PASSWORD env vars or pass them as arguments."
            )

    def send_email(
        self,
        to_address: str,
        subject: str,
        body: str,
        is_html: bool = False,
        cc: List[str] = None,
        bcc: List[str] = None
    ) -> bool:
        """
        Send an email via Gmail SMTP.

        Args:
            to_address: Recipient email address
            subject: Email subject
            body: Email body content
            is_html: Whether body is HTML (default: plain text)
            cc: List of CC addresses
            bcc: List of BCC addresses

        Returns:
            True if successful, False otherwise
        """
        try:
            # Create message
            msg = MIMEMultipart("alternative")
            msg["From"] = self.email_address
            msg["To"] = to_address
            msg["Subject"] = subject

            if cc:
                msg["Cc"] = ", ".join(cc)

            # Attach body
            mime_type = "html" if is_html else "plain"
            msg.attach(MIMEText(body, mime_type))

            # Prepare recipients
            recipients = [to_address]
            if cc:
                recipients.extend(cc)
            if bcc:
                recipients.extend(bcc)

            # Send via SMTP
            with smtplib.SMTP(self.GMAIL_SMTP_SERVER, self.GMAIL_SMTP_PORT) as server:
                server.starttls()
                server.login(self.email_address, self.app_password)
                server.sendmail(self.email_address, recipients, msg.as_string())

            print(f"✓ Email sent to {to_address}")
            return True

        except Exception as e:
            print(f"✗ Failed to send email: {e}")
            return False

    def receive_emails(
        self,
        folder: str = "INBOX",
        unread_only: bool = False,
        limit: int = 10
    ) -> List[Dict]:
        """
        Receive emails from Gmail IMAP.

        Args:
            folder: IMAP folder to read from (default: INBOX)
            unread_only: Only fetch unread emails
            limit: Maximum number of emails to fetch

        Returns:
            List of email dictionaries with keys: from, to, subject, body, date
        """
        emails = []
        try:
            with imaplib.IMAP4_SSL(self.GMAIL_IMAP_SERVER, self.GMAIL_IMAP_PORT) as imap:
                imap.login(self.email_address, self.app_password)
                imap.select(folder)

                # Search criteria
                search_criteria = "UNSEEN" if unread_only else "ALL"
                status, message_ids = imap.search(None, search_criteria)

                if status != "OK":
                    print(f"✗ Failed to search emails")
                    return emails

                # Get message IDs and limit results
                msg_ids = message_ids[0].split()[-limit:] if message_ids[0] else []

                for msg_id in msg_ids:
                    try:
                        status, msg_data = imap.fetch(msg_id, "(RFC822)")
                        if status != "OK":
                            continue

                        # Parse email
                        msg = email.message_from_bytes(msg_data[0][1])

                        # Extract headers
                        from_addr = msg.get("From", "Unknown")
                        to_addr = msg.get("To", "Unknown")
                        subject = decode_header_value(msg.get("Subject", "No Subject"))
                        date = msg.get("Date", "Unknown")

                        # Extract body
                        body = extract_email_body(msg)

                        emails.append({
                            "from": from_addr,
                            "to": to_addr,
                            "subject": subject,
                            "body": body,
                            "date": date
                        })

                    except Exception as e:
                        print(f"✗ Error parsing email {msg_id}: {e}")
                        continue

            print(f"✓ Retrieved {len(emails)} emails from {folder}")
            return emails

        except Exception as e:
            print(f"✗ Failed to receive emails: {e}")
            return []

    def mark_as_read(self, folder: str = "INBOX", unread_only: bool = True) -> bool:
        """
        Mark emails as read.

        Args:
            folder: IMAP folder
            unread_only: Only mark unread emails (default: True)

        Returns:
            True if successful
        """
        try:
            with imaplib.IMAP4_SSL(self.GMAIL_IMAP_SERVER, self.GMAIL_IMAP_PORT) as imap:
                imap.login(self.email_address, self.app_password)
                imap.select(folder)

                search_criteria = "UNSEEN" if unread_only else "ALL"
                status, message_ids = imap.search(None, search_criteria)

                if status != "OK" or not message_ids[0]:
                    return True

                for msg_id in message_ids[0].split():
                    imap.store(msg_id, "+FLAGS", "\\Seen")

            print(f"✓ Marked emails as read in {folder}")
            return True

        except Exception as e:
            print(f"✗ Failed to mark emails as read: {e}")
            return False


def decode_header_value(header_value: str) -> str:
    """Decode email header value (handles encoded strings)."""
    if not header_value:
        return ""

    decoded_parts = []
    for part, encoding in decode_header(header_value):
        if isinstance(part, bytes):
            part = part.decode(encoding or "utf-8", errors="replace")
        decoded_parts.append(part)

    return "".join(decoded_parts)


def extract_email_body(msg) -> str:
    """Extract plain text body from email message."""
    body = ""

    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()

            if content_type == "text/plain":
                try:
                    body = part.get_payload(decode=True).decode("utf-8", errors="replace")
                    break
                except Exception:
                    continue
            elif content_type == "text/html" and not body:
                try:
                    body = part.get_payload(decode=True).decode("utf-8", errors="replace")
                except Exception:
                    continue
    else:
        try:
            body = msg.get_payload(decode=True).decode("utf-8", errors="replace")
        except Exception:
            body = msg.get_payload()

    return body.strip()


if __name__ == "__main__":
    # Example usage
    handler = GmailHandler()

    # Send email
    handler.send_email(
        to_address="recipient@example.com",
        subject="Test Email",
        body="This is a test email sent from Python!"
    )

    # Receive emails
    emails = handler.receive_emails(unread_only=True, limit=5)
    for email_data in emails:
        print(f"\nFrom: {email_data['from']}")
        print(f"Subject: {email_data['subject']}")
        print(f"Body preview: {email_data['body'][:100]}...")

    # Mark as read
    handler.mark_as_read()
