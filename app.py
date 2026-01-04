"""
Streamlit UI for the autonomous research agent.
Provides chat interface, thinking visualization, and real-time monitoring.
"""

import streamlit as st
from streamlit_chat import message as st_message
import json
import logging
from datetime import datetime
from typing import Dict, Any, List

from src.graph import ResearchAgentGraph
from src.state import Message, MessageType, AgentConfig
from src.hallucination_mitigation import HallucinationMitigationSystem
from utils.arxiv_utils import format_papers_for_context

# ============================================================================
# Configuration
# ============================================================================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Streamlit page configuration
st.set_page_config(
    page_title="G.O.A.T Research Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# Session State Initialization
# ============================================================================

if "research_agent" not in st.session_state:
    config = AgentConfig(
        enable_thinking=True,
        enable_code_execution=True,
        hallucination_check_enabled=True,
        max_iterations=3
    )
    st.session_state.research_agent = ResearchAgentGraph(config)

if "conversation_history" not in st.session_state:
    st.session_state.conversation_history = []

if "research_state" not in st.session_state:
    st.session_state.research_state = None

if "current_execution" not in st.session_state:
    st.session_state.current_execution = None

if "show_advanced_metrics" not in st.session_state:
    st.session_state.show_advanced_metrics = False


# ============================================================================
# UI Component: Header
# ============================================================================

st.markdown("""
# 🤖 G.O.A.T: Autonomous Research Agent System

**G**enesis **O**f **A**gentic **T**hinking - An advanced autonomous research system 
utilizing Gemini 2.5/3.0 and code execution frameworks for empirical scientific discovery.

---
""")


# ============================================================================
# Sidebar Configuration
# ============================================================================

with st.sidebar:
    st.header("⚙️ Configuration")
    
    # Model Selection
    model_choice = st.selectbox(
        "🧠 Model Selection",
        ["gemini-2.0-flash-exp", "gemini-2.0-flash-thinking-exp", "gemini-3.0-flash"]
    )
    
    # Research Depth
    research_depth = st.select_slider(
        "🔍 Research Depth",
        options=["Shallow", "Moderate", "Thorough"],
        value="Moderate"
    )
    
    # Max Iterations
    max_iterations = st.slider(
        "🔄 Max Iterations",
        min_value=1,
        max_value=5,
        value=3,
        help="Maximum number of research loops before synthesis"
    )
    
    # Enable/Disable Features
    st.subheader("Features")
    enable_thinking = st.checkbox("💭 Enable Thinking Mode", value=True)
    enable_code = st.checkbox("💻 Enable Code Execution", value=True)
    enable_hallucination_check = st.checkbox("🛡️ Enable Hallucination Mitigation", value=True)
    
    # Advanced Settings
    with st.expander("Advanced Settings"):
        temperature = st.slider(
            "Temperature",
            min_value=0.0,
            max_value=1.0,
            value=0.7,
            step=0.1
        )
        max_papers = st.number_input(
            "Max Papers to Analyze",
            min_value=1,
            max_value=20,
            value=10
        )
        arxiv_results = st.number_input(
            "arXiv Results per Query",
            min_value=1,
            max_value=10,
            value=5
        )
    
    # Display Settings
    st.subheader("Display")
    show_thinking = st.checkbox("Show Thinking Process", value=True)
    show_sources = st.checkbox("Show Paper Sources", value=True)
    show_metrics = st.checkbox("Show Execution Metrics", value=False)
    
    # About Section
    with st.expander("ℹ️ About"):
        st.markdown("""
        **G.O.A.T** implements an advanced agentic research architecture combining:
        
        - **Reasoning**: Gemini 2.0/3.0 Flash with thinking mode
        - **Verification**: Python code execution in sandbox environment
        - **Grounding**: arXiv API for scientific literature
        - **Orchestration**: LangGraph state machines
        - **Mitigation**: Multi-layer hallucination detection
        
        Built for AIML research with empirical verification.
        """)


# ============================================================================
# Main Chat Interface
# ============================================================================

st.header("💬 Research Chat")

# Display chat history
for chat_message in st.session_state.conversation_history:
    with st.chat_message(
        "assistant" if chat_message["role"] == "ai" else "user",
        avatar="🤖" if chat_message["role"] == "ai" else "👤"
    ):
        st.markdown(chat_message["content"])


# ============================================================================
# Input and Processing
# ============================================================================

# User input
user_query = st.chat_input(
    "🔬 Ask a research question about AIML...",
    key="user_input"
)

if user_query:
    # Add user message to history
    st.session_state.conversation_history.append({
        "role": "user",
        "content": user_query,
        "timestamp": datetime.now().isoformat()
    })
    
    # Display user message
    with st.chat_message("user", avatar="👤"):
        st.markdown(user_query)
    
    # Process the query
    with st.chat_message("assistant", avatar="🤖"):
        st.markdown("## 🔄 Research in Progress...")
        
        # Create placeholder containers for dynamic updates
        thinking_container = st.container()
        progress_container = st.container()
        results_container = st.container()
        
        # Create the agent with updated config
        config = AgentConfig(
            model_name=model_choice,
            enable_thinking=enable_thinking,
            enable_code_execution=enable_code,
            hallucination_check_enabled=enable_hallucination_check,
            max_iterations=max_iterations,
            temperature=temperature,
            max_papers_to_analyze=max_papers,
            arxiv_results_per_query=arxiv_results,
            verification_depth=research_depth.lower()
        )
        
        agent = ResearchAgentGraph(config)
        
        # Display progress
        with progress_container:
            st.info("📋 Phase: Planning & Literature Retrieval...")
        
        # Run the research agent
        try:
            final_state = agent.run(user_query)
            st.session_state.research_state = final_state
            
            # Clear loading state
            progress_container.empty()
            
            # ================================================================
            # Display Results
            # ================================================================
            
            with results_container:
                # Tab structure for organized results
                tab1, tab2, tab3, tab4, tab5 = st.tabs([
                    "📄 Report",
                    "📚 Sources",
                    "🔬 Analysis",
                    "✅ Verification",
                    "📊 Metrics"
                ])
                
                # Tab 1: Final Report
                with tab1:
                    st.subheader("Research Report")
                    final_report = final_state.get("final_report", "")
                    if final_report:
                        st.markdown(final_report)
                    else:
                        st.warning("No report generated")
                
                # Tab 2: Sources and Papers
                with tab2:
                    st.subheader("Retrieved Papers")
                    papers = final_state.get("retrieved_papers", [])
                    
                    if papers:
                        for i, paper in enumerate(papers[:5], 1):
                            with st.expander(f"📄 {i}. {paper.title[:60]}..."):
                                st.markdown(f"""
                                **Authors:** {', '.join(paper.authors[:3])}
                                
                                **Published:** {paper.published}
                                
                                **Paper ID:** `{paper.paper_id}`
                                
                                **Link:** [{paper.arxiv_url}]({paper.arxiv_url})
                                
                                **Relevance Score:** {paper.relevance_score:.2f}
                                
                                **Abstract:**
                                {paper.abstract}
                                """)
                    else:
                        st.info("No papers retrieved")
                    
                    # Citations
                    citations = final_state.get("citations_used", [])
                    if citations:
                        st.subheader("Citation List")
                        for i, citation in enumerate(citations[:10], 1):
                            st.text(f"{i}. {citation.get('citation', 'N/A')}")
                
                # Tab 3: Code Analysis
                with tab3:
                    st.subheader("Code Execution Results")
                    code_results = final_state.get("code_executions", [])
                    
                    if code_results:
                        for i, result in enumerate(code_results[:3], 1):
                            with st.expander(f"💻 Execution {i}", expanded=(i==1)):
                                col1, col2 = st.columns([1, 1])
                                
                                with col1:
                                    st.text_area(
                                        "Code",
                                        value=result.code,
                                        height=150,
                                        disabled=True
                                    )
                                
                                with col2:
                                    st.success(result.output) if result.success else st.error(result.error)
                                    st.caption(f"⏱️ {result.execution_time:.2f}s")
                    else:
                        st.info("No code executions performed")
                
                # Tab 4: Verification Results
                with tab4:
                    st.subheader("Claim Verification")
                    verification_results = final_state.get("verification_results", [])
                    
                    if verification_results:
                        verified = [v for v in verification_results if v.is_verified]
                        unverified = [v for v in verification_results if not v.is_verified]
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            st.metric("✅ Verified Claims", len(verified))
                        with col2:
                            st.metric("❌ Unverified Claims", len(unverified))
                        
                        st.divider()
                        
                        # Show verified claims
                        if verified:
                            st.success("**Verified Claims:**")
                            for v in verified[:5]:
                                st.markdown(f"""
                                - **{v.claim}**
                                  - Confidence: {v.confidence_score:.2f}
                                  - Citations: {', '.join(v.citations[:2])}
                                """)
                        
                        # Show unverified claims
                        if unverified:
                            st.warning("**Claims Requiring Further Verification:**")
                            for v in unverified[:3]:
                                st.markdown(f"""
                                - **{v.claim}**
                                  - Confidence: {v.confidence_score:.2f}
                                """)
                    else:
                        st.info("No verification performed")
                
                # Tab 5: Execution Metrics
                with tab5:
                    st.subheader("Execution Metrics")
                    
                    trace = agent.get_execution_trace(final_state)
                    
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("🔄 Iterations", trace["iterations"])
                    with col2:
                        st.metric("📚 Papers", trace["papers_retrieved"])
                    with col3:
                        st.metric("💻 Code Executions", trace["code_executions"])
                    
                    st.divider()
                    
                    # Detailed metrics
                    if show_metrics or st.checkbox("Show Detailed Metrics"):
                        st.json(trace)
                    
                    # Execution summary
                    st.subheader("Summary")
                    summary = agent.export_state_summary(final_state)
                    st.markdown(summary)
            
            # Add to conversation history
            st.session_state.conversation_history.append({
                "role": "ai",
                "content": final_report if final_report else "Research completed. See results in tabs above.",
                "timestamp": datetime.now().isoformat()
            })
            
            # Rerun to display updated chat
            st.rerun()
        
        except Exception as e:
            st.error(f"❌ Error during research execution: {str(e)}")
            logger.error(f"Research execution error: {e}", exc_info=True)


# ============================================================================
# Sidebar Utilities
# ============================================================================

with st.sidebar:
    st.divider()
    st.subheader("🛠️ Utilities")
    
    # Clear History
    if st.button("🗑️ Clear Chat History"):
        st.session_state.conversation_history = []
        st.session_state.research_state = None
        st.success("History cleared!")
        st.rerun()
    
    # Export Results
    if st.session_state.research_state:
        if st.button("📥 Export Results"):
            export_data = {
                "query": st.session_state.research_state.get("user_query"),
                "report": st.session_state.research_state.get("final_report"),
                "papers_analyzed": len(st.session_state.research_state.get("retrieved_papers", [])),
                "verification_results": [
                    v.to_dict() for v in st.session_state.research_state.get("verification_results", [])
                ],
                "timestamp": datetime.now().isoformat()
            }
            
            st.download_button(
                label="Download JSON",
                data=json.dumps(export_data, indent=2),
                file_name=f"research_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json"
            )
            
            st.download_button(
                label="Download Report (Markdown)",
                data=export_data["report"],
                file_name=f"research_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                mime="text/markdown"
            )


# ============================================================================
# Footer
# ============================================================================

st.divider()
st.markdown("""
---
**G.O.A.T Research Agent** v1.0 | Built with Gemini 2.5/3.0 + LangGraph + Streamlit
| [Documentation](https://github.com/kusha-research/GOAT) | [Report Issues](https://github.com)
""")
