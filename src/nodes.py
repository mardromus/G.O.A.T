"""
Core agent node implementations for the research workflow.
Implements the planning, execution, and verification nodes using LangGraph.
"""

import json
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid

from google import genai
from google.genai import types

from src.state import (
    ResearchAgentState, Message, MessageType, ResearchTask,
    ArxivPaper, CodeExecutionResult, VerificationResult, AgentConfig
)
from utils.arxiv_utils import ArxivRetriever, SemanticSimilarity, RAGSystem, format_papers_for_context

logger = logging.getLogger(__name__)


class ResearchAgentNodes:
    """
    Core nodes for the research agent workflow.
    Each node represents a distinct phase of the research process.
    """
    
    def __init__(self, config: AgentConfig = None):
        self.config = config or AgentConfig()
        self.client = genai.Client()
        self.retriever = ArxivRetriever(max_results=self.config.arxiv_results_per_query)
        self.similarity = SemanticSimilarity()
        self.rag_system = RAGSystem()
    
    # ========================================================================
    # PLANNER NODE: Decompose queries and retrieve initial papers
    # ========================================================================
    
    def planner_node(self, state: ResearchAgentState) -> Dict[str, Any]:
        """
        Planning node that decomposes the research query into sub-tasks
        and initiates literature retrieval.
        
        Flow:
        1. Parse user query using Gemini thinking model
        2. Decompose into 3-5 specific sub-tasks
        3. Retrieve papers for each sub-task
        4. Score papers by relevance
        
        Args:
            state: Current research agent state
        
        Returns:
            Updated state with sub_tasks and retrieved_papers
        """
        logger.info("=" * 80)
        logger.info("PLANNER NODE: Decomposing research query")
        logger.info("=" * 80)
        
        # Get the user's query from the most recent message
        user_query = state.get("user_query", "")
        if not user_query and state["messages"]:
            user_query = state["messages"][-1].content
        
        state["user_query"] = user_query
        
        # Step 1: Use Gemini to decompose the query
        decomposition_prompt = f"""Analyze this AIML research question and break it down into 3-5 specific, 
actionable sub-queries that would help answer the main question comprehensively.

Main Query: "{user_query}"

For each sub-query, specify:
1. The sub-query text
2. The type of query (literature_search, benchmark_analysis, methodology_analysis, etc.)
3. Priority (1-5, where 1 is highest)

Format as JSON with keys: sub_queries (array of objects with 'query', 'type', 'priority')"""
        
        messages = [
            types.Content(
                role="user",
                parts=[types.Part.from_text(decomposition_prompt)]
            )
        ]
        
        try:
            response = self.client.models.generate_content(
                model=self.config.thinking_model if self.config.enable_thinking else self.config.model_name,
                contents=messages,
                config=types.GenerateContentConfig(
                    temperature=0.5,
                    max_output_tokens=2000,
                    thinking=types.ThinkingConfig(budget_tokens=10000) if self.config.enable_thinking else None
                )
            )
            
            # Extract thinking output if available
            for part in response.candidates[0].content.parts:
                if hasattr(part, 'thought'):
                    logger.info(f"Model Thinking: {part.thought[:500]}...")
            
            # Parse the decomposition response
            response_text = response.text
            json_match = response_text[response_text.find('{'):response_text.rfind('}')+1]
            decomposition = json.loads(json_match)
            sub_queries = decomposition.get("sub_queries", [])
            
        except Exception as e:
            logger.error(f"Error decomposing query with Gemini: {e}")
            sub_queries = [
                {"query": user_query, "type": "literature_search", "priority": 1}
            ]
        
        # Step 2: Create ResearchTask objects
        sub_tasks = []
        for i, sub_query_info in enumerate(sub_queries):
            task = ResearchTask(
                task_id=f"task_{i}_{uuid.uuid4().hex[:6]}",
                query=sub_query_info.get("query", user_query),
                task_type=sub_query_info.get("type", "literature_search"),
                status="pending",
                priority=sub_query_info.get("priority", 5)
            )
            sub_tasks.append(task)
        
        # Step 3: Retrieve papers for each sub-task
        all_papers = []
        for task in sub_tasks:
            logger.info(f"Retrieving papers for task: {task.query[:60]}...")
            
            try:
                query = self.retriever.construct_query(
                    keywords=task.query.split(),
                    title_only=False
                )
                papers = self.retriever.retrieve_papers(query, self.config.arxiv_results_per_query)
                
                # Rank by relevance to the task query
                ranked_papers = self.similarity.rank_papers_by_relevance(task.query, papers)
                all_papers.extend(ranked_papers)
                
                task.status = "completed"
                task.results = {
                    "papers_found": len(ranked_papers),
                    "top_relevance_score": ranked_papers[0].relevance_score if ranked_papers else 0
                }
                
            except Exception as e:
                logger.error(f"Error retrieving papers for task {task.task_id}: {e}")
                task.status = "failed"
                task.results = {"error": str(e)}
        
        # Deduplicate papers and limit to max_papers_to_analyze
        seen_ids = set()
        unique_papers = []
        for paper in all_papers:
            if paper.paper_id not in seen_ids:
                unique_papers.append(paper)
                seen_ids.add(paper.paper_id)
        
        papers_to_analyze = unique_papers[:self.config.max_papers_to_analyze]
        
        # Index papers for RAG
        self.rag_system.index_papers(papers_to_analyze)
        
        # Update state
        new_message = Message(
            type=MessageType.AI,
            content=f"Decomposed query into {len(sub_tasks)} sub-tasks. Retrieved {len(papers_to_analyze)} relevant papers."
        )
        
        return {
            "messages": [new_message],
            "user_query": user_query,
            "sub_tasks": sub_tasks,
            "retrieved_papers": papers_to_analyze,
            "papers_to_analyze": papers_to_analyze,
            "research_phase": "retrieval",
            "iteration_count": state.get("iteration_count", 0) + 1
        }
    
    # ========================================================================
    # EXECUTOR NODE: Generate and execute Python code for analysis
    # ========================================================================
    
    def executor_node(self, state: ResearchAgentState) -> Dict[str, Any]:
        """
        Execution node that generates Python code for empirical verification
        and analysis of the retrieved papers.
        
        Flow:
        1. Generate Python code to analyze paper metrics
        2. Execute the code in the Gemini sandbox
        3. Iterate if execution fails (up to 5 attempts)
        4. Store results for verification phase
        
        Args:
            state: Current research agent state
        
        Returns:
            Updated state with code_executions
        """
        logger.info("=" * 80)
        logger.info("EXECUTOR NODE: Generating and executing analysis code")
        logger.info("=" * 80)
        
        papers = state.get("papers_to_analyze", [])
        user_query = state.get("user_query", "")
        
        # Format papers for the prompt
        papers_context = format_papers_for_context(papers, max_papers=3)
        
        # Generate code execution prompt
        analysis_prompt = f"""Based on the following papers related to the query: "{user_query}"

{papers_context}

Write Python code to:
1. Extract key metrics and findings from the paper metadata
2. Analyze trends in the data (if applicable)
3. Verify statistical claims made in the abstracts
4. Generate insights about the research area

Use only these libraries: numpy, pandas, matplotlib, seaborn, json, re, datetime.

Output a dictionary with your findings."""
        
        code_results = []
        max_attempts = 5
        attempt = 0
        success = False
        
        while attempt < max_attempts and not success:
            attempt += 1
            logger.info(f"Code generation attempt {attempt}/{max_attempts}")
            
            try:
                messages = [
                    types.Content(
                        role="user",
                        parts=[types.Part.from_text(analysis_prompt)]
                    )
                ]
                
                response = self.client.models.generate_content(
                    model=self.config.model_name,
                    contents=messages,
                    config=types.GenerateContentConfig(
                        temperature=0.3,
                        max_output_tokens=3000,
                        tools=[types.Tool(google_search=types.GoogleSearch())] if False else []
                    )
                )
                
                # Extract code from response
                response_text = response.text
                code_blocks = self._extract_code_blocks(response_text)
                
                if code_blocks:
                    for code in code_blocks:
                        # Execute code using Gemini Code Execution
                        exec_result = self._execute_python_code(code, attempt, max_attempts)
                        code_results.append(exec_result)
                        
                        if exec_result.success:
                            success = True
                            logger.info(f"Code executed successfully on attempt {attempt}")
                
            except Exception as e:
                logger.error(f"Error in execution attempt {attempt}: {e}")
                error_result = CodeExecutionResult(
                    code="",
                    output="",
                    success=False,
                    execution_time=0.0,
                    error=str(e)
                )
                code_results.append(error_result)
        
        new_message = Message(
            type=MessageType.AI,
            content=f"Executed {len(code_results)} code blocks for empirical analysis."
        )
        
        return {
            "messages": [new_message],
            "code_executions": code_results,
            "research_phase": "verification",
        }
    
    # ========================================================================
    # VERIFIER NODE: Validate claims and check for hallucinations
    # ========================================================================
    
    def verifier_node(self, state: ResearchAgentState) -> Dict[str, Any]:
        """
        Verification node that validates claims against retrieved papers
        and checks for logical consistency.
        
        Flow:
        1. Extract claims from papers and code results
        2. Cross-reference claims against source material
        3. Check logical consistency using LLM-as-Judge
        4. Flag hallucinations and inconsistencies
        5. Generate confidence scores
        
        Args:
            state: Current research agent state
        
        Returns:
            Updated state with verification_results
        """
        logger.info("=" * 80)
        logger.info("VERIFIER NODE: Validating claims and checking consistency")
        logger.info("=" * 80)
        
        papers = state.get("retrieved_papers", [])
        code_results = state.get("code_executions", [])
        user_query = state.get("user_query", "")
        
        # Extract claims from papers
        claims_to_verify = []
        for paper in papers[:3]:  # Verify claims from top 3 papers
            claims_to_verify.extend(self._extract_claims_from_paper(paper))
        
        verification_results = []
        
        for claim in claims_to_verify[:5]:  # Verify up to 5 claims
            logger.info(f"Verifying claim: {claim[:60]}...")
            
            try:
                # Check against paper abstracts
                supporting_papers = []
                for paper in papers:
                    if self._claim_supported_by_paper(claim, paper):
                        supporting_papers.append(paper)
                
                # Use LLM-as-Judge to verify claim consistency
                verification_prompt = f"""Evaluate the following research claim based on the evidence provided:

Claim: "{claim}"

Supporting Papers: {len(supporting_papers)}
Main Research Query: "{user_query}"

Is this claim:
1. Verifiable (yes/no/partially)
2. Logically consistent with the query
3. Supported by the provided papers

Respond with JSON: {{
    "verified": boolean,
    "confidence": float between 0 and 1,
    "reasoning": string
}}"""
                
                messages = [
                    types.Content(
                        role="user",
                        parts=[types.Part.from_text(verification_prompt)]
                    )
                ]
                
                response = self.client.models.generate_content(
                    model=self.config.model_name,
                    contents=messages,
                    config=types.GenerateContentConfig(
                        temperature=0.2,
                        max_output_tokens=500
                    )
                )
                
                response_text = response.text
                json_match = response_text[response_text.find('{'):response_text.rfind('}')+1]
                verification_data = json.loads(json_match)
                
                result = VerificationResult(
                    claim=claim,
                    is_verified=verification_data.get("verified", False),
                    supporting_evidence=[p.paper_id for p in supporting_papers],
                    citations=[p.paper_id for p in supporting_papers],
                    confidence_score=verification_data.get("confidence", 0.5),
                    details=verification_data.get("reasoning", "")
                )
                verification_results.append(result)
                
            except Exception as e:
                logger.error(f"Error verifying claim: {e}")
                result = VerificationResult(
                    claim=claim,
                    is_verified=False,
                    supporting_evidence=[],
                    citations=[],
                    confidence_score=0.0,
                    details=f"Verification failed: {str(e)}"
                )
                verification_results.append(result)
        
        new_message = Message(
            type=MessageType.AI,
            content=f"Verified {len(verification_results)} claims from the research papers."
        )
        
        return {
            "messages": [new_message],
            "verification_results": verification_results,
            "claims_to_verify": claims_to_verify,
            "research_phase": "synthesis"
        }
    
    # ========================================================================
    # SYNTHESIS NODE: Generate final report with citations
    # ========================================================================
    
    def synthesis_node(self, state: ResearchAgentState) -> Dict[str, Any]:
        """
        Synthesis node that generates the final comprehensive report
        with proper citations and verified claims.
        
        Args:
            state: Current research agent state
        
        Returns:
            Updated state with final_report and report_sections
        """
        logger.info("=" * 80)
        logger.info("SYNTHESIS NODE: Generating final report")
        logger.info("=" * 80)
        
        user_query = state.get("user_query", "")
        papers = state.get("retrieved_papers", [])
        verification_results = state.get("verification_results", [])
        code_results = state.get("code_executions", [])
        
        # Prepare context for report generation
        verified_claims = [v for v in verification_results if v.is_verified]
        papers_context = format_papers_for_context(papers, max_papers=5)
        
        synthesis_prompt = f"""Generate a comprehensive research report answering the following query:

Query: "{user_query}"

Available research materials:
{papers_context}

Verified facts (confidence >= 0.7):
{json.dumps([v.to_dict() for v in verified_claims[:5]], indent=2)}

Requirements:
1. Structure: Executive Summary, Literature Review, Key Findings, Methodology, Analysis, Conclusion
2. Every claim must be cited: [Paper-ID] or [Code-Execution-Result]
3. Use markdown formatting with headers, lists, and emphasis
4. Include statistical analysis where applicable
5. Explicitly state limitations and uncertainty
6. Suggest future research directions

Generate a 2000-3000 word report."""
        
        try:
            messages = [
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(synthesis_prompt)]
                )
            ]
            
            response = self.client.models.generate_content(
                model=self.config.model_name,
                contents=messages,
                config=types.GenerateContentConfig(
                    temperature=0.7,
                    max_output_tokens=4000
                )
            )
            
            final_report = response.text
            
            # Generate citations list
            citations_used = [
                self.rag_system.generate_citation(p) for p in papers[:len(verified_claims)]
            ]
            
        except Exception as e:
            logger.error(f"Error generating final report: {e}")
            final_report = f"Error generating report: {str(e)}"
            citations_used = []
        
        new_message = Message(
            type=MessageType.AI,
            content="Generated comprehensive research report with citations and verification."
        )
        
        return {
            "messages": [new_message],
            "final_report": final_report,
            "citations_used": [{"citation": c} for c in citations_used],
            "research_phase": "synthesis"
        }
    
    # ========================================================================
    # HELPER METHODS
    # ========================================================================
    
    def _extract_code_blocks(self, text: str) -> List[str]:
        """Extract Python code blocks from markdown text."""
        import re
        pattern = r'```(?:python)?\n(.*?)\n```'
        matches = re.findall(pattern, text, re.DOTALL)
        return matches
    
    def _execute_python_code(self,
                            code: str,
                            attempt: int,
                            max_attempts: int) -> CodeExecutionResult:
        """
        Execute Python code using Gemini's code execution capability.
        """
        import time
        start_time = time.time()
        
        try:
            messages = [
                types.Content(
                    role="user",
                    parts=[
                        types.Part.from_text("Execute this Python code and return the output:"),
                        types.Part.from_text(f"```python\n{code}\n```")
                    ]
                )
            ]
            
            response = self.client.models.generate_content(
                model=self.config.model_name,
                contents=messages,
                config=types.GenerateContentConfig(
                    tools=[types.Tool(code_execution=types.CodeExecution())]
                )
            )
            
            # Extract code execution results
            output = ""
            for part in response.candidates[0].content.parts:
                if hasattr(part, 'code_execution_result'):
                    output = part.code_execution_result.output
            
            execution_time = time.time() - start_time
            
            return CodeExecutionResult(
                code=code,
                output=output,
                success=True,
                execution_time=execution_time
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            return CodeExecutionResult(
                code=code,
                output="",
                success=False,
                execution_time=execution_time,
                error=str(e)
            )
    
    def _extract_claims_from_paper(self, paper: ArxivPaper) -> List[str]:
        """Extract verifiable claims from paper abstract."""
        claims = []
        
        # Extract sentences with quantitative claims
        import re
        abstract = paper.abstract
        
        # Pattern for performance metrics
        metric_pattern = r'(\d+\.?\d*%?)\s+(?:accuracy|performance|improvement|increase|reduction)'
        metrics = re.findall(metric_pattern, abstract, re.IGNORECASE)
        for metric in metrics[:2]:
            claims.append(f"The paper reports {metric} in performance metrics")
        
        # Pattern for comparative claims
        comparative_pattern = r'(?:outperform|exceed|better than|worse than|improve[sd]?\s+upon|surpass).*?(?:baseline|SOTA|state-of-the-art)'
        if re.search(comparative_pattern, abstract, re.IGNORECASE):
            claims.append("The paper claims improvements over baseline methods")
        
        return claims
    
    def _claim_supported_by_paper(self, claim: str, paper: ArxivPaper) -> bool:
        """Check if a claim is supported by the paper's abstract."""
        # Simple keyword matching
        claim_keywords = set(claim.lower().split())
        abstract_keywords = set(paper.abstract.lower().split())
        
        # Check if at least 30% of claim keywords appear in abstract
        overlap = len(claim_keywords & abstract_keywords)
        return overlap / len(claim_keywords) > 0.3 if claim_keywords else False
