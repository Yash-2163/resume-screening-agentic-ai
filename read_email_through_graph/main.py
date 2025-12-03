import msal
import requests
from config import CLIENT_ID, CLIENT_SECRET, TENANT_ID, REDIRECT_URI
import json
import requests
from pathlib import Path
import base64
from msal import PublicClientApplication
 
AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"
SCOPES = ["Mail.Read"]


FOLDER_NAME = "resumes_CFO_role"
OUTPUT_EMAIL_JSON = Path("../output/emails.json").resolve()
ATTACHMENTS_DIR = Path("../output/resumes").resolve()
 
def get_access_token():
    app = msal.PublicClientApplication(CLIENT_ID, authority=AUTHORITY)
 
    accounts = app.get_accounts()
    if accounts:
        result = app.acquire_token_silent(SCOPES, account=accounts[0])
        if result and "access_token" in result:
            return result["access_token"]
 
    flow = app.initiate_device_flow(scopes=SCOPES)
    if "user_code" not in flow:
        raise Exception("Failed to initiate device flow")
 
    print("Go to:", flow["verification_uri"])
    print("Enter this code:", flow["user_code"])
 
    result = app.acquire_token_by_device_flow(flow)
 
    if "access_token" in result:
        return result["access_token"]
    else:
        print("Error:", result.get("error"))
        print("Description:", result.get("error_description"))
        raise Exception("Authentication failed")
 
 
 
def read_folder_emails(access_token, folder_name):
    base_url = "https://graph.microsoft.com/v1.0/me/mailFolders"
    headers = {"Authorization": f"Bearer {access_token}"}
 
    # Step 1 — Get folder ID by its display name
    folders = requests.get(base_url, headers=headers).json().get("value", [])
    folder_id = None
    for f in folders:
        if f["displayName"].lower() == folder_name.lower():
            folder_id = f["id"]
            break
 
    if not folder_id:
        raise Exception(f"Folder '{folder_name}' not found")
 
    # Step 2 — Fetch messages inside the folder
    messages_url = f"{base_url}/{folder_id}/messages?$top=20"
    messages = requests.get(messages_url, headers=headers).json().get("value", [])
 
    for msg in messages:
        print("==============================================")
        print("From:", msg["from"]["emailAddress"]["address"])
        print("Subject:", msg["subject"])
        print("Received:", msg["receivedDateTime"])
        print("Body preview:", msg.get("bodyPreview"))
        print("==============================================")


def get_folder_id(token, folder_name):
    url = "https://graph.microsoft.com/v1.0/me/mailFolders"
    headers = {"Authorization": f"Bearer {token}"}
    res = requests.get(url, headers=headers).json().get("value", [])

    for f in res:
        if f["displayName"].lower() == folder_name.lower():
            return f["id"]
    raise Exception(f"Folder not found: {folder_name}")


def fetch_emails(token, folder_id):
    headers = {"Authorization": f"Bearer {token}"}
    url = f"https://graph.microsoft.com/v1.0/me/mailFolders/{folder_id}/messages?$top=50"
    res = requests.get(url, headers=headers).json()
    return res.get("value", [])


def download_attachments(token, email_id):
    ATTACHMENTS_DIR.mkdir(parents=True, exist_ok=True)
    url = f"https://graph.microsoft.com/v1.0/me/messages/{email_id}/attachments"
    headers = {"Authorization": f"Bearer {token}"}

    res = requests.get(url, headers=headers).json()
    attachments = res.get("value", [])
    saved_paths = []

    for att in attachments:
        # Only save actual file attachments (ignore reference links)
        if att["@odata.type"] != "#microsoft.graph.fileAttachment":
            continue

        file_name = att["name"]
        file_path = ATTACHMENTS_DIR / file_name

        # Base64 decode the contentBytes correctly
        content_bytes = base64.b64decode(att["contentBytes"])

        with open(file_path, "wb") as f:
            f.write(content_bytes)

        saved_paths.append(str(file_path))

    return saved_paths
 
def main():
    token = get_access_token()
    folder_id = get_folder_id(token, FOLDER_NAME)
    emails = fetch_emails(token, folder_id)

    export_data = []

    for mail in emails:
        meta = {
            "from_name": mail.get("from", {}).get("emailAddress", {}).get("name"),
            "from_email": mail.get("from", {}).get("emailAddress", {}).get("address"),
            "subject": mail.get("subject"),
            "received_time": mail.get("receivedDateTime"),
            "has_attachments": mail.get("hasAttachments", False),
        }

        if mail.get("hasAttachments"):
            saved = download_attachments(token, mail["id"])
            meta["saved_attachments"] = saved

        export_data.append(meta)

    Path("./output").mkdir(exist_ok=True)
    with open(OUTPUT_EMAIL_JSON, "w", encoding="utf-8") as f:
        json.dump(export_data, f, indent=2)

    print(f"✓ Completed. Exported {len(export_data)} emails.")
    print(f"Email JSON log: {OUTPUT_EMAIL_JSON}")
    print("Resumes saved in: ./output/resumes/")


if __name__ == "__main__":
    main()