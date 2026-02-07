"""
External search fallback using Tavily.
Only used when RAG + LLM both have low confidence.
"""

import os
import logging
from typing import List, Dict, Optional
from dotenv import load_dotenv
load_dotenv()  # Loads .env file
try:
    from tavily import TavilyClient
    TAVILY_AVAILABLE = True
except ImportError:
    TAVILY_AVAILABLE = False

logger = logging.getLogger(__name__)


class ExternalSearch:
    """
    Simplified external search for rare terms.
    """
    
    def __init__(self):
        api_key = os.getenv("TAVILY_API_KEY")
        
        if not api_key or not TAVILY_AVAILABLE:
            logger.warning("Tavily not configured - external search disabled")
            self.client = None
        else:
            self.client = TavilyClient(api_key=api_key)
            logger.info("Tavily search enabled")
    
    def is_available(self) -> bool:
        return self.client is not None
    
    def search_term_meaning(self, term: str, language: str) -> Optional[str]:
        """
        Search for meaning of unknown slang/term.
        
        Args:
            term: The unknown term
            language: Language context
        
        Returns:
            Explanation string or None
        """
        if not self.is_available():
            return None
        
        # Build focused query
        lang_map = {
            "tunisian_arabic": "Tunisian Arabic",
            "arabic": "Arabic",
            "french": "French",
            "english": "English"
        }
        lang_name = lang_map.get(language, "")
        
        query = f"What does '{term}' mean in {lang_name} slang or hate speech context?"
        
        try:
            logger.info(f"Searching Tavily: {query}")
            
            response = self.client.search(
                query=query,
                max_results=2,
                search_depth="basic"
            )
            
            # Extract first relevant result
            results = response.get('results', [])
            if results:
                first_result = results[0]
                content = first_result.get('content', '')
                
                # Return concise explanation
                return content[:300] + "..." if len(content) > 300 else content
            
            return None
            
        except Exception as e:
            logger.error(f"Tavily search failed: {e}")
            return None


# Global instance
external_search = ExternalSearch()