CLIENT_ID = "df0eb165-f45b-4cf8-861a-7fd28957e450"
TENANT_ID = "bf262e1a-61c1-49d6-b101-356db608a72a"
 
from pathlib import Path

 # ---------------- Output directories ----------------
OUTPUT_DIR = Path("./output")
RESUMES_DIR = OUTPUT_DIR / "resumes"

# auto-create folder structure
OUTPUT_DIR.mkdir(exist_ok=True)
RESUMES_DIR.mkdir(parents=True, exist_ok=True)