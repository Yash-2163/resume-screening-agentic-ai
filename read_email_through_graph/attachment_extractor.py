import base64
import requests
from datetime import datetime
from pathlib import Path

class AttachmentExtractor:
    """Extract only PDF/DOCX attachments using Graph API."""

    def __init__(self, base_dir="./output/resumes"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def save(self, email_obj):
        """
        Save resume attachments from a Graph API email object.
        Returns list of saved file paths.
        """
        saved_files = []
        token = email_obj["_token"]               # injected from EmailReader
        email_id = email_obj["id"]

        sender = email_obj.get("from", {}).get("emailAddress", {}).get("address") or "unknown"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_sender = "".join(c for c in sender if c.isalnum() or c in "._-")

        target_dir = self.base_dir / f"{safe_sender}_{timestamp}"
        target_dir.mkdir(parents=True, exist_ok=True)

        # Fetch attachments from Graph
        url = f"https://graph.microsoft.com/v1.0/me/messages/{email_id}/attachments"
        headers = {"Authorization": f"Bearer {token}"}
        attachments = requests.get(url, headers=headers).json().get("value", [])

        for att in attachments:
            if att["@odata.type"] != "#microsoft.graph.fileAttachment":
                continue

            file_name = att["name"].lower()
            if not (file_name.endswith(".pdf") or file_name.endswith(".docx")):
                continue

            content_bytes = base64.b64decode(att["contentBytes"])
            file_path = target_dir / att["name"]

            # Prevent overwrite if filename repeats
            if file_path.exists():
                stem, ext = att["name"].rsplit(".", 1)
                counter = 1
                while file_path.exists():
                    new_name = f"{stem}_{counter}.{ext}"
                    file_path = target_dir / new_name
                    counter += 1

            with open(file_path, "wb") as f:
                f.write(content_bytes)

            saved_files.append(str(file_path))
            print(f"Debug: Saved attachment {file_path.name}")

        return saved_files
