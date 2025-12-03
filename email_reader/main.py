# import json
# import requests
# from pathlib import Path
# import base64
# from msal import PublicClientApplication
# from msal import PublicClientApplication

# from config import CLIENT_ID, TENANT_ID

# FOLDER_NAME = "resumes_CFO_role"
# OUTPUT_EMAIL_JSON = Path("./output/emails.json").resolve()
# ATTACHMENTS_DIR = Path("./output/resumes").resolve()

# SCOPES = ["Mail.Read", "openid", "profile"]
# AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"

# # local token taking
# # def get_access_token():
# #     app = PublicClientApplication(CLIENT_ID, authority=AUTHORITY)

# #     accounts = app.get_accounts()
# #     if accounts:
# #         result = app.acquire_token_silent(SCOPES, account=accounts[0])
# #         if result and "access_token" in result:
# #             return result["access_token"]

# #     flow = app.initiate_device_flow(scopes=SCOPES)
# #     print("Go to:", flow["verification_uri"])
# #     print("Enter this code:", flow["user_code"])
# #     result = app.acquire_token_by_device_flow(flow)

# #     if "access_token" in result:
# #         return result["access_token"]
# #     raise Exception(f"Login failed: {result.get('error_description')}")


# # token through graph
# def get_access_token():
#     app = msal.PublicClientApplication(CLIENT_ID, authority=AUTHORITY)
 
#     accounts = app.get_accounts()
#     if accounts:
#         result = app.acquire_token_silent(SCOPES, account=accounts[0])
#         if result and "access_token" in result:
#             return result["access_token"]
 
#     flow = app.initiate_device_flow(scopes=SCOPES)
#     if "user_code" not in flow:
#         raise Exception("Failed to initiate device flow")
 
#     print("Go to:", flow["verification_uri"])
#     print("Enter this code:", flow["user_code"])
 
#     result = app.acquire_token_by_device_flow(flow)
 
#     if "access_token" in result:
#         return result["access_token"]
#     else:
#         print("Error:", result.get("error"))
#         print("Description:", result.get("error_description"))
#         raise Exception("Authentication failed")


# def get_folder_id(token, folder_name):
#     url = "https://graph.microsoft.com/v1.0/me/mailFolders"
#     headers = {"Authorization": f"Bearer {token}"}
#     res = requests.get(url, headers=headers).json().get("value", [])

#     for f in res:
#         if f["displayName"].lower() == folder_name.lower(): 
#             return f["id"]
#     raise Exception(f"Folder not found: {folder_name}")


# def fetch_emails(token, folder_id):
#     headers = {"Authorization": f"Bearer {token}"}
#     url = f"https://graph.microsoft.com/v1.0/me/mailFolders/{folder_id}/messages?$top=50"
#     res = requests.get(url, headers=headers).json()
#     return res.get("value", [])


# def download_attachments(token, email_id):
#     ATTACHMENTS_DIR.mkdir(parents=True, exist_ok=True)
#     url = f"https://graph.microsoft.com/v1.0/me/messages/{email_id}/attachments"
#     headers = {"Authorization": f"Bearer {token}"}

#     res = requests.get(url, headers=headers).json()
#     attachments = res.get("value", [])
#     saved_paths = []

#     for att in attachments:
#         # Only save actual file attachments (ignore reference links)
#         if att["@odata.type"] != "#microsoft.graph.fileAttachment":
#             continue

#         file_name = att["name"]
#         file_path = ATTACHMENTS_DIR / file_name

#         # Base64 decode the contentBytes correctly
#         content_bytes = base64.b64decode(att["contentBytes"])

#         with open(file_path, "wb") as f:
#             f.write(content_bytes)

#         saved_paths.append(str(file_path))

#     return saved_paths


# def main():
#     token = get_access_token()
#     folder_id = get_folder_id(token, FOLDER_NAME)
#     emails = fetch_emails(token, folder_id)

#     export_data = []

#     for mail in emails:
#         meta = {
#             "from_name": mail.get("from", {}).get("emailAddress", {}).get("name"),
#             "from_email": mail.get("from", {}).get("emailAddress", {}).get("address"),
#             "subject": mail.get("subject"),
#             "received_time": mail.get("receivedDateTime"),
#             "has_attachments": mail.get("hasAttachments", False),
#         }

#         if mail.get("hasAttachments"):
#             saved = download_attachments(token, mail["id"])
#             meta["saved_attachments"] = saved

#         export_data.append(meta)

#     Path("./output").mkdir(exist_ok=True)
#     with open(OUTPUT_EMAIL_JSON, "w", encoding="utf-8") as f:
#         json.dump(export_data, f, indent=2)

#     print(f"✓ Completed. Exported {len(export_data)} emails.")
#     print(f"Email JSON log: {OUTPUT_EMAIL_JSON}")
#     print("Resumes saved in: ./output/resumes/")


# if __name__ == "__main__":
#     main()








import json
import requests
from pathlib import Path
import base64
from msal import PublicClientApplication

from config import CLIENT_ID, TENANT_ID

FOLDER_NAME = "resumes_CFO_role"
OUTPUT_EMAIL_JSON = Path("./output/emails.json").resolve()
ATTACHMENTS_DIR = Path("./output/resumes").resolve()

SCOPES = ["Mail.Read", "openid", "profile"]
AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"


def get_access_token():
    app = PublicClientApplication(CLIENT_ID, authority=AUTHORITY)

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

    print("Error:", result.get("error"))
    print("Description:", result.get("error_description"))
    raise Exception("Authentication failed")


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

    attachments = requests.get(url, headers=headers).json().get("value", [])
    saved_files = []

    for att in attachments:
        if att["@odata.type"] != "#microsoft.graph.fileAttachment":
            continue

        file_name = att["name"]
        file_path = ATTACHMENTS_DIR / file_name

        # Handle duplicates
        if file_path.exists():
            stem, ext = file_name.rsplit(".", 1)
            counter = 1
            while file_path.exists():
                file_name = f"{stem}_{counter}.{ext}"
                file_path = ATTACHMENTS_DIR / file_name
                counter += 1

        content_bytes = base64.b64decode(att["contentBytes"])
        with open(file_path, "wb") as f:
            f.write(content_bytes)

        saved_files.append(str(file_path))

    return saved_files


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
