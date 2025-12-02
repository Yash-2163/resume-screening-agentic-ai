from pathlib import Path
import json
import logging
from langgraph.graph import StateGraph
from graph_state import ScreeningState
from agents.jd_analyzer import JDAnalyzer
from agents.resume_parser import ResumeParser
from agents.scorer import ResumeScorer
from config import JD_FILE, RESUMES_DIR, OUTPUT_SCORES_FILE, LOG_FILE

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class ResumeScoringGraph:
    """Orchestrate resume screening workflow with LangGraph."""
    
    def __init__(self):
        self.jd_analyzer = JDAnalyzer()
        self.resume_parser = ResumeParser()
        self.scorer = ResumeScorer()
        self.graph = self._build_graph()
    
    def _build_graph(self):
        """Build LangGraph workflow."""
        workflow = StateGraph(ScreeningState)
        
        workflow.add_node("load_jd", self.load_jd_node)
        workflow.add_node("analyze_jd", self.analyze_jd_node)
        workflow.add_node("load_resumes", self.load_resumes_node)
        workflow.add_node("parse_resumes", self.parse_resumes_node)
        workflow.add_node("score_resumes", self.score_resumes_node)
        workflow.add_node("rank_resumes", self.rank_resumes_node)
        
        workflow.set_entry_point("load_jd")
        workflow.add_edge("load_jd", "analyze_jd")
        workflow.add_edge("analyze_jd", "load_resumes")
        workflow.add_edge("load_resumes", "parse_resumes")
        workflow.add_edge("parse_resumes", "score_resumes")
        workflow.add_edge("score_resumes", "rank_resumes")
        workflow.set_finish_point("rank_resumes")
        
        return workflow.compile()
    
    def load_jd_node(self, state: ScreeningState) -> ScreeningState:
        """Load job description from file."""
        logger.info("[JD] Loading job description...")
        try:
            with open(JD_FILE, 'r', encoding='utf-8') as f:
                state.jd_content = f.read()
            logger.info(f"[JD] Loaded {len(state.jd_content)} characters")
        except FileNotFoundError:
            state.error = f"JD file not found: {JD_FILE}"
            logger.error(state.error)
        return state
    
    def analyze_jd_node(self, state: ScreeningState) -> ScreeningState:
        """Analyze job description."""
        logger.info("[JD] Analyzing job description...")
        if state.jd_content:
            state.jd_data = self.jd_analyzer.analyze_jd(state.jd_content)
            if "error" not in state.jd_data:
                logger.info(f"[JD] Analyzed: {state.jd_data.get('job_title', 'Unknown')}")
                logger.info(f"[JD] Must-haves: {state.jd_data.get('must_have', [])}")
                logger.info(f"[JD] Deal-breakers: {state.jd_data.get('deal_breakers', [])}")
            else:
                logger.error(f"[JD] Error: {state.jd_data.get('error')}")
        return state
    
    def load_resumes_node(self, state: ScreeningState) -> ScreeningState:
        """Load resume file paths."""
        logger.info("[RESUME] Loading resume files...")
        resumes_dir = Path(RESUMES_DIR)
        if resumes_dir.exists():
            state.resume_paths = [
                str(f) for f in resumes_dir.rglob("*")
                if f.is_file() and f.suffix in ['.pdf', '.docx']
            ]
            logger.info(f"[RESUME] Found {len(state.resume_paths)} resumes")
        else:
            logger.warning(f"[RESUME] Resumes directory not found: {resumes_dir}")
        return state
    
    def parse_resumes_node(self, state: ScreeningState) -> ScreeningState:
        """Parse all resumes."""
        logger.info(f"[PARSE] Parsing {len(state.resume_paths)} resumes...")
        success_count = 0
        for idx, resume_path in enumerate(state.resume_paths, 1):
            logger.info(f"[PARSE] [{idx}/{len(state.resume_paths)}] Parsing: {Path(resume_path).name}")
            parsed = self.resume_parser.extract_resume_data(resume_path)
            
            if "error" not in parsed:
                logger.info(f"[PARSE] Extracted: {parsed.get('name', 'Unknown')} - {parsed.get('experience_years', 0)} yrs")
                success_count += 1
            else:
                logger.warning(f"[PARSE] Error: {parsed.get('error')}")
            
            state.parsed_resumes[resume_path] = parsed
        
        logger.info(f"[PARSE] Completed: {success_count}/{len(state.resume_paths)} successfully parsed")
        return state
    
    def score_resumes_node(self, state: ScreeningState) -> ScreeningState:
        """Score all resumes against JD."""
        logger.info(f"[SCORE] Scoring {len(state.parsed_resumes)} resumes...")
        for idx, (resume_path, resume_data) in enumerate(state.parsed_resumes.items(), 1):
            candidate = resume_data.get('name', 'Unknown')
            logger.info(f"[SCORE] [{idx}] Scoring: {candidate}")
            score = self.scorer.score_resume(resume_data, state.jd_data)
            
            # Ensure candidate_name is set
            if "candidate_name" not in score or score["candidate_name"] is None:
                score["candidate_name"] = resume_data.get("name", "Unknown")
            
            logger.info(f"[SCORE] Result: {score['candidate_name']} = {score.get('overall_score', 0)}/100 ({score.get('recommendation', 'N/A')})")
            
            state.scores[resume_path] = score
        
        logger.info("[SCORE] Completed all scoring")
        return state
    
    def rank_resumes_node(self, state: ScreeningState) -> ScreeningState:
        """Rank resumes by overall score."""
        logger.info("[RANK] Ranking resumes...")
        
        ranked = sorted(
            state.scores.values(),
            key=lambda x: x.get('overall_score', 0),
            reverse=True
        )
        
        state.ranked_resumes = ranked
        
        # Save to file
        OUTPUT_SCORES_FILE.parent.mkdir(exist_ok=True)
        with open(OUTPUT_SCORES_FILE, 'w', encoding='utf-8') as f:
            json.dump(ranked, f, indent=2, ensure_ascii=False)
        
        # Log summary
        logger.info("[RANK] Final Rankings:")
        for idx, resume in enumerate(ranked[:5], 1):
            logger.info(f"  {idx}. {resume.get('candidate_name', 'Unknown')}: {resume.get('overall_score', 0)}/100 - {resume.get('recommendation', 'N/A')}")
        
        logger.info(f"[RANK] Results saved to: {OUTPUT_SCORES_FILE}")
        
        return state
    
    def run(self) -> ScreeningState:
        """Run the screening workflow."""
        logger.info("=" * 80)
        logger.info("STARTING RESUME SCREENING WORKFLOW")
        logger.info("=" * 80)
        
        initial_state = ScreeningState()
        result_dict = self.graph.invoke(initial_state.__dict__)
        
        # Convert dict back to ScreeningState
        state = ScreeningState(
            jd_content=result_dict.get('jd_content', ''),
            jd_data=result_dict.get('jd_data', {}),
            resume_paths=result_dict.get('resume_paths', []),
            parsed_resumes=result_dict.get('parsed_resumes', {}),
            scores=result_dict.get('scores', {}),
            ranked_resumes=result_dict.get('ranked_resumes', []),
            error=result_dict.get('error', '')
        )
        
        logger.info("=" * 80)
        logger.info("WORKFLOW COMPLETED")
        logger.info("=" * 80)
        
        return state
