"""
Core state management and data structures for the autonomous research agent.
Implements the state graph used by LangGraph for orchestration.
"""

from typing import TypedDict, Annotated, Sequence, List, Optional, Dict, Any
from dataclasses import dataclass, field
from enum import Enum
from operator import add

# ============================================================================
# Message Types
# ============================================================================

class MessageType(Enum):
    HUMAN = "human"
    AI = "ai"
    SYSTEM = "system"
    TOOL = "tool"


@dataclass
class Message:
    """Represents a single message in the conversation."""
    type: MessageType
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __repr__(self):
        return f"Message(type={self.type.value}, content={self.content[:50]}...)"


# ============================================================================
# Paper and Research Data Models
# ============================================================================

@dataclass
class ArxivPaper:
    """Represents a paper retrieved from arXiv."""
    paper_id: str
    title: str
    authors: List[str]
    abstract: str
    published: str
    arxiv_url: str
    pdf_url: str
    summary: Optional[str] = None
    key_findings: Optional[List[str]] = None
    relevance_score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.paper_id,
            "title": self.title,
            "authors": self.authors,
            "abstract": self.abstract,
            "published": self.published,
            "url": self.arxiv_url,
            "relevance": self.relevance_score
        }


@dataclass
class CodeExecutionResult:
    """Stores results from Python code execution."""
    code: str
    output: str
    success: bool
    execution_time: float
    error: Optional[str] = None
    stdout: str = ""
    stderr: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "output": self.output,
            "success": self.success,
            "time": self.execution_time,
            "error": self.error
        }


@dataclass
class VerificationResult:
    """Stores results from claim verification."""
    claim: str
    is_verified: bool
    supporting_evidence: List[str]
    citations: List[str]
    confidence_score: float
    details: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "claim": self.claim,
            "verified": self.is_verified,
            "evidence": self.supporting_evidence,
            "citations": self.citations,
            "confidence": self.confidence_score
        }


@dataclass
class ResearchTask:
    """Represents a decomposed sub-task in the research process."""
    task_id: str
    query: str
    task_type: str  # "literature_search", "code_analysis", "verification", "synthesis"
    status: str  # "pending", "in_progress", "completed", "failed"
    results: Optional[Dict[str, Any]] = None
    priority: int = 5  # 1 (highest) to 10 (lowest)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.task_id,
            "query": self.query,
            "type": self.task_type,
            "status": self.status,
            "priority": self.priority
        }


# ============================================================================
# Main Research Agent State
# ============================================================================

def add_messages(existing: Sequence[Message], new: Sequence[Message]) -> Sequence[Message]:
    """Reducer function to append messages to the conversation history."""
    return list(existing) + list(new)


class ResearchAgentState(TypedDict):
    """
    Shared state for the research agent workflow.
    Maintains cumulative history of queries, papers, code results, and verification.
    """
    # Core conversation state
    messages: Annotated[Sequence[Message], add_messages]
    
    # Research decomposition
    user_query: str
    sub_tasks: List[ResearchTask]
    
    # Literature retrieval results
    retrieved_papers: List[ArxivPaper]
    papers_to_analyze: List[ArxivPaper]
    
    # Code execution results
    code_executions: List[CodeExecutionResult]
    
    # Verification and validation
    verification_results: List[VerificationResult]
    claims_to_verify: List[str]
    
    # Report generation
    final_report: str
    report_sections: Dict[str, str]
    citations_used: List[Dict[str, str]]
    
    # Control flow
    iteration_count: int
    max_iterations: int
    research_phase: str  # "planning", "retrieval", "execution", "verification", "synthesis"
    should_continue: bool
    error_messages: List[str]


# ============================================================================
# Specialized Agent States (for multi-agent coordination)
# ============================================================================

class LiteratureRetrievalAgentState(TypedDict):
    """State for the Literature Retrieval Specialist agent."""
    search_queries: List[str]
    retrieved_papers: List[ArxivPaper]
    messages: Annotated[Sequence[Message], add_messages]
    status: str


class CodeAnalysisAgentState(TypedDict):
    """State for the Code Specialist agent."""
    analysis_tasks: List[Dict[str, str]]
    code_executions: List[CodeExecutionResult]
    messages: Annotated[Sequence[Message], add_messages]
    status: str


class VerificationAgentState(TypedDict):
    """State for the Verification/Synthesis Specialist agent."""
    claims: List[str]
    verification_results: List[VerificationResult]
    final_report: str
    messages: Annotated[Sequence[Message], add_messages]
    status: str


# ============================================================================
# Configuration Data Classes
# ============================================================================

@dataclass
class AgentConfig:
    """Configuration for the research agent."""
    model_name: str = "gemini-2.0-flash-exp"
    thinking_model: str = "gemini-2.0-flash-thinking-exp"
    max_iterations: int = 5
    max_papers_to_analyze: int = 10
    arxiv_results_per_query: int = 5
    code_execution_timeout: int = 30
    temperature: float = 0.7
    top_p: float = 0.95
    top_k: int = 40
    enable_thinking: bool = True
    enable_code_execution: bool = True
    hallucination_check_enabled: bool = True
    verification_depth: str = "thorough"  # "shallow", "moderate", "thorough"


@dataclass
class ThinkingOutput:
    """Captures the thinking process of the model."""
    thought_text: str
    reasoning_depth: int
    confidence: float
    identified_gaps: List[str]
    planned_actions: List[str]
