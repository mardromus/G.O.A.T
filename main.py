"""
Entry point and utilities for running the research agent.
Provides CLI interface and programmatic access.
"""

import sys
import logging
from typing import Optional
import argparse
from pathlib import Path

from config.config import ResearchConfig, ConfigPresets, setup_logging
from src.graph import ResearchAgentGraph, MultiAgentCoordinator
from src.state import AgentConfig

logger = logging.getLogger(__name__)


def setup_environment():
    """Set up the runtime environment for the research agent."""
    # Create necessary directories
    Path("logs").mkdir(exist_ok=True)
    Path("results").mkdir(exist_ok=True)
    Path("cache").mkdir(exist_ok=True)


def run_single_query(query: str,
                     preset: str = "balanced",
                     verbose: bool = False) -> dict:
    """
    Run a single research query using the agent.
    
    Args:
        query: Research question
        preset: Configuration preset ("fast", "balanced", "thorough")
        verbose: Print detailed logging
    
    Returns:
        Research state with results
    """
    # Load configuration
    if preset == "fast":
        config_obj = ConfigPresets.fast_research()
    elif preset == "thorough":
        config_obj = ConfigPresets.thorough_research()
    else:
        config_obj = ConfigPresets.balanced_research()
    
    setup_logging(config_obj)
    
    if verbose:
        logger.setLevel(logging.DEBUG)
    
    logger.info(f"Starting research query: {query[:60]}...")
    logger.info(f"Configuration preset: {preset}")
    
    # Create agent with configuration
    agent_config = AgentConfig(
        model_name=config_obj.google_api.model,
        thinking_model=config_obj.google_api.thinking_model,
        max_iterations=config_obj.max_iterations,
        max_papers_to_analyze=config_obj.max_papers_to_analyze,
        arxiv_results_per_query=config_obj.arxiv.max_results_per_query,
        enable_thinking=config_obj.enable_thinking,
        enable_code_execution=config_obj.enable_code_execution,
        hallucination_check_enabled=config_obj.enable_hallucination_check,
        verification_depth=config_obj.hallucination_check_depth,
        temperature=config_obj.google_api.temperature
    )
    
    # Create and run agent
    agent = ResearchAgentGraph(agent_config)
    final_state = agent.run(query)
    
    # Log results
    trace = agent.get_execution_trace(final_state)
    logger.info(f"Research completed - Papers: {trace['papers_retrieved']}, "
               f"Iterations: {trace['iterations']}")
    
    return final_state


def run_multi_query(queries: list,
                   coordination_type: str = "sequential",
                   preset: str = "balanced") -> dict:
    """
    Run multiple research queries with coordination.
    
    Args:
        queries: List of research questions
        coordination_type: "sequential" or "parallel"
        preset: Configuration preset
    
    Returns:
        Aggregated results
    """
    config_obj = ConfigPresets.balanced_research()
    setup_logging(config_obj)
    
    agent_config = AgentConfig(
        max_iterations=config_obj.max_iterations,
        max_papers_to_analyze=config_obj.max_papers_to_analyze
    )
    
    if coordination_type == "parallel":
        coordinator = MultiAgentCoordinator(agent_config)
        # Run multiple agents
        results = coordinator.coordinate_research(
            queries[0],
            queries[1:]
        )
    else:
        # Sequential execution
        results = {}
        graph = ResearchAgentGraph(agent_config)
        for i, query in enumerate(queries):
            logger.info(f"Query {i+1}/{len(queries)}: {query[:50]}...")
            results[f"query_{i}"] = graph.run(query)
    
    return results


def main():
    """CLI entry point for the research agent."""
    parser = argparse.ArgumentParser(
        description="G.O.A.T: Autonomous Research Agent System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run with a simple query
  python main.py --query "What are transformer architectures?"
  
  # Run with thorough research
  python main.py --query "Sparse transformers 2025" --preset thorough
  
  # Run Streamlit UI
  streamlit run app.py
        """
    )
    
    parser.add_argument(
        "--query",
        type=str,
        help="Research question to answer"
    )
    
    parser.add_argument(
        "--queries-file",
        type=str,
        help="File with multiple queries (one per line)"
    )
    
    parser.add_argument(
        "--preset",
        choices=["fast", "balanced", "thorough"],
        default="balanced",
        help="Configuration preset for research depth"
    )
    
    parser.add_argument(
        "--output",
        type=str,
        default="results/research_output.json",
        help="Output file for results"
    )
    
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging"
    )
    
    parser.add_argument(
        "--ui",
        action="store_true",
        help="Launch Streamlit UI"
    )
    
    args = parser.parse_args()
    
    # Setup environment
    setup_environment()
    
    # Launch UI if requested
    if args.ui:
        import subprocess
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", "app.py"
        ])
        return
    
    # Handle query input
    if args.query:
        # Single query
        result = run_single_query(args.query, args.preset, args.verbose)
        
        # Save results
        import json
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, "w") as f:
            json.dump({
                "query": args.query,
                "report": result.get("final_report", ""),
                "papers_count": len(result.get("retrieved_papers", [])),
                "verification_count": len(result.get("verification_results", []))
            }, f, indent=2)
        
        logger.info(f"Results saved to {output_path}")
        
    elif args.queries_file:
        # Multiple queries from file
        with open(args.queries_file, "r") as f:
            queries = [line.strip() for line in f if line.strip()]
        
        results = run_multi_query(queries, preset=args.preset)
        logger.info(f"Completed {len(results)} queries")
    
    else:
        # Interactive mode if no query provided
        print("\n" + "="*80)
        print("G.O.A.T: Autonomous Research Agent System")
        print("="*80)
        print("\nUsage examples:")
        print("  streamlit run app.py              # Launch web UI")
        print("  python main.py --query \"your question\"")
        print("  python main.py --help            # Show all options")
        print("\nSet GOOGLE_API_KEY environment variable with your API key.")
        print("See .env.example for configuration template.")
        print("="*80 + "\n")


if __name__ == "__main__":
    main()
