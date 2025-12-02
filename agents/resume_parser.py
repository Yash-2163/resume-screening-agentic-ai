import json
from pathlib import Path
import google.generativeai as genai
from config import GEMINI_API_KEY, MODEL_NAME

genai.configure(api_key=GEMINI_API_KEY)

class ResumeParser:
    """Agent to parse and extract structured data from resumes."""
    
    def __init__(self):
        self.model = genai.GenerativeModel(MODEL_NAME)
    
    def extract_resume_data(self, resume_path: str) -> dict:
        """Extract structured data from resume file."""
        
        file_path = Path(resume_path)
        if not file_path.exists():
            return {"error": f"File not found: {resume_path}"}
        
        # Try Gemini file upload first (most reliable for PDFs)
        try:
            uploaded_file = genai.upload_file(resume_path)
            
            prompt = """You are an expert resume parser. Extract ALL structured information from this resume and return ONLY valid JSON:
{
    "name": "candidate full name",
    "email": "email address if present",
    "phone": "phone number if present",
    "experience_years": number,
    "current_role": "current/latest job title",
    "skills": ["skill1", "skill2", "skill3", "skill4", "skill5"],
    "education": ["qualification1", "qualification2"],
    "companies": ["company1", "company2", "company3"],
    "certifications": ["cert1", "cert2"],
    "summary": "professional summary or objective"
}

Extract detailed information from the resume. Be comprehensive with skills and education."""
            
            response = self.model.generate_content([uploaded_file, prompt])
            json_str = response.text
            
            # Clean up file
            try:
                genai.delete_file(uploaded_file.name)
            except:
                pass
            
            return self._parse_json_response(json_str, resume_path)
            
        except Exception as e:
            print(f"[INFO] File upload failed, trying text extraction: {e}")
        
        # Fallback: Extract text and send to Gemini
        content = self._extract_text(resume_path)
        
        if not content or len(content.strip()) < 100:
            return {"error": f"Could not extract meaningful content from file", "file_path": resume_path}
        
        prompt = f"""You are an expert resume parser. Extract ALL structured information from this resume and return ONLY valid JSON:
{{
    "name": "candidate full name",
    "email": "email address if present",
    "phone": "phone number if present",
    "experience_years": number,
    "current_role": "current/latest job title",
    "skills": ["skill1", "skill2", "skill3", "skill4", "skill5"],
    "education": ["qualification1", "qualification2"],
    "companies": ["company1", "company2", "company3"],
    "certifications": ["cert1", "cert2"],
    "summary": "professional summary or objective"
}}

Resume content:
{content[:5000]}

Extract detailed information. Be comprehensive with skills and education."""
        
        response = self.model.generate_content(prompt)
        json_str = response.text
        
        return self._parse_json_response(json_str, resume_path)
    
    def _parse_json_response(self, json_str: str, resume_path: str) -> dict:
        """Parse JSON from API response with validation."""
        try:
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0]
            elif "```" in json_str:
                json_str = json_str.split("```")[1].split("```")[0]
            
            parsed = json.loads(json_str.strip())
            
            # Validate required fields
            required_fields = ["name", "experience_years", "current_role", "skills", "education"]
            missing_fields = [f for f in required_fields if f not in parsed]
            
            if missing_fields:
                parsed["warnings"] = f"Missing fields: {', '.join(missing_fields)}"
            
            # Ensure lists are actually lists
            for field in ["skills", "education", "companies", "certifications"]:
                if field in parsed and not isinstance(parsed[field], list):
                    parsed[field] = [parsed[field]]
            
            # Ensure experience_years is a number
            if "experience_years" in parsed:
                try:
                    parsed["experience_years"] = int(parsed["experience_years"])
                except (ValueError, TypeError):
                    parsed["experience_years"] = 0
            
            parsed["file_path"] = resume_path
            return parsed
        except json.JSONDecodeError as e:
            return {
                "error": f"Failed to parse JSON: {str(e)}",
                "file_path": resume_path,
                "raw_response": json_str[:200]
            }
    
    def _extract_text(self, file_path: str) -> str:
        """Extract text from file."""
        if file_path.endswith('.pdf'):
            return self._extract_pdf(file_path)
        elif file_path.endswith('.docx'):
            return self._extract_docx(file_path)
        return ""
    
    def _extract_pdf(self, file_path: str) -> str:
        """Extract text from PDF using pdfplumber."""
        try:
            import pdfplumber
            text = ""
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    text += page.extract_text() or ""
                    text += "\n"
            return text
        except ImportError:
            # Fallback to PyPDF2
            try:
                from PyPDF2 import PdfReader
                reader = PdfReader(file_path)
                text = ""
                for page in reader.pages:
                    text += page.extract_text() + "\n"
                return text
            except Exception as e:
                print(f"[ERROR] PDF extraction failed: {e}")
                return ""
    
    def _extract_docx(self, file_path: str) -> str:
        """Extract text from DOCX."""
        try:
            from docx import Document
            doc = Document(file_path)
            text = "\n".join([para.text for para in doc.paragraphs])
            return text
        except Exception as e:
            print(f"[ERROR] DOCX extraction failed: {e}")
            return ""
