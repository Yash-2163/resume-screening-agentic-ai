import json
from pathlib import Path
from email_reader import EmailReader
from attachment_extractor import AttachmentExtractor

OUTPUT_EMAIL_JSON = Path("./output/emails.json").resolve()

def main():
    try:
        reader = EmailReader(folder_name="resumes_CFO_role")
    except Exception as e:
        print(f"Failed to initialize EmailReader: {e}")
        return

    extractor = AttachmentExtractor(base_dir=str(Path("./output/resumes").resolve()))

    emails = reader.fetch_emails()
    export_data = []

    for email in emails:
        # skip non-mail items
        if not hasattr(email, "SenderEmailAddress"):
            print(f"Debug: Skipping non-mail item")
            continue

        print(f"Debug: Processing email from {email.SenderName}")
        metadata = {
            "from_name": email.SenderName,
            "from_email": email.SenderEmailAddress,
            "subject": email.Subject,
            "received_time": str(email.ReceivedTime),
            "has_attachments": email.Attachments.Count > 0,
        }

        if email.Attachments.Count > 0:
            saved = extractor.save(email)
            metadata["saved_attachments"] = saved

        export_data.append(metadata)

    # Save JSON record of processed emails
    Path("./output").mkdir(exist_ok=True)
    with open(OUTPUT_EMAIL_JSON, "w", encoding="utf-8") as f:
        json.dump(export_data, f, indent=2)

    print(f"✓ Completed. Exported {len(export_data)} emails.")
    print(f"Email JSON log: {OUTPUT_EMAIL_JSON}")
    print("Resumes saved in: ./output/resumes/")

if __name__ == "__main__":
    main()
