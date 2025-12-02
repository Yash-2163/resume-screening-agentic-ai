import json
import google.generativeai as genai
from config import GEMINI_API_KEY, MODEL_NAME, SCORING_CRITERIA

genai.configure(api_key=GEMINI_API_KEY)

class ResumeScorer:
    """Agent to score resumes against JD using weighted criteria with strong JD integration."""
    
    def __init__(self):
        self.model = genai.GenerativeModel(MODEL_NAME)
    
    def score_resume(self, resume_data: dict, jd_data: dict) -> dict:
        """Score resume against JD with JD-focused evaluation."""
        
        # Extract candidate name early
        candidate_name = resume_data.get("name", "Unknown")
        
        if "error" in resume_data:
            return self._error_response(resume_data.get("error"), candidate_name)
        
        if "error" in jd_data:
            return self._error_response("Could not analyze job description", candidate_name)
        
        # Check for deal-breakers FIRST
        deal_breaker_result = self._check_deal_breakers(resume_data, jd_data)
        if deal_breaker_result["is_deal_breaker"]:
            return {
                "error": deal_breaker_result["reason"],
                "candidate_name": candidate_name,
                "overall_score": 0,
                "experience_match": {"score": 0, "reasoning": "Deal-breaker triggered"},
                "skills_match": {"score": 0, "reasoning": "Deal-breaker triggered"},
                "education": {"score": 0, "reasoning": deal_breaker_result["reason"]},
                "leadership": {"score": 0, "reasoning": "Deal-breaker triggered"},
                "cultural_fit": {"score": 0, "reasoning": "Deal-breaker triggered"},
                "strengths": [],
                "gaps": [deal_breaker_result["reason"]],
                "recommendation": "Not a Fit - Deal Breaker",
                "deal_breaker_triggered": True,
                "file_path": resume_data.get("file_path", "Unknown")
            }
        
        # Build detailed comparison prompt
        prompt = self._build_scoring_prompt(resume_data, jd_data)
        
        try:
            response = self.model.generate_content(prompt)
            json_str = response.text
            
            # Extract JSON from response
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0]
            elif "```" in json_str:
                json_str = json_str.split("```")[1].split("```")[0]
            
            score_data = json.loads(json_str.strip())
            
            # Calculate weighted overall score based on SCORING_CRITERIA weights
            overall_score = self._calculate_weighted_score(score_data)
            score_data["overall_score"] = overall_score
            
            # Add recommendation based on score ranges
            score_data["recommendation"] = self._get_recommendation(overall_score)
            
            score_data["candidate_name"] = candidate_name
            score_data["file_path"] = resume_data.get("file_path", "Unknown")
            score_data["deal_breaker_triggered"] = False
            
            return score_data
            
        except json.JSONDecodeError as e:
            return self._error_response(f"Failed to parse scoring response: {str(e)}", candidate_name)
        except Exception as e:
            return self._error_response(f"Scoring failed: {str(e)}", candidate_name)
    
    def _check_deal_breakers(self, resume_data: dict, jd_data: dict) -> dict:
        """Check if candidate has deal-breaker issues."""
        
        candidate_name = resume_data.get("name", "Unknown")
        
        # ONLY check hard requirements, not soft preferences
        # Deal-breaker 1: Missing REQUIRED certifications (not nice-to-haves)
        required_certs = jd_data.get("certifications_required", []) or []
        candidate_certs = [c.lower() for c in resume_data.get("certifications", [])]
        
        # Only check if it's a mandatory cert like "CA" or "CPA"
        mandatory_certs = [c for c in required_certs if any(x in c.lower() for x in ["ca ", "cpa", "chartered accountant"])]
        
        for cert in mandatory_certs:
            cert_lower = cert.lower()
            # Check if candidate has this exact certification
            has_cert = any(cert_lower in c.lower() or 
                          ("ca" in cert_lower and "ca" in c.lower()) or
                          ("cpa" in cert_lower and "cpa" in c.lower())
                          for c in candidate_certs)
            
            if not has_cert and "ca" in cert_lower:  # CA is hard requirement
                # But check if they mention CA exam or coursework
                candidate_skills = [s.lower() for s in resume_data.get("skills", [])]
                candidate_summary = resume_data.get("summary", "").lower()
                
                has_ca_mention = any("ca" in s or "chartered" in s for s in candidate_skills) or "chartered" in candidate_summary
                
                if not has_ca_mention:
                    return {
                        "is_deal_breaker": True,
                        "reason": f"Missing mandatory certification: Chartered Accountant (CA)",
                        "candidate_name": candidate_name
                    }
        
        # Deal-breaker 2: Significantly below minimum experience
        min_exp = jd_data.get("min_experience_years", 0) or 0
        candidate_exp = resume_data.get("experience_years", 0) or 0
        
        try:
            min_exp = int(min_exp) if min_exp else 0
            candidate_exp = int(candidate_exp) if candidate_exp else 0
        except (ValueError, TypeError):
            min_exp = 0
            candidate_exp = 0
        
        # Only block if experience is significantly below (more than 30% gap)
        if min_exp > 0 and candidate_exp > 0:
            gap_percentage = (min_exp - candidate_exp) / min_exp
            if gap_percentage > 0.3:  # More than 30% gap
                return {
                    "is_deal_breaker": True,
                    "reason": f"Insufficient experience: Required {min_exp} years, candidate has {candidate_exp} years",
                    "candidate_name": candidate_name
                }
        
        # Deal-breaker 3: ZERO experience in relevant field
        if candidate_exp == 0:
            return {
                "is_deal_breaker": True,
                "reason": "No professional experience detected",
                "candidate_name": candidate_name
            }
        
        # Do NOT use must-haves as deal-breakers - evaluate in scoring instead
        # The scoring algorithm will penalize missing skills, but won't auto-reject
        
        return {"is_deal_breaker": False, "reason": None, "candidate_name": candidate_name}
    
    def _build_scoring_prompt(self, resume_data: dict, jd_data: dict) -> str:
        """Build detailed scoring prompt with strong JD focus."""
        
        return f"""You are an expert recruiter and HR professional. Score this candidate against the job description.

=== JOB DESCRIPTION (PRIMARY REFERENCE) ===
Job Title: {jd_data.get('job_title', 'N/A')}
Seniority Level: {jd_data.get('seniority_level', 'N/A')}
Company Stage: {jd_data.get('company_stage', 'N/A')}
Growth Focus: {jd_data.get('growth_focus', 'N/A')}

MUST-HAVE REQUIREMENTS (Critical):
{self._format_list(jd_data.get('must_have', []))}

NICE-TO-HAVE (Preferred):
{self._format_list(jd_data.get('nice_to_have', []))}

Required Skills ({len(jd_data.get('required_skills', []))} total):
{self._format_list(jd_data.get('required_skills', [])[:15])}

Required Education:
{self._format_list(jd_data.get('education_required', []))}

Required Certifications:
{self._format_list(jd_data.get('certifications_required', []))}

Min Experience Required: {jd_data.get('min_experience_years', 'Not specified')} years
Team Size to Manage: {jd_data.get('team_size_to_manage', 'Not specified')} people

=== CANDIDATE RESUME ===
Name: {resume_data.get('name', 'Unknown')}
Experience Years: {resume_data.get('experience_years', 0)}
Current Role: {resume_data.get('current_role', 'N/A')}

Skills ({len(resume_data.get('skills', []))} total):
{self._format_list(resume_data.get('skills', [])[:25])}

Education:
{self._format_list(resume_data.get('education', []))}

Certifications:
{self._format_list(resume_data.get('certifications', []))} or "None"

Companies Worked:
{self._format_list(resume_data.get('companies', []))}

Professional Summary:
{resume_data.get('summary', 'N/A')[:600]}

=== SCORING INSTRUCTIONS ===
Score EACH CRITERION independently (0-100 scale):

1. EXPERIENCE_MATCH (25% weight):
   - Years of experience: Is {resume_data.get('experience_years', 0)} years adequate for {jd_data.get('min_experience_years', 0)}+ years required?
   - Relevant experience in similar roles/industries?
   - Management scope alignment?
   - Score: 0-30 (insufficient), 31-60 (moderate), 61-85 (good), 86-100 (excellent match)

2. SKILLS_MATCH (30% weight - MOST IMPORTANT):
   - Count how many required skills candidate has
   - Evaluate depth of technical skills
   - Credit for related/transferable skills
   - Missing skills = point deductions but not auto-reject
   - Score: 0-100 based on overlap percentage and relevance

3. EDUCATION (15% weight):
   - Does candidate have required education level?
   - Bonus points for advanced degrees
   - Certifications (CA/CPA) are important but not auto-reject if missing
   - Score: 0-40 (below requirements), 41-70 (meets requirements), 71-100 (exceeds)

4. LEADERSHIP (15% weight):
   - Evidence of team/people management?
   - Scale of leadership (team size, budget)?
   - Strategic vs operational leadership?
   - Score based on demonstrated experience

5. CULTURAL_FIT (15% weight):
   - Adaptability to {jd_data.get('company_stage', 'stage')} environment?
   - Career progression shows ambition/growth?
   - Industry background alignment?

=== CRITICAL NOTES ===
- Missing skills should reduce score but not auto-reject
- A candidate with 20 years finance experience but no CA cert should NOT score 0
- Evaluate POTENTIAL and relevant experience, not just exact matches
- Be fair: someone with 90% of requirements should score 70-80+, not 0

Return ONLY valid JSON:
{{
    "experience_match": {{"score": 0-100, "reasoning": "specific evaluation"}},
    "skills_match": {{"score": 0-100, "reasoning": "skill gap analysis with credit for relevant experience"}},
    "education": {{"score": 0-100, "reasoning": "education assessment"}},
    "leadership": {{"score": 0-100, "reasoning": "leadership evaluation"}},
    "cultural_fit": {{"score": 0-100, "reasoning": "cultural alignment"}},
    "strengths": ["strength1", "strength2", "strength3"],
    "gaps": ["gap1", "gap2"],
    "quick_assessment": "overall summary"
}}

Be FAIR and BALANCED. Score based on merit, not just checkbox matching."""
    
    def _format_list(self, items: list) -> str:
        """Format list for prompt."""
        if not items:
            return "- None specified"
        return "\n".join([f"- {item}" for item in items[:10]])
    
    def _calculate_weighted_score(self, score_data: dict) -> int:
        """Calculate overall score using SCORING_CRITERIA weights."""
        exp_score = score_data.get("experience_match", {}).get("score", 0) or 0
        skills_score = score_data.get("skills_match", {}).get("score", 0) or 0
        edu_score = score_data.get("education", {}).get("score", 0) or 0
        lead_score = score_data.get("leadership", {}).get("score", 0) or 0
        culture_score = score_data.get("cultural_fit", {}).get("score", 0) or 0
        
        weighted_sum = (
            exp_score * SCORING_CRITERIA["experience_match"]["weight"] +
            skills_score * SCORING_CRITERIA["skills_match"]["weight"] +
            edu_score * SCORING_CRITERIA["education"]["weight"] +
            lead_score * SCORING_CRITERIA["leadership"]["weight"] +
            culture_score * SCORING_CRITERIA["cultural_fit"]["weight"]
        )
        return int(round(weighted_sum))
    
    def _get_recommendation(self, score: int) -> str:
        """Get recommendation based on score."""
        if score >= 85:
            return "Strong Fit"
        elif score >= 70:
            return "Good Fit"
        elif score >= 55:
            return "Moderate Fit"
        elif score >= 40:
            return "Fair Fit"
        else:
            return "Weak Fit"
    
    def _error_response(self, error_msg: str, candidate_name: str) -> dict:
        """Generate a standard error response."""
        return {
            "error": error_msg,
            "candidate_name": candidate_name,
            "overall_score": 0,
            "experience_match": {"score": 0, "reasoning": error_msg},
            "skills_match": {"score": 0, "reasoning": error_msg},
            "education": {"score": 0, "reasoning": error_msg},
            "leadership": {"score": 0, "reasoning": error_msg},
            "cultural_fit": {"score": 0, "reasoning": error_msg},
            "strengths": [],
            "gaps": ["Unable to assess due to parsing errors"],
            "recommendation": "Unable to assess",
            "deal_breaker_triggered": False,
            "file_path": "Unknown"
        }
