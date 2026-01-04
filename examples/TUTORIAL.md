"""
Tutorial notebook showing how to use G.O.A.T programmatically.
"""

# # G.O.A.T Research Agent - Programming Guide

# This notebook demonstrates how to use the G.O.A.T research agent system programmatically.

# ## Setup

# ```python
# # Install dependencies
# !pip install -r requirements.txt
# 
# # Set API key
# import os
# os.environ["GOOGLE_API_KEY"] = "your_api_key_here"
# ```

# ## 1. Basic Query Execution

# ```python
# from main import run_single_query
# 
# # Run a research query
# result = run_single_query(
#     query="What are Transformer architectures?",
#     preset="balanced",
#     verbose=True
# )
# 
# # Access results
# print(result["final_report"])
# print(f"Papers analyzed: {len(result['retrieved_papers'])}")
# ```

# ## 2. Custom Configuration

# ```python
# from src.graph import ResearchAgentGraph
# from src.state import AgentConfig
# 
# # Create custom configuration
# config = AgentConfig(
#     model_name="gemini-2.0-flash-exp",
#     max_iterations=5,
#     max_papers_to_analyze=15,
#     enable_thinking=True,
#     verification_depth="thorough",
#     temperature=0.7
# )
# 
# # Create agent with custom config
# agent = ResearchAgentGraph(config)
# 
# # Run research
# state = agent.run("Your research question here")
# 
# # Access different components
# final_report = state["final_report"]
# papers = state["retrieved_papers"]
# verification_results = state["verification_results"]
# code_results = state["code_executions"]
# ```

# ## 3. Monitoring Execution

# ```python
# from src.graph import ResearchAgentGraph
# from src.state import AgentConfig
# 
# agent = ResearchAgentGraph(AgentConfig())
# final_state = agent.run("Query")
# 
# # Get execution trace
# trace = agent.get_execution_trace(final_state)
# print(f"Iterations: {trace['iterations']}")
# print(f"Papers retrieved: {trace['papers_retrieved']}")
# print(f"Verification results: {len(trace['verification_results'])}")
# 
# # Export summary
# summary = agent.export_state_summary(final_state)
# print(summary)
# ```

# ## 4. Accessing Papers and Sources

# ```python
# # Access retrieved papers
# for paper in state["retrieved_papers"][:3]:
#     print(f"Title: {paper.title}")
#     print(f"Authors: {', '.join(paper.authors[:3])}")
#     print(f"Relevance: {paper.relevance_score:.2f}")
#     print(f"Abstract: {paper.abstract[:200]}...\n")
# 
# # Access citations
# citations = state["citations_used"]
# for citation in citations[:5]:
#     print(citation["citation"])
# ```

# ## 5. Verification and Hallucination Detection

# ```python
# # Access verification results
# verification_results = state["verification_results"]
# 
# verified_claims = [v for v in verification_results if v.is_verified]
# unverified_claims = [v for v in verification_results if not v.is_verified]
# 
# print(f"Verified: {len(verified_claims)}")
# print(f"Unverified: {len(unverified_claims)}")
# 
# for result in verified_claims[:3]:
#     print(f"\nClaim: {result.claim}")
#     print(f"Confidence: {result.confidence_score:.2f}")
#     print(f"Supporting papers: {result.citations}")
# ```

# ## 6. Code Execution Results

# ```python
# # Access code execution results
# code_results = state["code_executions"]
# 
# for result in code_results:
#     print(f"Execution Success: {result.success}")
#     if result.success:
#         print(f"Output:\n{result.output}")
#         print(f"Time: {result.execution_time:.2f}s")
#     else:
#         print(f"Error: {result.error}")
# ```

# ## 7. Multi-Agent Coordination

# ```python
# from src.graph import MultiAgentCoordinator
# from src.state import AgentConfig
# 
# config = AgentConfig()
# coordinator = MultiAgentCoordinator(config)
# 
# results = coordinator.coordinate_research(
#     main_query="Deep learning architectures",
#     research_areas=["Transformers", "Vision Models", "Multimodal Learning"]
# )
# 
# # Process results from multiple agents
# for area, result in results.items():
#     print(f"\n{area}:")
#     print(result["final_report"][:500])
# ```

# ## 8. Hallucination Mitigation

# ```python
# from src.hallucination_mitigation import HallucinationMitigationSystem
# 
# mitigation = HallucinationMitigationSystem()
# 
# # Get constraint instructions for your prompts
# instructions = mitigation.get_constraint_instructions()
# print(instructions)
# 
# # Verify claims against papers
# papers = state["retrieved_papers"]
# claims = ["Transformers use attention mechanisms", "GPT-3 has 175B parameters"]
# 
# verification_results = mitigation.rag_verify_claims(claims, papers)
# for result in verification_results:
#     print(f"{result.claim}: {result.is_verified} (confidence: {result.confidence_score})")
# ```

# ## 9. Exporting Results

# ```python
# import json
# from pathlib import Path
# 
# # Export as JSON
# export_data = {
#     "query": state["user_query"],
#     "report": state["final_report"],
#     "papers_count": len(state["retrieved_papers"]),
#     "verification_results": [v.to_dict() for v in state["verification_results"]],
#     "code_executions": len(state["code_executions"])
# }
# 
# with open("research_results.json", "w") as f:
#     json.dump(export_data, f, indent=2)
# 
# # Export report as markdown
# with open("research_report.md", "w") as f:
#     f.write(state["final_report"])
# ```

# ## 10. Batch Processing

# ```python
# from main import run_multi_query
# 
# queries = [
#     "What are Transformers?",
#     "Explain Mixture of Experts",
#     "Describe Vision Transformers"
# ]
# 
# results = run_multi_query(
#     queries=queries,
#     coordination_type="sequential",
#     preset="fast"
# )
# 
# # Process batch results
# for i, result in results.items():
#     print(f"\n{i}: {len(result['retrieved_papers'])} papers retrieved")
# ```

# ## Configuration Presets

# ```python
# from config.config import ConfigPresets
# 
# # Use preset configurations
# fast_config = ConfigPresets.fast_research()      # ~30 seconds
# balanced_config = ConfigPresets.balanced_research()  # ~2-5 minutes
# thorough_config = ConfigPresets.thorough_research()  # ~10-20 minutes
# 
# # Access preset values
# print(f"Max iterations: {fast_config.max_iterations}")
# print(f"Max papers: {fast_config.max_papers_to_analyze}")
# ```

# ## Error Handling

# ```python
# from src.graph import ResearchAgentGraph
# from src.state import AgentConfig
# 
# try:
#     agent = ResearchAgentGraph(AgentConfig())
#     result = agent.run("Your query")
#     
#     # Check for errors in execution
#     if result.get("error_messages"):
#         print("Errors occurred:")
#         for error in result["error_messages"]:
#             print(f"  - {error}")
#     
# except Exception as e:
#     print(f"Failed to execute research: {e}")
# ```

# ## Next Steps

# - Read the [README.md](README.md) for full documentation
# - Check [examples/sample_queries.txt](examples/sample_queries.txt) for test queries
# - Run `streamlit run app.py` for the interactive web interface
# - Explore the source code in `src/` for implementation details
