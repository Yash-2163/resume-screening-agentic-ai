"""Test individual agents."""
from pathlib import Path
from agents.jd_analyzer import JDAnalyzer
from agents.resume_parser import ResumeParser
from config import JD_FILE, RESUMES_DIR
import json

def test_resume_parser():
    """Test resume parser agent."""
    print("\n" + "=" * 80)
    print("TESTING RESUME PARSER")
    print("=" * 80)
    
    # Find a resume to test
    if not RESUMES_DIR.exists():
        print("No resumes directory found")
        return
    
    resumes = list(RESUMES_DIR.rglob("*.pdf")) + list(RESUMES_DIR.rglob("*.docx"))
    
    if not resumes:
        print("No resumes found in directory")
        return
    
    parser = ResumeParser()
    
    for resume_path in resumes[:1]:  # Test first resume
        print(f"\nTesting: {resume_path}")
        result = parser.extract_resume_data(str(resume_path))
        
        print(json.dumps(result, indent=2))

def test_jd_analyzer():
    """Test JD analyzer agent."""
    print("\n" + "=" * 80)
    print("TESTING JD ANALYZER")
    print("=" * 80)
    
    try:
        # Load JD
        with open(JD_FILE, 'r', encoding='utf-8') as f:
            jd_content = f.read()
        
        # Analyze
        analyzer = JDAnalyzer()
        result = analyzer.analyze_jd(jd_content)
        
        if "error" in result:
            print(f"❌ Error: {result['error']}")
        else:
            print(f"\n✓ Job Title: {result.get('job_title', 'N/A')}")
            print(f"✓ Required Skills: {result.get('required_skills', [])}")
            print(f"✓ Min Experience: {result.get('min_experience_years', 0)} years")
            print(f"✓ Education: {result.get('education_required', [])}")
        
        return result
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_resume_parser()
    test_jd_analyzer()
