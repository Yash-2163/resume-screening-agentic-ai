import os
from datetime import datetime
from pathlib import Path

class AttachmentExtractor:
    """Extract only PDF/DOCX attachments from emails."""

    def __init__(self, base_dir="./output/resumes"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def save(self, email_obj):
        """Save resume attachments. Returns list of saved files."""
        saved_files = []
        sender = email_obj.SenderEmailAddress or "unknown"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_sender = "".join(c for c in sender if c.isalnum() or c in "._-")

        target_dir = self.base_dir / f"{safe_sender}_{timestamp}"
        target_dir.mkdir(parents=True, exist_ok=True)

        for att in email_obj.Attachments:
            name = att.FileName.lower()
            if name.endswith(".pdf") or name.endswith(".docx"):
                file_path = target_dir / att.FileName
                try:
                    att.SaveAsFile(str(file_path))
                    saved_files.append(str(file_path))
                    print(f"Debug: Saved attachment {att.FileName}")
                except Exception as e:
                    print(f"Debug: Failed to save {att.FileName}: {e}")

        return saved_files
