import json
import requests
import base64
from pathlib import Path
import msal
from config import CLIENT_ID, TENANT_ID

SCOPES = ["Mail.Read"]
AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"
TOKEN_CACHE_FILE = Path("./output/token_cache.json")  # shared cache


class EmailReader:
    def __init__(self, folder_name, login_callback=None):
        self.folder_name = folder_name
        self.login_callback = login_callback
        self.token = self._get_token()
        self.folder_id = self._get_folder_id()

    def _save_cache(self, flow=None):
        """Save either full access token cache or pending device flow."""
        data = {}
        if flow:
            data["device_flow"] = flow
        with TOKEN_CACHE_FILE.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def _load_cache(self):
        cache = msal.SerializableTokenCache()
        if TOKEN_CACHE_FILE.exists():
            cache.deserialize(TOKEN_CACHE_FILE.read_text())
        return cache


    # def _get_token(self):
    #     cache = self._load_cache()
    #     app = msal.PublicClientApplication(CLIENT_ID, authority=AUTHORITY, token_cache=cache)


    #     # 1️⃣ Continue pending login
    #     if "device_flow" in cache:
    #         result = app.acquire_token_by_device_flow(cache["device_flow"])
    #         if "access_token" in result:
    #             # save MSAL token cache for silent refresh
    #             app.token_cache.serialize()  # this gets the raw cache string
    #             with TOKEN_CACHE_FILE.open("w", encoding="utf-8") as f:
    #                 f.write(app.token_cache.serialize())
    #             return result["access_token"]

    #     # 2️⃣ Try silent token
    #     accounts = app.get_accounts()
    #     if accounts:
    #         result = app.acquire_token_silent(SCOPES, account=accounts[0])
    #         if result and "access_token" in result:
    #             return result["access_token"]

    #     # 3️⃣ Initiate new device login (non-blocking)
    #     flow = app.initiate_device_flow(scopes=SCOPES)

    #     if self.login_callback:
    #         self.login_callback(flow["user_code"], flow["verification_uri"])

    #     self._save_cache(flow)

    #     # ⛔ immediately abort execution here
    #     raise StopIteration("LOGIN_REQUIRED")

    def _get_token(self):
        device_flow_file = Path("./output/device_flow.json")
        token_cache_file = Path("./output/token_cache.bin")

        # MSAL serializable token cache
        msal_cache = msal.SerializableTokenCache()
        if token_cache_file.exists():
            msal_cache.deserialize(token_cache_file.read_text())

        app = msal.PublicClientApplication(
            CLIENT_ID,
            authority=AUTHORITY,
            token_cache=msal_cache
        )

        # 1️⃣ PENDING login → non-blocking (user hasn't completed login yet)
        if device_flow_file.exists():
            flow = json.loads(device_flow_file.read_text())
            result = app.acquire_token_by_device_flow(flow, timeout=1)  # do NOT block waiting

            if result and "access_token" in result:
                # Login completed
                token_cache_file.write_text(msal_cache.serialize())
                device_flow_file.unlink(missing_ok=True)
                return result["access_token"]

            # Still waiting for user login → UI must show login tab
            raise StopIteration("LOGIN_REQUIRED")

        # 2️⃣ Try silent renewal
        accounts = app.get_accounts()
        if accounts:
            result = app.acquire_token_silent(SCOPES, account=accounts[0])
            if result and "access_token" in result:
                token_cache_file.write_text(msal_cache.serialize())
                return result["access_token"]

        # 3️⃣ NEW device login flow
        flow = app.initiate_device_flow(scopes=SCOPES)
        device_flow_file.write_text(json.dumps(flow, indent=2))

        # Extract code and URL safely
        user_code = flow.get("user_code")
        verification_uri = flow.get("verification_uri") or flow.get("verification_uri_complete")

        if self.login_callback:
            self.login_callback(user_code, verification_uri)

        raise StopIteration("LOGIN_REQUIRED")






    def _get_folder_id(self):
        if not self.token:
            return None
        url = "https://graph.microsoft.com/v1.0/me/mailFolders"
        headers = {"Authorization": f"Bearer {self.token}"}
        res = requests.get(url, headers=headers).json().get("value", [])
        for f in res:
            if f["displayName"].lower() == self.folder_name.lower():
                return f["id"]
        raise Exception(f"Folder not found: {self.folder_name}")

    def fetch_emails(self):
        if not self.token:
            return None
        url = f"https://graph.microsoft.com/v1.0/me/mailFolders/{self.folder_id}/messages?$top=50"
        headers = {"Authorization": f"Bearer {self.token}"}
        res = requests.get(url, headers=headers).json()
        return res.get("value", [])

    def download_attachments(self, email_id, target_dir):
        """Return list of saved file paths."""
        url = f"https://graph.microsoft.com/v1.0/me/messages/{email_id}/attachments"
        headers = {"Authorization": f"Bearer {self.token}"}
        attachments = requests.get(url, headers=headers).json().get("value", [])
        saved = []
        for att in attachments:
            if att["@odata.type"] != "#microsoft.graph.fileAttachment":
                continue
            name = att["name"]
            folder = Path(target_dir)
            folder.mkdir(parents=True, exist_ok=True)
            file_path = folder / name
            with open(file_path, "wb") as f:
                f.write(base64.b64decode(att["contentBytes"]))
            saved.append(str(file_path))
        return saved
