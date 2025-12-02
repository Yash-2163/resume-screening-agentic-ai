# -*- coding: utf-8 -*-
"""Extract resumes from Outlook emails."""
import json
import sys
import os
from pathlib import Path

# Force UTF-8 encoding for Windows console
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Add email_reader to path
sys.path.insert(0, str(Path(__file__).parent / "email_reader"))

from email_reader import EmailReader
from attachment_extractor import AttachmentExtractor
from config import RESUMES_DIR, OUTPUT_DIR

PROCESSED_EMAILS_FILE = OUTPUT_DIR / "processed_emails.json"

def load_processed_emails():
    """Load list of already processed email IDs."""
    if PROCESSED_EMAILS_FILE.exists():
        try:
            with open(PROCESSED_EMAILS_FILE, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if content:
                    return json.loads(content)
        except (json.JSONDecodeError, IOError):
            pass
    return {}

def save_processed_emails(processed):
    """Save processed email IDs."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    with open(PROCESSED_EMAILS_FILE, 'w', encoding='utf-8') as f:
        json.dump(processed if processed else {}, f, indent=2, ensure_ascii=False)

def get_email_id(email):
    """Generate unique ID for email."""
    try:
        return f"{email.SenderEmailAddress}_{email.Subject}_{str(email.ReceivedTime)}"
    except:
        return f"{email.Subject}_{str(email.ReceivedTime)}"

def main():
    print("=" * 80)
    print("RESUME EXTRACTION FROM OUTLOOK")
    print("=" * 80)
    
    try:
        print("\n[EMAIL] Initializing Outlook connection...")
        reader = EmailReader(folder_name="resumes_CFO_role")
        print("[OK] Connected to Outlook folder")
        
        print("\n[FETCH] Fetching emails...")
        emails = reader.fetch_emails()
        print(f"[OK] Found {len(emails)} total emails")
        
        # Load previously processed emails
        processed_emails = load_processed_emails()
        print(f"[OK] Previously processed: {len(processed_emails)} emails")
        
        # Create output directories
        resumes_dir = RESUMES_DIR.resolve()
        resumes_dir.mkdir(parents=True, exist_ok=True)
        OUTPUT_DIR.mkdir(exist_ok=True)
        print(f"[OK] Output directory: {resumes_dir}")
        
        extractor = AttachmentExtractor(base_dir=str(resumes_dir))
        
        extracted_count = 0
        skipped_count = 0
        processed_new = 0
        
        for idx, email in enumerate(emails, 1):
            # Skip non-mail items
            if not hasattr(email, "SenderEmailAddress"):
                continue
            
            email_id = get_email_id(email)
            
            # Skip if already processed
            if email_id in processed_emails:
                skipped_count += 1
                continue
            
            processed_new += 1
            
            if email.Attachments.Count > 0:
                print(f"\n  [{idx}] Processing: {email.SenderName}")
                print(f"       Subject: {email.Subject}")
                print(f"       Attachments: {email.Attachments.Count}")
                
                saved = extractor.save(email)
                
                if saved:
                    extracted_count += len(saved)
                    for file in saved:
                        print(f"       [SAVED] {Path(file).name}")
                    
                    processed_emails[email_id] = {
                        "sender": email.SenderName,
                        "email": email.SenderEmailAddress,
                        "subject": email.Subject,
                        "files": saved,
                        "received_time": str(email.ReceivedTime)
                    }
                else:
                    print(f"       [WARN] No PDF/DOCX attachments found")
            else:
                print(f"  [{idx}] {email.SenderName} - No attachments")
        
        # Save updated processed list
        save_processed_emails(processed_emails)
        
        print("\n" + "=" * 80)
        print("EXTRACTION COMPLETED")
        print(f"  New Emails Processed: {processed_new}")
        print(f"  Resumes Extracted: {extracted_count}")
        print(f"  Previously Processed: {skipped_count}")
        print(f"  Total in Database: {len(processed_emails)}")
        print(f"  Saved to: {resumes_dir}")
        print("=" * 80)
        
    except Exception as e:
        print(f"\n[ERROR] {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
