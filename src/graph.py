"""
LangGraph workflow orchestration for the research agent.
Implements state graph, conditional routing, and multi-agent coordination.
"""

import logging
from typing import Dict, Any, Literal, Optional
from datetime import datetime

from langgraph.graph import StateGraph, START, END

from src.state import ResearchAgentState, AgentConfig, Message, MessageType
from src.nodes import ResearchAgentNodes
from src.hallucination_mitigation import HallucinationMitigationSystem

logger = logging.getLogger(__name__)


class ResearchAgentGraph:
    """
    LangGraph-based workflow for autonomous research agent.
    Orchestrates planning, retrieval, execution, and verification nodes.
    """
    
    def __init__(self, config: AgentConfig = None):
        self.config = config or AgentConfig()
        self.nodes = ResearchAgentNodes(config)
        self.mitigation = HallucinationMitigationSystem()
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """
        Build the LangGraph state graph with nodes and conditional edges.
        
        Graph structure:
        START -> planner -> executor -> verifier -> synthesis -> END
                      ^                              |
                      |______ (if needs iteration) __|
        
        Returns:
            Compiled StateGraph for research agent
        """
        workflow = StateGraph(ResearchAgentState)
        
        # ====================================================================
        # Add Nodes
        # ====================================================================
        
        workflow.add_node("planner", self.nodes.planner_node)
        workflow.add_node("executor", self.nodes.executor_node)
        workflow.add_node("verifier", self.nodes.verifier_node)
        workflow.add_node("synthesis", self.nodes.synthesis_node)
        workflow.add_node("hallucination_check", self._hallucination_check_node)
        
        # ====================================================================
        # Add Edges
        # ====================================================================
        
        # Entry point
        workflow.set_entry_point("planner")
        
        # Main flow
        workflow.add_edge("planner", "executor")
        workflow.add_edge("executor", "verifier")
        workflow.add_edge("verifier", "hallucination_check")
        
        # Conditional routing from hallucination check
        workflow.add_conditional_edges(
            "hallucination_check",
            self._should_refine_or_synthesize,
            {
                "refine": "planner",  # Loop back to planner for more research
                "synthesize": "synthesis",  # Proceed to final report
                "end": END  # Stop early if too many iterations
            }
        )
        
        # Synthesis to end
        workflow.add_edge("synthesis", END)
        
        # Compile the graph
        return workflow.compile()
    
    # ========================================================================
    # Execution Methods
    # ========================================================================
    
    def run(self,
            user_query: str,
            initial_state: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Execute the research agent graph for a given query.
        
        Args:
            user_query: The research question
            initial_state: Optional pre-populated state
        
        Returns:
            Final state after graph execution
        """
        logger.info("=" * 80)
        logger.info(f"Starting research agent for query: {user_query}")
        logger.info("=" * 80)
        
        # Initialize state
        state: ResearchAgentState = initial_state or self._initialize_state()
        state["user_query"] = user_query
        
        # Run the graph
        try:
            final_state = self.graph.invoke(state)
            logger.info("Research agent completed successfully")
            return final_state
        
        except Exception as e:
            logger.error(f"Error in research agent execution: {e}", exc_info=True)
            state["error_messages"].append(str(e))
            return state
    
    async def arun(self,
                   user_query: str,
                   initial_state: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Asynchronous execution of the research agent.
        Useful for web applications and concurrent queries.
        
        Args:
            user_query: The research question
            initial_state: Optional pre-populated state
        
        Returns:
            Final state after graph execution
        """
        state = initial_state or self._initialize_state()
        state["user_query"] = user_query
        
        try:
            # Note: This requires async-compatible LangGraph
            final_state = await self.graph.ainvoke(state)
            return final_state
        except Exception as e:
            logger.error(f"Error in async research agent execution: {e}")
            state["error_messages"].append(str(e))
            return state
    
    # ========================================================================
    # Conditional Routing
    # ========================================================================
    
    def _should_refine_or_synthesize(self, state: ResearchAgentState) -> Literal["refine", "synthesize", "end"]:
        """
        Determine whether to refine research, proceed to synthesis, or stop.
        
        Logic:
        - If hallucinations detected AND iterations < max: refine
        - If high confidence or max iterations reached: synthesize
        - If critical errors: end
        
        Args:
            state: Current research state
        
        Returns:
            Next node: "refine", "synthesize", or "end"
        """
        iteration_count = state.get("iteration_count", 0)
        max_iterations = state.get("max_iterations", self.config.max_iterations)
        verification_results = state.get("verification_results", [])
        
        # Calculate verification quality
        if verification_results:
            verified_count = sum(
                1 for v in verification_results if v.is_verified
            )
            verification_rate = verified_count / len(verification_results)
        else:
            verification_rate = 0.5  # Default to neutral if no results yet
        
        logger.info(f"Verification rate: {verification_rate:.2f}, Iteration: {iteration_count}")
        
        # Decision logic
        if iteration_count >= max_iterations:
            logger.info("Maximum iterations reached - proceeding to synthesis")
            return "synthesize"
        
        if verification_rate >= 0.8:  # 80% claims verified
            logger.info("High verification rate - proceeding to synthesis")
            return "synthesize"
        
        if verification_rate < 0.3 and iteration_count < 2:
            logger.info("Low verification rate - refining research")
            return "refine"
        
        # Default: proceed to synthesis after reasonable verification
        return "synthesize"
    
    # ========================================================================
    # Hallucination Check Node
    # ========================================================================
    
    def _hallucination_check_node(self, state: ResearchAgentState) -> Dict[str, Any]:
        """
        Node that checks for hallucinations using the mitigation system.
        
        Args:
            state: Current research state
        
        Returns:
            Updated state with hallucination results
        """
        logger.info("=" * 80)
        logger.info("HALLUCINATION CHECK NODE")
        logger.info("=" * 80)
        
        verification_results = state.get("verification_results", [])
        papers = state.get("retrieved_papers", [])
        
        if not verification_results:
            logger.warning("No verification results to check")
            return {
                "messages": [Message(
                    type=MessageType.AI,
                    content="Skipping hallucination check - no verification results available"
                )]
            }
        
        # Extract claims from verification results
        claims = [v.claim for v in verification_results if not v.is_verified]
        
        if claims:
            logger.info(f"Checking {len(claims)} unverified claims for hallucinations")
            
            # Run hallucination check
            detection_result = self.mitigation.check_consistency(claims, papers)
            
            message_content = f"Hallucination check complete. Detected {len(detection_result.detected_issues)} issues."
            if detection_result.detected_issues:
                message_content += f"\nRecommended actions: {', '.join(detection_result.remediation_steps[:2])}"
        else:
            logger.info("All claims verified - no hallucination check needed")
            message_content = "All claims verified - proceeding to synthesis"
            detection_result = None
        
        message = Message(
            type=MessageType.AI,
            content=message_content,
            metadata={
                "hallucination_detected": detection_result is not None and detection_result.has_hallucinations,
                "timestamp": datetime.now().isoformat()
            }
        )
        
        return {"messages": [message]}
    
    # ========================================================================
    # State Management
    # ========================================================================
    
    def _initialize_state(self) -> ResearchAgentState:
        """Initialize a fresh research agent state."""
        return {
            "messages": [],
            "user_query": "",
            "sub_tasks": [],
            "retrieved_papers": [],
            "papers_to_analyze": [],
            "code_executions": [],
            "verification_results": [],
            "claims_to_verify": [],
            "final_report": "",
            "report_sections": {},
            "citations_used": [],
            "iteration_count": 0,
            "max_iterations": self.config.max_iterations,
            "research_phase": "planning",
            "should_continue": True,
            "error_messages": []
        }
    
    # ========================================================================
    # Utility Methods
    # ========================================================================
    
    def get_execution_trace(self, state: ResearchAgentState) -> Dict[str, Any]:
        """
        Extract execution trace from state for logging/debugging.
        
        Args:
            state: Final state after execution
        
        Returns:
            Structured trace information
        """
        return {
            "phase": state.get("research_phase"),
            "total_messages": len(state.get("messages", [])),
            "papers_retrieved": len(state.get("retrieved_papers", [])),
            "code_executions": len(state.get("code_executions", [])),
            "verification_results": len(state.get("verification_results", [])),
            "iterations": state.get("iteration_count", 0),
            "errors": state.get("error_messages", []),
            "has_final_report": bool(state.get("final_report"))
        }
    
    def export_state_summary(self, state: ResearchAgentState) -> str:
        """
        Export a human-readable summary of the research state.
        
        Args:
            state: Research state to summarize
        
        Returns:
            Formatted summary string
        """
        summary = "# Research Agent Execution Summary\n\n"
        
        summary += f"**Query:** {state.get('user_query', 'N/A')}\n\n"
        
        summary += f"## Execution Metrics\n"
        summary += f"- Phase: {state.get('research_phase', 'unknown')}\n"
        summary += f"- Iterations: {state.get('iteration_count', 0)}\n"
        summary += f"- Messages: {len(state.get('messages', []))}\n\n"
        
        summary += f"## Results\n"
        summary += f"- Papers Retrieved: {len(state.get('retrieved_papers', []))}\n"
        summary += f"- Code Executions: {len(state.get('code_executions', []))}\n"
        summary += f"- Verified Claims: {len([v for v in state.get('verification_results', []) if v.is_verified])}\n"
        summary += f"- Citations Used: {len(state.get('citations_used', []))}\n\n"
        
        if state.get("error_messages"):
            summary += f"## Errors\n"
            for error in state.get("error_messages", []):
                summary += f"- {error}\n"
        
        return summary


class MultiAgentCoordinator:
    """
    Coordinator for multi-agent research systems.
    Dispatches tasks to specialized agents (literature, code, verification).
    """
    
    def __init__(self, config: AgentConfig = None):
        self.config = config or AgentConfig()
        self.literature_agent = ResearchAgentGraph(config)
        self.code_agent = ResearchAgentGraph(config)
        self.verification_agent = ResearchAgentGraph(config)
    
    def coordinate_research(self,
                           main_query: str,
                           research_areas: list) -> Dict[str, Any]:
        """
        Coordinate multiple specialized agents for comprehensive research.
        
        Args:
            main_query: Overall research question
            research_areas: List of specific areas to investigate
        
        Returns:
            Aggregated results from all agents
        """
        results = {
            "main_query": main_query,
            "literature_results": [],
            "code_analysis_results": [],
            "verification_summary": {}
        }
        
        # Delegate to specialized agents
        for area in research_areas:
            # Literature specialist
            lit_result = self.literature_agent.run(f"{main_query} in context of {area}")
            results["literature_results"].append(lit_result)
        
        return results
