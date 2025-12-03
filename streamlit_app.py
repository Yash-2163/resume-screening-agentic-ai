import streamlit as st
import json
from pathlib import Path
from orchestration import ResumeScoringGraph
from config import OUTPUT_SCORES_FILE, RESUMES_DIR, OUTPUT_DIR
import pandas as pd
import subprocess
import sys

st.set_page_config(page_title="Resume Screening AI", layout="wide")

# Custom CSS
st.markdown("""
<style>
    .score-high { color: #1f77b4; font-weight: bold; }
    .score-medium { color: #ff7f0e; font-weight: bold; }
    .score-low { color: #d62728; font-weight: bold; }
</style>
""", unsafe_allow_html=True)

def extract_resumes_from_outlook():
    """Execute extract_resumes.py script."""
    try:
        result = subprocess.run(
            [sys.executable, "extract_resumes.py"],
            cwd=Path(__file__).parent,
            capture_output=True,
            text=True,
            timeout=300
        )
        return result.stdout, result.stderr, result.returncode
    except subprocess.TimeoutExpired:
        return "", "Extraction timeout - took too long", 1
    except Exception as e:
        return "", f"Error: {str(e)}", 1

def get_resumes_count():
    """Get count of available resumes."""
    if not RESUMES_DIR.exists():
        return 0
    return len(list(RESUMES_DIR.glob("**/*.pdf"))) + len(list(RESUMES_DIR.glob("**/*.docx")))

def main():
    st.title("📊 Resume Screening Agentic AI")
    st.markdown("AI-powered resume screening and ranking system using Gemini API")
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Controls")
        action = st.radio("Select Action:", ["📧 Extract & Run", "📋 View Results", "📈 Analytics"])
    
    if action == "📧 Extract & Run":
        extract_and_run()
    elif action == "📋 View Results":
        view_results()
    elif action == "📈 Analytics":
        show_analytics()

def extract_and_run():
    """Extract resumes from Outlook and run screening."""
    st.header("📧 Extract Resumes from Outlook")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        current_count = get_resumes_count()
        st.metric("Resumes Available", current_count)
    
    with col2:
        jd_exists = Path("./jd.txt").exists()
        st.metric("JD Status", "✓ Loaded" if jd_exists else "✗ Missing")
    
    with col3:
        processed_file = OUTPUT_DIR / "processed_emails.json"
        processed_count = 0
        if processed_file.exists():
            try:
                with open(processed_file, 'r') as f:
                    content = f.read().strip()
                    if content:
                        processed_count = len(json.loads(content))
            except (json.JSONDecodeError, IOError):
                processed_count = 0
        st.metric("Processed Emails", processed_count)
    
    st.divider()
    
    # Extract button
    if st.button("🔄 Extract New Resumes from Outlook", use_container_width=True, type="primary", key="extract_btn"):
        with st.spinner("🔄 Extracting resumes from Outlook..."):
            stdout, stderr, returncode = extract_resumes_from_outlook()
            
            # Display output
            st.subheader("📋 Extraction Output")
            
            if returncode == 0:
                st.success("✓ Extraction completed successfully!")
                
                # Parse and display summary from output
                lines = stdout.split('\n')
                for line in lines:
                    if "EXTRACTION COMPLETED" in line or "Resumes Extracted" in line or "New Emails" in line:
                        if line.strip():
                            st.write(line)
                
                # Show output in expandable section
                with st.expander("📝 Full Output"):
                    st.code(stdout)
                
                # Refresh counts
                st.rerun()
            else:
                st.error("❌ Extraction failed!")
                with st.expander("❌ Error Details"):
                    st.code(stderr if stderr else stdout)
    
    st.divider()
    
    # Debug info
    with st.expander("🔍 Debug Information"):
        st.write(f"**RESUMES_DIR:** `{RESUMES_DIR.resolve()}`")
        st.write(f"**EXISTS:** {RESUMES_DIR.exists()}")
        
        current_count = get_resumes_count()
        st.write(f"**RESUME FILES:** {current_count}")
        
        if current_count > 0:
            st.write("**Available Resumes:**")
            for resume_file in RESUMES_DIR.rglob("*"):
                if resume_file.is_file() and resume_file.suffix in ['.pdf', '.docx']:
                    st.write(f"  - {resume_file.parent.name}/{resume_file.name}")
    
    st.divider()
    
    # Run screening
    st.header("🚀 Run Screening")
    
    resumes_count = get_resumes_count()
    jd_exists = Path("./jd.txt").exists()
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Ready to Screen", resumes_count)
    with col2:
        st.metric("JD Required", "✓ Yes" if jd_exists else "✗ No")
    
    if st.button("🚀 Start Resume Screening", use_container_width=True, type="primary", key="screen_btn"):
        if resumes_count == 0:
            st.error("❌ No resumes available. Extract resumes first!")
            return
        
        if not jd_exists:
            st.error("❌ Job description (jd.txt) not found in project root.")
            return
        
        with st.spinner(f"🔄 Screening {resumes_count} resumes..."):
            try:
                graph = ResumeScoringGraph()
                result = graph.run()
                
                # Handle both dict and ScreeningState returns
                if isinstance(result, dict):
                    error = result.get('error', '')
                    ranked = result.get('ranked_resumes', [])
                else:
                    error = result.error
                    ranked = result.ranked_resumes
                
                if error:
                    st.error(f"Error: {error}")
                else:
                    st.success(f"✓ Screening completed! Processed {len(ranked)} resumes")
                    
                    # Display summary
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Total Screened", len(ranked))
                    with col2:
                        avg_score = sum(r.get('overall_score', 0) for r in ranked) / len(ranked) if ranked else 0
                        st.metric("Avg Score", f"{avg_score:.1f}/100")
                    with col3:
                        top_score = ranked[0].get('overall_score', 0) if ranked else 0
                        st.metric("Top Score", f"{top_score}/100")
                    
                    st.info("📋 Go to 'View Results' tab to see detailed scoring!")
                    st.rerun()
            except Exception as e:
                st.error(f"Error running screening: {str(e)}")
                with st.expander("Error Details"):
                    st.exception(e)

def view_results():
    """Display screening results."""
    st.header("📋 Screening Results")
    
    if not OUTPUT_SCORES_FILE.exists():
        st.warning("⚠️ No results found. Run the screening first!")
        return
    
    try:
        with open(OUTPUT_SCORES_FILE, 'r') as f:
            results = json.load(f)
        
        if not results:
            st.info("No resumes to display")
            return
        
        # Display top candidate
        st.subheader("🏆 Top Candidate")
        top = results[0]
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            score = top.get('overall_score', 0)
            st.metric("Overall Score", f"{score}/100")
        
        with col2:
            st.metric("Skills Match", f"{top.get('skills_match', {}).get('score', 0)}/100")
        
        with col3:
            st.metric("Experience Match", f"{top.get('experience_match', {}).get('score', 0)}/100")
        
        with col4:
            st.metric("Education", f"{top.get('education', {}).get('score', 0)}/100")
        
        # Top candidate details
        with st.expander(f"📄 {top.get('candidate_name', 'Unknown')} - Details", expanded=True):
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**Strengths:**")
                for strength in top.get('strengths', []):
                    st.write(f"✓ {strength}")
            
            with col2:
                st.write("**Areas for Growth:**")
                for gap in top.get('gaps', []):
                    st.write(f"• {gap}")
            
            st.write(f"**Recommendation:** {top.get('recommendation', 'N/A')}")
        
        # Display all candidates table
        st.subheader(f"📊 All Candidates ({len(results)})")
        
        df_data = []
        for idx, resume in enumerate(results, 1):
            df_data.append({
                "Rank": idx,
                "Candidate": resume.get('candidate_name', 'Unknown'),
                "Overall Score": resume.get('overall_score', 0),
                "Skills": resume.get('skills_match', {}).get('score', 0),
                "Experience": resume.get('experience_match', {}).get('score', 0),
                "Education": resume.get('education', {}).get('score', 0),
                "Recommendation": resume.get('recommendation', 'N/A')
            })
        
        df = pd.DataFrame(df_data)
        
        st.dataframe(
            df.style.highlight_max(subset=['Overall Score'], color='lightgreen')
                    .highlight_min(subset=['Overall Score'], color='lightcoral'),
            use_container_width=True,
            hide_index=True
        )
        
        # Detailed view
        st.subheader("📝 Detailed Candidate Analysis")
        
        selected_idx = st.selectbox(
            "Select candidate:",
            range(len(results)),
            format_func=lambda i: f"{i+1}. {results[i].get('candidate_name', 'Unknown')} ({results[i].get('overall_score', 0)}/100)"
        )
        
        if selected_idx is not None:
            candidate = results[selected_idx]
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### Score Breakdown")
                scores_data = {
                    "Experience": candidate.get('experience_match', {}).get('score', 0),
                    "Skills": candidate.get('skills_match', {}).get('score', 0),
                    "Education": candidate.get('education', {}).get('score', 0),
                    "Leadership": candidate.get('leadership', {}).get('score', 0),
                    "Cultural Fit": candidate.get('cultural_fit', {}).get('score', 0),
                }
                
                for criterion, score in scores_data.items():
                    st.progress(score / 100, text=f"{criterion}: {score}/100")
            
            with col2:
                st.markdown("### Assessment")
                st.write("**Strengths:**")
                for strength in candidate.get('strengths', []):
                    st.write(f"✓ {strength}")
                
                st.write("**Gaps:**")
                for gap in candidate.get('gaps', []):
                    st.write(f"✗ {gap}")
        
        # Export results
        st.divider()
        col1, col2 = st.columns(2)
        
        with col1:
            st.download_button(
                label="📥 Download JSON",
                data=json.dumps(results, indent=2),
                file_name="screening_results.json",
                mime="application/json",
                use_container_width=True
            )
        
        with col2:
            st.download_button(
                label="📊 Download CSV",
                data=df.to_csv(index=False),
                file_name="screening_results.csv",
                mime="text/csv",
                use_container_width=True
            )
    
    except Exception as e:
        st.error(f"Error loading results: {str(e)}")

def show_analytics():
    """Display analytics and insights."""
    st.header("📈 Analytics & Insights")
    
    if not OUTPUT_SCORES_FILE.exists():
        st.warning("⚠️ No results found. Run the screening first!")
        return
    
    try:
        with open(OUTPUT_SCORES_FILE, 'r') as f:
            results = json.load(f)
        
        if not results:
            return
        
        # Extract scores
        overall_scores = [r.get('overall_score', 0) for r in results]
        skills_scores = [r.get('skills_match', {}).get('score', 0) for r in results]
        exp_scores = [r.get('experience_match', {}).get('score', 0) for r in results]
        
        # Statistics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Avg Overall", f"{sum(overall_scores)/len(overall_scores):.1f}")
        with col2:
            st.metric("Avg Skills", f"{sum(skills_scores)/len(skills_scores):.1f}")
        with col3:
            st.metric("Avg Experience", f"{sum(exp_scores)/len(exp_scores):.1f}")
        with col4:
            st.metric("Top Score", f"{max(overall_scores)}")
        
        # Charts
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Score Distribution")
            chart_data = pd.DataFrame({
                'Score': overall_scores,
                'Candidate': [r.get('candidate_name', f"C{i}") for i, r in enumerate(results)]
            })
            st.bar_chart(chart_data.set_index('Candidate')['Score'])
        
        with col2:
            st.subheader("Category Comparison")
            categories = ['Skills', 'Experience', 'Education']
            avg_scores = [
                sum(skills_scores) / len(skills_scores),
                sum(exp_scores) / len(exp_scores),
                sum([r.get('education', {}).get('score', 0) for r in results]) / len(results)
            ]
            
            chart_data = pd.DataFrame({
                'Category': categories,
                'Average Score': avg_scores
            })
            st.bar_chart(chart_data.set_index('Category'))
    
    except Exception as e:
        st.error(f"Error loading analytics: {str(e)}")

if __name__ == "__main__":
    main()






