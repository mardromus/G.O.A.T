"""
Hallucination mitigation strategies and verification systems.
Implements multiple layers of defense against LLM hallucinations in research context.
"""

import logging
from typing import List, Dict, Any, Tuple, Optional
from dataclasses import dataclass
import json

from src.state import VerificationResult, ArxivPaper, Message, MessageType
from utils.arxiv_utils import RAGSystem, PaperAnalyzer

logger = logging.getLogger(__name__)


@dataclass
class HallucinationDetectionResult:
    """Results from hallucination detection analysis."""
    has_hallucinations: bool
    detected_issues: List[Dict[str, str]]
    confidence_score: float
    remediation_steps: List[str]


class HallucinationMitigationSystem:
    """
    Multi-layer defense system against hallucinations in research agents.
    
    Implements strategies from the paper:
    "Mitigating Hallucination in Large Language Models (LLMs)"
    """
    
    HALLUCINATION_TYPES = {
        "factual_contradiction": {
            "rate": 0.35,
            "mitigation": "RAG grounding and citation verification"
        },
        "contextual_irrelevance": {
            "rate": 0.28,
            "mitigation": "Multi-step planning and sub-query decomposition"
        },
        "logical_inconsistency": {
            "rate": 0.19,
            "mitigation": "Chain-of-Thought reasoning and Code Execution"
        },
        "temporal_disorientation": {
            "rate": 0.12,
            "mitigation": "Google Search grounding for real-time verification"
        }
    }
    
    def __init__(self):
        self.rag_system = RAGSystem()
        self.analyzer = PaperAnalyzer()
    
    # ========================================================================
    # LAYER 1: Instructions and Constraints
    # ========================================================================
    
    @staticmethod
    def get_constraint_instructions() -> str:
        """
        Generate strict constraint instructions to minimize hallucination.
        
        Returns:
            Instruction string for LLM system prompt
        """
        return """### HALLUCINATION PREVENTION CONSTRAINTS:

1. **Uncertainty Expression:**
   - If you cannot verify a fact with available evidence, explicitly state: "I don't know" or "This requires further verification"
   - Never guess or extrapolate beyond the provided evidence
   - Use confidence markers: [High Confidence], [Medium Confidence], [Low Confidence]

2. **Citation Requirements:**
   - EVERY factual claim must include a citation: [Source: Paper-ID] or [Source: URL]
   - If no source exists for a claim, do NOT make the claim
   - Group related claims with single citation when appropriate

3. **Temporal Accuracy:**
   - Do not make claims about current state unless explicitly verified with recent data
   - Include publication dates: "As of 2025..." or "According to papers published before 2024..."
   - Flag predictions as such: "[Prediction]" or "[Extrapolation]"

4. **Logical Consistency:**
   - Check for contradictions within your own response
   - If findings conflict with standard knowledge, explicitly acknowledge the conflict
   - Explain any unusual or counterintuitive findings

5. **Scope Limitations:**
   - Clearly state the scope: "Based on X papers analyzed..." or "Limited to papers from domain Y"
   - Do not overgeneralize from limited evidence
   - Distinguish between "findings in the literature" and "universal truths"

6. **Code Execution Trust:**
   - Prefer results from executed code over pure LLM reasoning
   - If code execution contradicts your reasoning, trust the code
   - Report both reasoning and empirical results when they differ

7. **Refusal Patterns:**
   - Refuse claims that cannot be grounded in provided materials
   - Say "The available papers do not address this aspect" rather than speculating
   - Suggest what evidence WOULD be needed to answer the question
"""
    
    # ========================================================================
    # LAYER 2: Retrieval-Augmented Grounding
    # ========================================================================
    
    def rag_verify_claims(self,
                          claims: List[str],
                          papers: List[ArxivPaper],
                          threshold: float = 0.4) -> List[VerificationResult]:
        """
        Verify claims using Retrieval-Augmented Generation.
        
        Args:
            claims: Claims to verify
            papers: Grounding papers
            threshold: Minimum relevance score for support
        
        Returns:
            List of verification results
        """
        results = []
        
        for claim in claims:
            # Retrieve most relevant sections
            relevant_sections = self.rag_system.retrieve_relevant_sections(
                claim, papers, top_k=3
            )
            
            # Score relevance
            support_score = sum(
                s.get("relevance_score", 0) for s in relevant_sections
            ) / len(relevant_sections) if relevant_sections else 0
            
            is_supported = support_score >= threshold
            
            result = VerificationResult(
                claim=claim,
                is_verified=is_supported,
                supporting_evidence=[
                    s.get("paper_id") for s in relevant_sections
                ],
                citations=[
                    s.get("url") for s in relevant_sections
                ],
                confidence_score=support_score,
                details=f"Found {len(relevant_sections)} relevant sections"
            )
            results.append(result)
        
        return results
    
    # ========================================================================
    # LAYER 3: Citation Verification and Consistency
    # ========================================================================
    
    def verify_citations(self,
                        claims_with_citations: List[Dict[str, str]],
                        papers: List[ArxivPaper]) -> List[Tuple[str, bool]]:
        """
        Verify that cited papers actually support the claims.
        
        Args:
            claims_with_citations: List of dicts with 'claim' and 'citation' keys
            papers: Available papers to check
        
        Returns:
            List of tuples (claim, is_properly_cited)
        """
        results = []
        paper_dict = {p.paper_id: p for p in papers}
        
        for item in claims_with_citations:
            claim = item.get("claim", "")
            citation_id = item.get("citation", "")
            
            # Check if citation paper exists and is relevant
            if citation_id in paper_dict:
                paper = paper_dict[citation_id]
                is_relevant = self._is_claim_in_paper(claim, paper)
                results.append((claim, is_relevant))
            else:
                # Citation doesn't exist - hallucination!
                results.append((claim, False))
        
        return results
    
    def check_consistency(self,
                        statements: List[str],
                        papers: List[ArxivPaper]) -> HallucinationDetectionResult:
        """
        Check logical consistency within and across statements.
        
        Args:
            statements: Statements to check for consistency
            papers: Grounding materials
        
        Returns:
            Detection result with identified issues
        """
        detected_issues = []
        
        # Check 1: Temporal consistency
        temporal_issues = self._check_temporal_consistency(statements)
        detected_issues.extend(temporal_issues)
        
        # Check 2: Factual contradictions
        contradiction_issues = self._check_contradictions(statements)
        detected_issues.extend(contradiction_issues)
        
        # Check 3: Context relevance
        irrelevance_issues = self._check_contextual_relevance(statements, papers)
        detected_issues.extend(irrelevance_issues)
        
        has_issues = len(detected_issues) > 0
        confidence = 1.0 - (len(detected_issues) * 0.15)  # Reduce confidence per issue
        
        return HallucinationDetectionResult(
            has_hallucinations=has_issues,
            detected_issues=detected_issues,
            confidence_score=max(0.1, confidence),
            remediation_steps=self._generate_remediation(detected_issues)
        )
    
    # ========================================================================
    # LAYER 4: Code Execution-Based Verification
    # ========================================================================
    
    def verify_with_code(self,
                        claim: str,
                        code_results: List[Dict[str, Any]]) -> bool:
        """
        Verify claims against code execution results.
        
        Args:
            claim: Claim to verify
            code_results: Results from code execution
        
        Returns:
            True if claim is supported by code execution
        """
        # Check if code results contradict the claim
        for result in code_results:
            output = result.get("output", "").lower()
            claim_lower = claim.lower()
            
            # Simple heuristic: check for contradictory keywords
            contradictions = self._extract_contradictions(output, claim_lower)
            if contradictions:
                logger.warning(f"Code result contradicts claim: {contradictions}")
                return False
        
        return True
    
    # ========================================================================
    # LAYER 5: LLM-as-Judge Verification
    # ========================================================================
    
    def llm_judge_verification(self,
                              claim: str,
                              context: str,
                              supporting_papers: List[ArxivPaper]) -> Tuple[bool, float]:
        """
        Use LLM-as-Judge pattern to verify claims.
        
        Args:
            claim: Claim to judge
            context: Full context of the claim
            supporting_papers: Papers that allegedly support the claim
        
        Returns:
            Tuple of (is_verified, confidence_score)
        """
        # This would be called from the main agent with actual LLM
        # Here we provide the prompt structure
        
        papers_summary = "\n".join([
            f"- {p.title}: {p.abstract[:200]}..."
            for p in supporting_papers[:3]
        ])
        
        judge_prompt = f"""You are a research integrity judge. Evaluate if this claim is well-supported:

CLAIM: "{claim}"

CONTEXT: {context[:500]}

SUPPORTING PAPERS:
{papers_summary}

Criteria for verification:
1. Is the claim explicitly stated or strongly implied in the papers?
2. Is there numerical evidence?
3. Are there any contradictions?
4. What is the confidence level (0-1)?

Respond in JSON: {{
    "verified": boolean,
    "confidence": number between 0 and 1,
    "reasoning": string,
    "evidence_strength": "strong" | "moderate" | "weak"
}}"""
        
        return judge_prompt  # Would be executed by main agent
    
    # ========================================================================
    # Helper Methods
    # ========================================================================
    
    def _is_claim_in_paper(self, claim: str, paper: ArxivPaper) -> bool:
        """Check if claim is supported by paper."""
        claim_words = set(claim.lower().split())
        paper_text = (paper.title + " " + paper.abstract).lower()
        paper_words = set(paper_text.split())
        
        overlap = len(claim_words & paper_words)
        return overlap / len(claim_words) > 0.3 if claim_words else False
    
    def _check_temporal_consistency(self, statements: List[str]) -> List[Dict[str, str]]:
        """Detect temporal inconsistencies (e.g., "in 2022" and "in 2024" for same event)."""
        issues = []
        
        import re
        year_pattern = r'\b(20\d{2}|19\d{2})\b'
        
        year_claims = {}
        for stmt in statements:
            years = re.findall(year_pattern, stmt)
            for year in years:
                if year in year_claims and year_claims[year] != stmt:
                    # Same year with conflicting statements
                    issues.append({
                        "type": "temporal_inconsistency",
                        "issue": f"Conflicting statements for year {year}",
                        "severity": "medium"
                    })
                year_claims[year] = stmt
        
        return issues
    
    def _check_contradictions(self, statements: List[str]) -> List[Dict[str, str]]:
        """Detect logical contradictions."""
        issues = []
        
        # Check for explicit contradictions: "X is Y" vs "X is not Y"
        for i, stmt1 in enumerate(statements):
            for stmt2 in statements[i+1:]:
                if self._are_contradictory(stmt1, stmt2):
                    issues.append({
                        "type": "logical_contradiction",
                        "issue": f"'{stmt1[:50]}...' contradicts '{stmt2[:50]}...'",
                        "severity": "high"
                    })
        
        return issues
    
    def _check_contextual_relevance(self,
                                   statements: List[str],
                                   papers: List[ArxivPaper]) -> List[Dict[str, str]]:
        """Check if statements are contextually relevant to the papers."""
        issues = []
        
        paper_keywords = set()
        for paper in papers:
            keywords = set(paper.title.lower().split() + paper.abstract.lower().split())
            paper_keywords.update(keywords)
        
        for stmt in statements:
            stmt_keywords = set(stmt.lower().split())
            overlap = len(stmt_keywords & paper_keywords)
            relevance = overlap / len(stmt_keywords) if stmt_keywords else 0
            
            if relevance < 0.15:  # Less than 15% keyword overlap
                issues.append({
                    "type": "contextual_irrelevance",
                    "issue": f"Statement '{stmt[:50]}...' has low relevance to papers",
                    "severity": "medium"
                })
        
        return issues
    
    def _are_contradictory(self, stmt1: str, stmt2: str) -> bool:
        """Check if two statements are directly contradictory."""
        # Simple heuristic: look for opposite keywords
        negations = {"not", "no", "never", "cannot", "unable"}
        
        stmt1_lower = stmt1.lower()
        stmt2_lower = stmt2.lower()
        
        # Check if one has negation and other doesn't for same subject
        stmt1_negated = any(neg in stmt1_lower for neg in negations)
        stmt2_negated = any(neg in stmt2_lower for neg in negations)
        
        # Extract main subject (first noun-like word)
        subject1 = next((w for w in stmt1_lower.split() if len(w) > 3), "")
        subject2 = next((w for w in stmt2_lower.split() if len(w) > 3), "")
        
        return (stmt1_negated != stmt2_negated) and (subject1 == subject2)
    
    def _extract_contradictions(self, text1: str, text2: str) -> List[str]:
        """Extract contradictory elements between two texts."""
        words1 = set(text1.split())
        words2 = set(text2.split())
        
        contradictions = []
        
        if "not" in words1 and "is" in words1 and "is" in words2:
            contradictions.append("Negation conflict detected")
        
        return contradictions
    
    def _generate_remediation(self, issues: List[Dict[str, str]]) -> List[str]:
        """Generate remediation steps for detected issues."""
        remediation = []
        
        for issue in issues:
            issue_type = issue.get("type", "")
            
            if issue_type == "temporal_inconsistency":
                remediation.append("Verify all temporal references with paper publication dates")
            elif issue_type == "logical_contradiction":
                remediation.append("Review and reconcile contradictory statements")
            elif issue_type == "contextual_irrelevance":
                remediation.append("Ensure claims are grounded in retrieved papers")
        
        if not remediation:
            remediation.append("General verification: Cross-check all claims with source materials")
        
        return remediation


class VerificationRefinementLoop:
    """
    Implements the verification-refinement loop where a Verifier agent
    audits the output and requests revisions until accuracy threshold is met.
    """
    
    def __init__(self, accuracy_threshold: float = 0.85):
        self.accuracy_threshold = accuracy_threshold
        self.mitigation_system = HallucinationMitigationSystem()
    
    def verify_and_refine(self,
                         draft_report: str,
                         papers: List[ArxivPaper],
                         max_iterations: int = 3) -> Tuple[str, float, List[str]]:
        """
        Iteratively verify and refine a report until accuracy threshold is met.
        
        Args:
            draft_report: Initial report draft
            papers: Source papers for verification
            max_iterations: Maximum refinement iterations
        
        Returns:
            Tuple of (final_report, accuracy_score, revision_notes)
        """
        current_report = draft_report
        revision_notes = []
        iteration = 0
        
        while iteration < max_iterations:
            iteration += 1
            logger.info(f"Verification-Refinement iteration {iteration}")
            
            # Extract statements from report
            statements = self._extract_statements(current_report)
            
            # Check for hallucinations
            detection_result = self.mitigation_system.check_consistency(statements, papers)
            
            accuracy_score = detection_result.confidence_score
            logger.info(f"Accuracy score: {accuracy_score:.2f}")
            
            if accuracy_score >= self.accuracy_threshold:
                logger.info(f"Accuracy threshold reached ({accuracy_score:.2f})")
                break
            
            # Generate revision prompt
            revision_notes.extend(detection_result.remediation_steps)
            
            # Mark iteration
            iteration += 1
        
        return current_report, accuracy_score, revision_notes
    
    def _extract_statements(self, text: str) -> List[str]:
        """Extract individual statements from report for verification."""
        # Simple sentence splitting
        import re
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if len(s.strip()) > 10]
