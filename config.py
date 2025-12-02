import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# API Configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env file")

MODEL_NAME = "gemini-2.0-flash"

# Scoring Criteria - WEIGHTS MUST SUM TO 1.0
SCORING_CRITERIA = {
    "experience_match": {
        "weight": 0.25,
        "description": "Years of experience matching JD requirements"
    },
    "skills_match": {
        "weight": 0.30,
        "description": "Technical skills alignment with JD"
    },
    "education": {
        "weight": 0.15,
        "description": "Educational qualifications matching JD"
    },
    "leadership": {
        "weight": 0.15,
        "description": "Leadership experience aligned with JD scope"
    },
    "cultural_fit": {
        "weight": 0.15,
        "description": "Cultural fit and soft skills for role"
    }
}

# Verify weights sum to 1.0
total_weight = sum(c["weight"] for c in SCORING_CRITERIA.values())
assert abs(total_weight - 1.0) < 0.001, f"Scoring criteria weights must sum to 1.0, got {total_weight}"

# Paths
PROJECT_ROOT = Path(__file__).parent.resolve()
OUTPUT_DIR = PROJECT_ROOT / "output"
RESUMES_DIR = OUTPUT_DIR / "resumes"
JD_FILE = PROJECT_ROOT / "jd.txt"
OUTPUT_SCORES_FILE = OUTPUT_DIR / "resume_scores.json"

# Ensure output directory exists
OUTPUT_DIR.mkdir(exist_ok=True)

# Logging
LOG_FILE = OUTPUT_DIR / "screening.log"
