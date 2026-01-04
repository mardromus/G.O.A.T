"""
Configuration management and environment setup for the research agent.
Handles API keys, model settings, and system configuration.
"""

import os
from typing import Optional
from dataclasses import dataclass
from dotenv import load_dotenv
import logging

logger = logging.getLogger(__name__)

# Load environment variables from .env file
load_dotenv()


@dataclass
class GoogleAPIConfig:
    """Configuration for Google Gemini API."""
    api_key: str
    model: str = "gemini-2.0-flash-exp"
    thinking_model: str = "gemini-2.0-flash-thinking-exp"
    temperature: float = 0.7
    top_p: float = 0.95
    top_k: int = 40
    max_output_tokens: int = 4000
    
    @classmethod
    def from_env(cls) -> "GoogleAPIConfig":
        """Load configuration from environment variables."""
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError(
                "GOOGLE_API_KEY not found in environment variables. "
                "Please set it in .env file or environment."
            )
        
        return cls(
            api_key=api_key,
            model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash-exp"),
            thinking_model=os.getenv("GEMINI_THINKING_MODEL", "gemini-2.0-flash-thinking-exp"),
            temperature=float(os.getenv("GEMINI_TEMPERATURE", "0.7")),
            top_p=float(os.getenv("GEMINI_TOP_P", "0.95")),
            top_k=int(os.getenv("GEMINI_TOP_K", "40")),
            max_output_tokens=int(os.getenv("GEMINI_MAX_TOKENS", "4000"))
        )


@dataclass
class ArxivConfig:
    """Configuration for arXiv API."""
    max_results_per_query: int = 5
    sort_by: str = "relevance"  # "relevance", "submittedDate", "lastUpdatedDate"
    categories: list = None  # e.g., ["cs.AI", "cs.LG", "cs.CL"]
    
    def __post_init__(self):
        if self.categories is None:
            self.categories = ["cs.AI", "cs.LG", "cs.CL", "stat.ML"]


@dataclass
class StreamlitConfig:
    """Configuration for Streamlit UI."""
    page_title: str = "G.O.A.T Research Agent"
    page_icon: str = "🤖"
    layout: str = "wide"
    max_chat_history: int = 50
    
    # Feature flags
    enable_thinking_visualization: bool = True
    enable_code_visualization: bool = True
    enable_metrics_dashboard: bool = True
    enable_export: bool = True


@dataclass
class ResearchConfig:
    """Overall research agent configuration."""
    # API Configurations
    google_api: GoogleAPIConfig
    arxiv: ArxivConfig
    streamlit: StreamlitConfig
    
    # Research parameters
    max_iterations: int = 3
    max_papers_to_analyze: int = 10
    enable_thinking: bool = True
    enable_code_execution: bool = True
    enable_hallucination_check: bool = True
    hallucination_check_depth: str = "thorough"  # "shallow", "moderate", "thorough"
    
    # Code execution parameters
    code_execution_timeout: int = 30
    code_sandbox_environment: str = "gemini"  # "gemini", "local", "cloud"
    
    # Verification parameters
    verification_threshold: float = 0.7
    citation_requirement: bool = True
    require_code_verification: bool = True
    
    # Logging
    log_level: str = "INFO"
    log_file: Optional[str] = "logs/research_agent.log"
    
    @classmethod
    def from_env(cls) -> "ResearchConfig":
        """Load complete configuration from environment."""
        return cls(
            google_api=GoogleAPIConfig.from_env(),
            arxiv=ArxivConfig(),
            streamlit=StreamlitConfig(),
            max_iterations=int(os.getenv("MAX_ITERATIONS", "3")),
            max_papers_to_analyze=int(os.getenv("MAX_PAPERS", "10")),
            enable_thinking=os.getenv("ENABLE_THINKING", "true").lower() == "true",
            enable_code_execution=os.getenv("ENABLE_CODE", "true").lower() == "true",
            enable_hallucination_check=os.getenv("ENABLE_HALLUCINATION_CHECK", "true").lower() == "true",
            hallucination_check_depth=os.getenv("HALLUCINATION_DEPTH", "thorough"),
            code_execution_timeout=int(os.getenv("CODE_TIMEOUT", "30")),
            code_sandbox_environment=os.getenv("SANDBOX", "gemini"),
            verification_threshold=float(os.getenv("VERIFICATION_THRESHOLD", "0.7")),
            citation_requirement=os.getenv("REQUIRE_CITATIONS", "true").lower() == "true",
            require_code_verification=os.getenv("REQUIRE_CODE_VERIFY", "true").lower() == "true",
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            log_file=os.getenv("LOG_FILE", "logs/research_agent.log")
        )


def setup_logging(config: ResearchConfig):
    """
    Configure logging for the research agent.
    
    Args:
        config: ResearchConfig instance
    """
    log_level = getattr(logging, config.log_level)
    
    # Create logs directory if needed
    if config.log_file:
        log_dir = os.path.dirname(config.log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
    
    # Configure root logger
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(config.log_file) if config.log_file else logging.NullHandler()
        ]
    )
    
    logger.info(f"Logging configured at {config.log_level} level")


# ============================================================================
# Default Configuration Presets
# ============================================================================

class ConfigPresets:
    """Pre-configured settings for different use cases."""
    
    @staticmethod
    def fast_research() -> ResearchConfig:
        """Fast research with fewer iterations and papers."""
        config = ResearchConfig.from_env()
        config.max_iterations = 1
        config.max_papers_to_analyze = 3
        config.hallucination_check_depth = "shallow"
        return config
    
    @staticmethod
    def thorough_research() -> ResearchConfig:
        """Deep research with comprehensive verification."""
        config = ResearchConfig.from_env()
        config.max_iterations = 5
        config.max_papers_to_analyze = 20
        config.hallucination_check_depth = "thorough"
        config.require_code_verification = True
        return config
    
    @staticmethod
    def balanced_research() -> ResearchConfig:
        """Balanced approach between speed and depth."""
        config = ResearchConfig.from_env()
        config.max_iterations = 3
        config.max_papers_to_analyze = 10
        config.hallucination_check_depth = "moderate"
        return config


# ============================================================================
# Module-level configuration access
# ============================================================================

def get_config() -> ResearchConfig:
    """Get the global configuration instance."""
    if not hasattr(get_config, "_instance"):
        get_config._instance = ResearchConfig.from_env()
        setup_logging(get_config._instance)
    return get_config._instance


def reset_config():
    """Reset the global configuration (useful for testing)."""
    if hasattr(get_config, "_instance"):
        delattr(get_config, "_instance")
