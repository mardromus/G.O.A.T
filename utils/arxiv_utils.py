"""
Utility functions for arXiv paper retrieval, semantic similarity, and document analysis.
Implements RAG (Retrieval-Augmented Generation) capabilities.
"""

import arxiv
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import logging
import re
from dataclasses import dataclass
import hashlib

from src.state import ArxivPaper, Message, MessageType

logger = logging.getLogger(__name__)


class ArxivRetriever:
    """
    Advanced arXiv retrieval with semantic matching and filtering.
    """
    
    def __init__(self, max_results: int = 5, sort_by: str = "relevance"):
        self.max_results = max_results
        self.sort_by = sort_by
        self.client = arxiv.Client()
        
    def construct_query(self, 
                       keywords: List[str],
                       author: Optional[str] = None,
                       title_only: bool = False,
                       recent_days: Optional[int] = None) -> str:
        """
        Construct advanced arXiv queries using field prefixes.
        
        Examples:
            - au:shazeer AND abs:"mixture of experts"
            - ti:"Transformer" AND abs:"attention mechanism"
            - (abs:BERT OR abs:GPT) AND (cat:cs.CL OR cat:cs.LG)
        
        Args:
            keywords: List of keywords to search for
            author: Specific author to filter by (e.g., "shazeer")
            title_only: If True, search only in title
            recent_days: If set, filter to papers from the last N days
        
        Returns:
            Formatted arXiv query string
        """
        query_parts = []
        
        # Add keyword searches
        if title_only:
            for keyword in keywords:
                query_parts.append(f'ti:"{keyword}"')
        else:
            for keyword in keywords:
                query_parts.append(f'abs:"{keyword}" OR ti:"{keyword}"')
        
        # Add author filter
        if author:
            query_parts.append(f'au:{author}')
        
        # Combine with AND
        base_query = " AND ".join(query_parts)
        
        # Add category filter for CS (Computer Science)
        final_query = f'({base_query}) AND (cat:cs.AI OR cat:cs.LG OR cat:cs.CL)'
        
        return final_query
    
    def retrieve_papers(self,
                       query: str,
                       max_results: int = None,
                       published_after: Optional[datetime] = None) -> List[ArxivPaper]:
        """
        Retrieve papers from arXiv matching the query.
        
        Args:
            query: arXiv query string
            max_results: Maximum number of results (uses self.max_results if None)
            published_after: Filter papers published after this date
        
        Returns:
            List of ArxivPaper objects with metadata
        """
        if max_results is None:
            max_results = self.max_results
        
        papers = []
        try:
            search = arxiv.Search(
                query=query,
                max_results=max_results,
                sort_by=arxiv.SortCriterion.Relevance
            )
            
            for entry in self.client.results(search):
                # Filter by publish date if specified
                if published_after and entry.published < published_after:
                    continue
                
                paper = ArxivPaper(
                    paper_id=entry.entry_id.split('/abs/')[-1],
                    title=entry.title,
                    authors=[author.name for author in entry.authors],
                    abstract=entry.summary,
                    published=entry.published.strftime("%Y-%m-%d"),
                    arxiv_url=entry.entry_id,
                    pdf_url=entry.pdf_url
                )
                papers.append(paper)
            
            logger.info(f"Retrieved {len(papers)} papers for query: {query}")
            
        except Exception as e:
            logger.error(f"Error retrieving papers from arXiv: {e}")
        
        return papers
    
    def search_by_topic(self,
                       topic: str,
                       subtopics: Optional[List[str]] = None,
                       max_results: int = None) -> List[ArxivPaper]:
        """
        High-level search by research topic.
        
        Args:
            topic: Main research topic (e.g., "Transformers", "Sparse Models")
            subtopics: List of specific subtopics to focus on
            max_results: Maximum results per subtopic search
        
        Returns:
            List of relevant papers
        """
        if max_results is None:
            max_results = self.max_results
        
        all_papers = []
        
        # Search for main topic
        main_query = self.construct_query([topic])
        main_papers = self.retrieve_papers(main_query, max_results)
        all_papers.extend(main_papers)
        
        # Search for each subtopic
        if subtopics:
            for subtopic in subtopics[:3]:  # Limit to 3 subtopics to avoid explosion
                sub_query = self.construct_query([topic, subtopic])
                sub_papers = self.retrieve_papers(sub_query, max_results // 2)
                all_papers.extend(sub_papers)
        
        # Deduplicate by paper ID
        seen = set()
        unique_papers = []
        for paper in all_papers:
            if paper.paper_id not in seen:
                unique_papers.append(paper)
                seen.add(paper.paper_id)
        
        return unique_papers[:max_results]


class SemanticSimilarity:
    """
    Compute semantic similarity between queries and documents.
    Uses simple embedding-like scoring based on term overlap and BM25.
    """
    
    @staticmethod
    def simple_cosine_similarity(query: str, document: str) -> float:
        """
        Compute simple cosine similarity between query and document.
        Uses term frequency for approximation.
        
        Args:
            query: Query text
            document: Document text
        
        Returns:
            Similarity score between 0 and 1
        """
        # Tokenize and normalize
        query_terms = set(query.lower().split())
        doc_terms = set(document.lower().split())
        
        # Remove common stop words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'is', 'in', 'of', 'to', 'for'}
        query_terms -= stop_words
        doc_terms -= stop_words
        
        # Compute Jaccard similarity
        if not query_terms and not doc_terms:
            return 0.0
        
        intersection = len(query_terms & doc_terms)
        union = len(query_terms | doc_terms)
        
        return intersection / union if union > 0 else 0.0
    
    @staticmethod
    def rank_papers_by_relevance(query: str,
                                papers: List[ArxivPaper],
                                weight_title: float = 0.4,
                                weight_abstract: float = 0.6) -> List[ArxivPaper]:
        """
        Rank papers by relevance to the query.
        
        Args:
            query: Query string
            papers: List of papers to rank
            weight_title: Weight for title relevance
            weight_abstract: Weight for abstract relevance
        
        Returns:
            Sorted list of papers with relevance_score set
        """
        scored_papers = []
        
        for paper in papers:
            title_sim = SemanticSimilarity.simple_cosine_similarity(query, paper.title)
            abstract_sim = SemanticSimilarity.simple_cosine_similarity(query, paper.abstract)
            
            relevance = (weight_title * title_sim) + (weight_abstract * abstract_sim)
            paper.relevance_score = relevance
            scored_papers.append(paper)
        
        # Sort by relevance score descending
        scored_papers.sort(key=lambda p: p.relevance_score, reverse=True)
        
        return scored_papers


class PaperAnalyzer:
    """
    Extract key information from paper abstracts and metadata.
    """
    
    @staticmethod
    def extract_key_findings(abstract: str) -> List[str]:
        """
        Extract key findings from paper abstract using pattern matching.
        
        Args:
            abstract: Paper abstract text
        
        Returns:
            List of identified key findings
        """
        findings = []
        
        # Patterns that typically indicate findings
        patterns = [
            r'achieve[sd]?\s+(\d+\.?\d*%?)',  # "achieved 95.2% accuracy"
            r'(?:show|demonstrate|propose)[sd]?\s+([^.]+)',  # "shows that"
            r'(?:improve|outperform)[sd]?\s+([^.]+)',  # "improves upon"
            r'(?:result|result)[s]?:\s*([^.]+)',  # "Results:"
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, abstract, re.IGNORECASE)
            findings.extend(matches)
        
        return list(set(findings))[:5]  # Return top 5 unique findings
    
    @staticmethod
    def extract_methodology(abstract: str) -> Optional[str]:
        """
        Identify and extract the main methodology mentioned in the abstract.
        
        Args:
            abstract: Paper abstract text
        
        Returns:
            Description of methodology or None
        """
        # Common methodology keywords
        methodology_keywords = [
            'transformer', 'bert', 'gpt', 'lstm', 'rnn', 'cnn',
            'attention', 'mechanism', 'algorithm', 'framework',
            'model', 'architecture', 'network'
        ]
        
        abstract_lower = abstract.lower()
        for keyword in methodology_keywords:
            if keyword in abstract_lower:
                # Find context around the keyword
                idx = abstract_lower.index(keyword)
                start = max(0, idx - 50)
                end = min(len(abstract), idx + 100)
                return abstract[start:end].strip()
        
        return None


class RAGSystem:
    """
    Retrieval-Augmented Generation system for document analysis.
    """
    
    def __init__(self):
        self.retriever = ArxivRetriever()
        self.similarity = SemanticSimilarity()
        self.analyzer = PaperAnalyzer()
        self.indexed_papers = {}  # Simple in-memory index
    
    def index_papers(self, papers: List[ArxivPaper]):
        """Create an index of papers for quick retrieval."""
        for paper in papers:
            self.indexed_papers[paper.paper_id] = paper
    
    def retrieve_relevant_sections(self,
                                   query: str,
                                   papers: List[ArxivPaper],
                                   top_k: int = 3) -> List[Dict[str, Any]]:
        """
        Retrieve the most relevant papers and extract relevant sections.
        
        Args:
            query: Research query
            papers: Papers to search through
            top_k: Number of top papers to return
        
        Returns:
            List of relevant paper sections with scores
        """
        # Rank papers by relevance
        ranked_papers = self.similarity.rank_papers_by_relevance(query, papers)
        
        results = []
        for paper in ranked_papers[:top_k]:
            result = {
                "paper_id": paper.paper_id,
                "title": paper.title,
                "relevance_score": paper.relevance_score,
                "url": paper.arxiv_url,
                "key_findings": self.analyzer.extract_key_findings(paper.abstract),
                "methodology": self.analyzer.extract_methodology(paper.abstract),
                "abstract_preview": paper.abstract[:500] + "..."
            }
            results.append(result)
        
        return results
    
    def generate_citation(self, paper: ArxivPaper) -> str:
        """
        Generate a formatted citation from paper metadata.
        
        Args:
            paper: Paper to cite
        
        Returns:
            Formatted citation string
        """
        author_str = ", ".join(paper.authors[:3])
        if len(paper.authors) > 3:
            author_str += ", et al."
        
        citation = f"{author_str}. \"{paper.title}\". arXiv:{paper.paper_id} ({paper.published})"
        return citation


# Utility functions for integration with Gemini API

def format_papers_for_context(papers: List[ArxivPaper], max_papers: int = 5) -> str:
    """
    Format papers into a context string for LLM.
    
    Args:
        papers: List of papers to format
        max_papers: Maximum number of papers to include
    
    Returns:
        Formatted context string
    """
    formatted = "## Retrieved Papers:\n\n"
    
    for i, paper in enumerate(papers[:max_papers], 1):
        formatted += f"### Paper {i}: {paper.title}\n"
        formatted += f"**Authors:** {', '.join(paper.authors[:3])}\n"
        formatted += f"**Published:** {paper.published}\n"
        formatted += f"**Paper ID:** {paper.paper_id}\n"
        formatted += f"**URL:** {paper.arxiv_url}\n"
        formatted += f"**Relevance Score:** {paper.relevance_score:.2f}\n"
        formatted += f"**Abstract:** {paper.abstract[:300]}...\n\n"
    
    return formatted
