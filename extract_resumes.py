# -*- coding: utf-8 -*-
"""Extract resumes from Outlook emails using Microsoft Graph."""
import json
import sys
from pathlib import Path

# Add graph email reader to Python path
sys.path.insert(0, str(Path(__file__).parent / "read_email_through_graph"))

from email_reader import EmailReader
from config import RESUMES_DIR, OUTPUT_DIR

PROCESSED_EMAILS_FILE = OUTPUT_DIR / "processed_emails.json"


def load_processed_emails():
    if PROCESSED_EMAILS_FILE.exists():
        try:
            with open(PROCESSED_EMAILS_FILE, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if content:
                    return json.loads(content)
        except Exception:
            pass
    return {}


def save_processed_emails(processed):
    OUTPUT_DIR.mkdir(exist_ok=True)
    with open(PROCESSED_EMAILS_FILE, "w", encoding="utf-8") as f:
        json.dump(processed if processed else {}, f, indent=2, ensure_ascii=False)


def main():
    print("=" * 80)
    print("RESUME EXTRACTION FROM OUTLOOK (MICROSOFT GRAPH)")
    print("=" * 80)

    pending_login = {"code": None, "url": None}

    def login_callback(user_code, verification_uri):
        pending_login["code"] = user_code
        pending_login["url"] = verification_uri

    # Initialize Graph Email Reader
    print("\n[EMAIL] Initializing Outlook connection...")

    try:
        reader = EmailReader(folder_name="resumes_CFO_role", login_callback=login_callback)
    except StopIteration:
        # Login required – notify Streamlit and exit immediately
        print("LOGIN_REQUIRED")
        print(pending_login["url"])
        print(pending_login["code"])
        return

    print("[OK] Connected to Outlook folder")

    print("\n[FETCH] Fetching emails...")
    emails = reader.fetch_emails()
    print(f"[OK] Found {len(emails)} total emails")

    processed_emails = load_processed_emails()
    print(f"[OK] Previously processed: {len(processed_emails)} emails")

    resumes_dir = RESUMES_DIR.resolve()
    resumes_dir.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(exist_ok=True)

    extracted_count = 0
    skipped_count = 0
    processed_new = 0

    for idx, email in enumerate(emails, 1):
        sender_name = email.get("from", {}).get("emailAddress", {}).get("name", "Unknown")
        sender_email = email.get("from", {}).get("emailAddress", {}).get("address", "")
        subject = email.get("subject", "")
        received_time = email.get("receivedDateTime", "")

        email_id = f"{sender_email}_{subject}_{received_time}"
        if email_id in processed_emails:
            skipped_count += 1
            continue

        processed_new += 1

        if not email.get("hasAttachments", False):
            print(f"  [{idx}] {sender_name} - No attachments")
            continue

        print(f"\n  [{idx}] Processing: {sender_name}")
        print(f"       Subject: {subject}")

        # Directory to save files for this email
        # (handling ":" replacement in timestamp)
        safe_time = received_time.replace(":", "-")
        target_dir = resumes_dir / f"{sender_email}_{safe_time}"

        # Download attachments via Graph
        saved = reader.download_attachments(email["id"], target_dir)

        if saved:
            extracted_count += len(saved)
            for file in saved:
                print(f"       [SAVED] {Path(file).name}")

            processed_emails[email_id] = {
                "sender": sender_name,
                "email": sender_email,
                "subject": subject,
                "files": saved,
                "received_time": received_time,
            }
        else:
            print("       [WARN] No PDF/DOCX attachments found")

    save_processed_emails(processed_emails)

    print("\n" + "=" * 80)
    print("EXTRACTION COMPLETED")
    print(f"  New Emails Processed: {processed_new}")
    print(f"  Resumes Extracted: {extracted_count}")
    print(f"  Previously Processed: {skipped_count}")
    print(f"  Total in Database: {len(processed_emails)}")
    print(f"  Saved to: {resumes_dir}")
    print("=" * 80)


if __name__ == "__main__":
    main()
