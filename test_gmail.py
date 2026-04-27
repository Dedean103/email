"""
Test script for Gmail handler.
Run this to verify your Gmail setup works correctly.
"""

import os
import pandas
import numpy
from gmail_handler import GmailHandler


def test_gmail_setup():
    """Test Gmail credentials and basic operations."""

    print("=" * 60)
    print("GMAIL HANDLER TEST")
    print("=" * 60)

    # Step 1: Check credentials
    print("\n1. Checking credentials...")
    email_addr = os.getenv("GMAIL_ADDRESS")
    app_password = os.getenv("GMAIL_APP_PASSWORD")

    if not email_addr:
        print("   ✗ GMAIL_ADDRESS not set")
        return False
    else:
        print(f"   ✓ GMAIL_ADDRESS: {email_addr}")

    if not app_password:
        print("   ✗ GMAIL_APP_PASSWORD not set")
        return False
    else:
        print(f"   ✓ GMAIL_APP_PASSWORD: {'*' * len(app_password)}")

    # Step 2: Initialize handler
    print("\n2. Initializing Gmail handler...")
    try:
        handler = GmailHandler(email_addr, app_password)
        print("   ✓ Handler initialized successfully")
    except Exception as e:
        print(f"   ✗ Failed to initialize: {e}")
        return False

    # Step 3: Test receiving emails
    print("\n3. Testing email retrieval (fetching 5 most recent emails)...")
    try:
        emails = handler.receive_emails(folder="INBOX", limit=5, unread_only=False)
        if emails:
            print(f"   ✓ Successfully retrieved {len(emails)} emails")
            print("\n   Sample emails:")
            for i, email_data in enumerate(emails, 1):
                subject = email_data['subject'][:50]
                from_addr = email_data['from'][:40]
                print(f"      {i}. From: {from_addr}")
                print(f"         Subject: {subject}")
        else:
            print("   ⚠ No emails found in INBOX (this is OK, just means empty)")
    except Exception as e:
        print(f"   ✗ Failed to retrieve emails: {e}")
        return False

    # Step 4: Test sending email
    print("\n4. Testing email sending (sending to yourself)...")
    try:
        result = handler.send_email(
            to_address=email_addr,
            subject="Gmail Handler Test - Ignore This",
            body="This is a test email from the Gmail handler script.\n\nIf you received this, the setup is working correctly!"
        )
        if result:
            print("   ✓ Email sent successfully")
        else:
            print("   ✗ Email sending failed")
            return False
    except Exception as e:
        print(f"   ✗ Failed to send email: {e}")
        return False

    # Step 5: Test fetching unread emails
    print("\n5. Testing unread emails...")
    try:
        unread = handler.receive_emails(folder="INBOX", unread_only=True, limit=3)
        print(f"   ✓ Found {len(unread)} unread emails")
    except Exception as e:
        print(f"   ✗ Failed to fetch unread: {e}")
        return False

    print("\n" + "=" * 60)
    print("✓ ALL TESTS PASSED!")
    print("=" * 60)
    return True


if __name__ == "__main__":
    success = test_gmail_setup()
    exit(0 if success else 1)
