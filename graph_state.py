from typing import List, Dict, Any
from dataclasses import dataclass, field

@dataclass
class ScreeningState:
    """State for resume screening workflow."""
    jd_content: str = ""
    jd_data: Dict[str, Any] = field(default_factory=dict)
    resume_paths: List[str] = field(default_factory=list)
    parsed_resumes: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    scores: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    ranked_resumes: List[Dict[str, Any]] = field(default_factory=list)
    error: str = ""
