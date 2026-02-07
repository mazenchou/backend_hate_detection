# app/rag/adaptive_retriever.py - COMPLETE REWRITE
from typing import List, Dict, Optional
from .long_term_memory import LongTermMemory
from app.services.language_service import detect_language
class AdaptiveRetriever:
    """Smart retriever with layered search strategy."""
    
    def __init__(self, persist_dir: str = "./memory_db"):
        self.memory = LongTermMemory(persist_dir)
    
    
    def retrieve(self, user_input: str, user_language: Optional[str] = None):
        """
        SIMPLIFIED: Don't filter by language, search everything
        """
        if not user_language:
            user_language = detect_language(user_input)
        
        harmful_terms_found = []
        
        # LAYER 1: Exact search (NO language filter)
        exact_results = self.memory.exact_search(user_input, language=None)  # ← Changed
        harmful_terms_found.extend(exact_results)
        
        # LAYER 2: Fuzzy search (NO language filter)
        if len(harmful_terms_found) < 2:
            fuzzy_results = self.memory.fuzzy_search(user_input, language=None, score_cutoff=80)  # ← Changed
            for fuzzy_term in fuzzy_results:
                if not any(exact_term['term'] == fuzzy_term['term'] for exact_term in exact_results):
                    harmful_terms_found.append(fuzzy_term)
        
        # LAYER 3: TF-IDF (NO language filter)
        if len(harmful_terms_found) == 0:
            tfidf_results = self.memory.search(user_input, language=None, k=3)  # ← Changed
            for result in tfidf_results:
                if result.get('similarity', 0) > 0.65:
                    result['match_type'] = 'semantic'
                    harmful_terms_found.append(result)
        
        # Remove duplicates
        unique_terms = []
        seen_terms = set()
        for term_info in harmful_terms_found:
            if term_info['term'] not in seen_terms:
                seen_terms.add(term_info['term'])
                unique_terms.append(term_info)
        
        return {
            "user_input": user_input,
            "detected_language": user_language,
            "harmful_terms_found": unique_terms,
            "should_rewrite": len(unique_terms) > 0,
            "harmful_count": len(unique_terms),
            "search_layers_used": self._get_search_layers_used(unique_terms)
        }
    
    def _get_search_layers_used(self, results: List[Dict]) -> List[str]:
        """Track which search layers found results."""
        layers = set()
        for result in results:
            layers.add(result.get('match_type', 'unknown'))
        return list(layers)
    
    def get_rewrite_suggestions(self, user_input: str) -> List[str]:
        """Get safe alternatives for harmful content."""
        result = self.retrieve(user_input)
        
        suggestions = []
        for term_info in result["harmful_terms_found"]:
            if term_info.get("safe_alternatives"):
                suggestions.extend(term_info["safe_alternatives"])
            if term_info.get("rewrite_guidance"):
                suggestions.append(term_info["rewrite_guidance"])
        
        # Remove duplicates while preserving order
        seen = set()
        unique_suggestions = [x for x in suggestions if not (x in seen or seen.add(x))]
        
        return unique_suggestions if unique_suggestions else ["No harmful content detected"]