"""Test the resume screening pipeline."""
import json
from pathlib import Path
from orchestration import ResumeScoringGraph
from config import OUTPUT_SCORES_FILE

def test_pipeline():
    """Run the complete pipeline and display results."""
    print("=" * 80)
    print("RESUME SCREENING PIPELINE TEST")
    print("=" * 80)
    
    try:
        # Initialize and run graph
        graph = ResumeScoringGraph()
        print("\n✓ Orchestration graph initialized")
        
        print("\n📋 Running screening pipeline...")
        result = graph.run()
        
        print("\n" + "=" * 80)
        print("RESULTS")
        print("=" * 80)
        
        # Display JD analysis
        print("\n📄 JOB DESCRIPTION ANALYSIS:")
        if result.jd_data and "error" not in result.jd_data:
            print(f"  Job Title: {result.jd_data.get('job_title', 'N/A')}")
            print(f"  Required Skills: {', '.join(result.jd_data.get('required_skills', [])[:3])}")
            print(f"  Min Experience: {result.jd_data.get('min_experience_years', 0)} years")
        else:
            print(f"  Error: {result.jd_data.get('error', 'Unknown error')}")
        
        # Display ranked resumes
        print(f"\n🏆 RANKED RESUMES ({len(result.ranked_resumes)} total):")
        for idx, resume in enumerate(result.ranked_resumes, 1):
            print(f"\n  {idx}. {resume.get('candidate_name', 'Unknown')}")
            print(f"     Overall Score: {resume.get('overall_score', 0)}/100")
            print(f"     Skills Match: {resume.get('skills_match', {}).get('score', 0)}/100")
            print(f"     Experience Match: {resume.get('experience_match', {}).get('score', 0)}/100")
            print(f"     Recommendation: {resume.get('recommendation', 'N/A')}")
            if resume.get('strengths'):
                print(f"     Strengths: {', '.join(resume.get('strengths', [])[:2])}")
        
        # Save summary
        print("\n✓ Results saved to:", OUTPUT_SCORES_FILE)
        
        return result
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    test_pipeline()
