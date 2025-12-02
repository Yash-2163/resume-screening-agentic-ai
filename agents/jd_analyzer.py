import json
import google.generativeai as genai
from config import GEMINI_API_KEY, MODEL_NAME

genai.configure(api_key=GEMINI_API_KEY)

class JDAnalyzer:
    """Agent to analyze job description and extract comprehensive requirements."""
    
    def __init__(self):
        self.model = genai.GenerativeModel(MODEL_NAME)
    
    def analyze_jd(self, jd_content: str) -> dict:
        """Analyze JD and extract comprehensive requirements for scoring."""
        
        prompt = f"""Analyze this job description thoroughly and extract structured requirements for resume matching. Return ONLY valid JSON:
{{
    "job_title": "exact role title",
    "seniority_level": "Executive/Senior/Mid/Junior",
    "company_stage": "Startup/Hyper-growth/Established/Enterprise",
    "required_skills": ["skill1", "skill2"],
    "preferred_skills": ["skill1", "skill2"],
    "min_experience_years": 0,
    "max_experience_years": 0,
    "education_required": ["degree1"],
    "education_preferred": ["degree1"],
    "certifications_required": ["cert1"],
    "certifications_preferred": ["cert1"],
    "responsibilities": ["responsibility1"],
    "key_competencies": ["competency1"],
    "industry_experience": ["industry1"],
    "technical_expertise": ["expertise1"],
    "soft_skills": ["skill1"],
    "growth_focus": "IPO/M&A/Expansion/Optimization",
    "team_size_to_manage": 0,
    "budget_responsibility": "number in millions or 'Not specified'",
    "travel_required": "percentage or 'Not specified'",
    "location_flexibility": "Remote/Hybrid/On-site",
    "must_have": ["must_have_skill_1"],
    "nice_to_have": ["nice_to_have_1"],
    "deal_breakers": ["deal_breaker_1"]
}}

Job Description:
{jd_content}

IMPORTANT: 
- Be specific about MUST-HAVE vs NICE-TO-HAVE
- Identify any deal-breakers (e.g., "must have CA certification")
- Note company stage and growth context
- Extract team leadership expectations
- Identify industry-specific requirements
- For numeric fields (min_experience_years, team_size_to_manage), use 0 if not specified"""
        
        response = self.model.generate_content(prompt)
        
        try:
            json_str = response.text
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0]
            elif "```" in json_str:
                json_str = json_str.split("```")[1].split("```")[0]
            
            jd_data = json.loads(json_str.strip())
            
            # Validate and fix numeric fields
            jd_data = self._validate_jd_data(jd_data)
            
            # Add a flag to indicate if deal-breakers exist
            jd_data["has_deal_breakers"] = bool(jd_data.get("deal_breakers", []))
            
            return jd_data
        except Exception as e:
            return {"error": f"Failed to analyze JD: {str(e)}"}
    
    def _validate_jd_data(self, jd_data: dict) -> dict:
        """Validate and fix JD data types."""
        # Ensure numeric fields are integers
        numeric_fields = ["min_experience_years", "max_experience_years", "team_size_to_manage"]
        for field in numeric_fields:
            if field in jd_data:
                try:
                    jd_data[field] = int(jd_data[field]) if jd_data[field] else 0
                except (ValueError, TypeError):
                    jd_data[field] = 0
            else:
                jd_data[field] = 0
        
        # Ensure list fields are lists
        list_fields = [
            "required_skills", "preferred_skills", "education_required",
            "education_preferred", "certifications_required", "certifications_preferred",
            "responsibilities", "key_competencies", "industry_experience",
            "technical_expertise", "soft_skills", "must_have", "nice_to_have", "deal_breakers"
        ]
        for field in list_fields:
            if field in jd_data:
                if not isinstance(jd_data[field], list):
                    jd_data[field] = [jd_data[field]] if jd_data[field] else []
            else:
                jd_data[field] = []
        
        return jd_data
