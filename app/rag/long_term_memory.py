# app/rag/long_term_memory.py - COMPLETE WITH _load() METHOD
import json
import pickle
import os
from typing import List, Dict, Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import re
import unicodedata
from rapidfuzz import fuzz, process 

class LongTermMemory:
    """Long-term memory using improved TF-IDF"""
    
    def __init__(self, persist_dir: str = "./memory_db"):
        self.persist_dir = persist_dir
        self.vectorizer = TfidfVectorizer(
            max_features=500,
            stop_words=None,
            analyzer='char_wb',
            ngram_range=(2, 4)
        )
        self.terms = []
        self.metadata = []
        self.tfidf_matrix = None
        
        # Try to load existing memory
        if os.path.exists(persist_dir):
            self._load()
    
    def _load(self):
        """Load memory from disk"""
        try:
            # Load vectorizer
            vectorizer_path = os.path.join(self.persist_dir, 'vectorizer.pkl')
            if os.path.exists(vectorizer_path):
                with open(vectorizer_path, 'rb') as f:
                    self.vectorizer = pickle.load(f)
            
            # Load memory data
            memory_path = os.path.join(self.persist_dir, 'memory.pkl')
            if os.path.exists(memory_path):
                with open(memory_path, 'rb') as f:
                    memory_data = pickle.load(f)
                
                self.terms = memory_data['terms']
                self.metadata = memory_data['metadata']
                self.tfidf_matrix = memory_data['tfidf_matrix']
                
                print(f"✅ Loaded memory with {len(self.terms)} terms from {self.persist_dir}")
                return True
        except Exception as e:
            print(f"⚠️  Could not load memory: {e}")
            # If load fails, initialize empty
            self.terms = []
            self.metadata = []
            self.tfidf_matrix = None
        
        return False
    
    def _save(self):
        """Save memory to disk"""
        os.makedirs(self.persist_dir, exist_ok=True)
        
        # Save vectorizer
        with open(os.path.join(self.persist_dir, 'vectorizer.pkl'), 'wb') as f:
            pickle.dump(self.vectorizer, f)
        
        # Save memory data
        memory_data = {
            'terms': self.terms,
            'metadata': self.metadata,
            'tfidf_matrix': self.tfidf_matrix
        }
        
        with open(os.path.join(self.persist_dir, 'memory.pkl'), 'wb') as f:
            pickle.dump(memory_data, f)
        
        print(f"💾 Memory saved to {self.persist_dir}")
    
    def _normalize_for_matching(self, text: str) -> str:
        """
        Normalize text for reliable string matching.
        Preserves Arabic letters, English letters, and digits.
        """
        # 1. Normalize Unicode
        text = unicodedata.normalize('NFKD', text)
        # 2. Remove diacritical marks (tashkeel)
        text = ''.join(c for c in text if not unicodedata.combining(c))
        # 3. Convert to lowercase (only affects English)
        text = text.lower()
        # 4. Keep: Arabic letters, English letters, digits 0-9
        # Remove everything else (punctuation, symbols, etc.)
        text = re.sub(r'[^\u0600-\u06FFa-zA-Z0-9\s]', ' ', text)
        text = re.sub(r'\s+', ' ', text)      # Normalize whitespace
        return text.strip()
        
    def exact_search(self, user_input: str, language: Optional[str] = None) -> List[Dict]:
        """
        PRIMARY SEARCH: Find harmful terms via EXACT substring matching.
        """
        results = []
        normalized_input = self._normalize_for_matching(user_input)

        for i, term in enumerate(self.terms):
            if i >= len(self.metadata):
                continue
                
            metadata = self.metadata[i]
            term_lang = metadata.get("language", "")
            
            # Filter by language if requested
            if language and term_lang != language:
                continue
            
            # Normalize the term for comparison
            normalized_term = self._normalize_for_matching(term)
            
            # Check if the normalized term exists in the normalized input
            if normalized_term in normalized_input:
                results.append({
                    "term": term,
                    "language": term_lang,
                    "category": metadata.get("category", []),
                    "explanation": metadata.get("explanation", ""),
                    "rewrite_guidance": metadata.get("rewrite_guidance", ""),
                    "safe_alternatives": metadata.get("safe_alternatives", []),
                    "match_type": "exact",
                    "similarity": 1.0
                })
        
        return results

    def fuzzy_search(self, user_input: str, language: Optional[str] = None, score_cutoff: int = 85) -> List[Dict]:
        """
        SECONDARY SEARCH: Find harmful terms via FUZZY matching.
        """
        results = []
        normalized_input = self._normalize_for_matching(user_input)
        
        # Prepare list of terms to search, filtered by language
        terms_to_search = []
        term_indices = []
        
        for i, term in enumerate(self.terms):
            if i >= len(self.metadata):
                continue
            if language and self.metadata[i].get("language", "") != language:
                continue
            terms_to_search.append(self._normalize_for_matching(term))
            term_indices.append(i)
        
        # Use rapidfuzz's process.extract for efficient fuzzy matching
        matches = process.extract(
            normalized_input,
            terms_to_search,
            scorer=fuzz.token_sort_ratio,
            score_cutoff=score_cutoff,
            limit=5
        )
        
        for matched_term, score, index in matches:
            original_idx = term_indices[index]
            metadata = self.metadata[original_idx]
            
            results.append({
                "term": self.terms[original_idx],
                "language": metadata.get("language", ""),
                "category": metadata.get("category", []),
                "explanation": metadata.get("explanation", ""),
                "rewrite_guidance": metadata.get("rewrite_guidance", ""),
                "safe_alternatives": metadata.get("safe_alternatives", []),
                "match_type": "fuzzy",
                "similarity": score / 100.0
            })
        
        return results
    
    def _preprocess_text(self, text: str) -> str:
        """Preprocess text for TF-IDF - preserve numbers"""
        # Keep Arabic letters, English letters, digits
        text = re.sub(r'[^\u0600-\u06FFa-zA-Z0-9\s]', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        
        # Only lowercase English text
        if not any('\u0600' <= c <= '\u06FF' for c in text):
            text = text.lower()
        
        return text.strip()
    
    def search(self, query: str, language: Optional[str] = None, k: int = 3) -> List[Dict]:
        """TF-IDF similarity search (fallback)"""
        if self.tfidf_matrix is None or len(self.terms) == 0:
            return []
        
        # Preprocess query
        processed_query = self._preprocess_text(query)
        
        # Transform query to TF-IDF
        try:
            query_vector = self.vectorizer.transform([processed_query])
        except:
            vocab_size = len(self.vectorizer.get_feature_names_out())
            query_vector = np.zeros((1, vocab_size))
        
        # Calculate similarities
        similarities = cosine_similarity(query_vector, self.tfidf_matrix).flatten()
        
        # Get top k indices
        if len(similarities) > 0:
            top_k_indices = np.argsort(similarities)[-k:][::-1]
        else:
            return []
        
        # Prepare results
        results = []
        for idx in top_k_indices:
            if idx < len(self.metadata):
                metadata = self.metadata[idx]
                
                # Filter by language if specified
                if language and metadata.get("language") != language:
                    continue
                
                similarity = float(similarities[idx])
                
                # Only return if similarity > 0
                if similarity > 0:
                    results.append({
                        "term": self.terms[idx],
                        "language": metadata.get("language", ""),
                        "category": metadata.get("category", []),
                        "explanation": metadata.get("explanation", ""),
                        "rewrite_guidance": metadata.get("rewrite_guidance", ""),
                        "safe_alternatives": metadata.get("safe_alternatives", []),
                        "similarity": similarity
                    })
        
        return results
    
    def add_term(self, term_data: Dict):
        """Add a single harmful term to memory"""
        self.terms.append(term_data["term"])
        self.metadata.append({
            "language": term_data["language"],
            "category": term_data["category"],
            "explanation": term_data["explanation"],
            "rewrite_guidance": term_data.get("rewrite_guidance", ""),
            "safe_alternatives": term_data.get("safe_alternatives", [])
        })
        
        # Rebuild TF-IDF matrix
        self._rebuild_tfidf()
        
        # Save
        self._save()
        
        print(f"✅ Added term: '{term_data['term']}'")
        print(f"📊 Total terms: {len(self.terms)}")
    
    def add_terms_batch(self, terms_data: List[Dict]):
        """Add multiple terms at once"""
        for term_data in terms_data:
            self.terms.append(term_data["term"])
            self.metadata.append({
                "language": term_data["language"],
                "category": term_data["category"],
                "explanation": term_data["explanation"],
                "rewrite_guidance": term_data.get("rewrite_guidance", ""),
                "safe_alternatives": term_data.get("safe_alternatives", [])
            })
        
        # Rebuild TF-IDF matrix
        self._rebuild_tfidf()
        
        # Save
        self._save()
        
        print(f"✅ Added {len(terms_data)} terms")
        print(f"📊 Total terms: {len(self.terms)}")
    
    def _rebuild_tfidf(self):
        """Rebuild TF-IDF matrix from current terms"""
        if self.terms:
            self.tfidf_matrix = self.vectorizer.fit_transform(self.terms)
    
    def clear(self):
        """Clear all memory"""
        self.terms = []
        self.metadata = []
        self.tfidf_matrix = None
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 3),
            max_features=1000,
            stop_words='english'
        )
        
        # Remove saved files
        import shutil
        if os.path.exists(self.persist_dir):
            shutil.rmtree(self.persist_dir)
        
        print("🧹 Memory cleared")
    
    def get_stats(self) -> Dict:
        """Get memory statistics"""
        stats = {
            "total_terms": len(self.terms),
            "languages": {},
            "categories": {}
        }
        
        # Count by language
        for metadata in self.metadata:
            lang = metadata.get("language", "unknown")
            stats["languages"][lang] = stats["languages"].get(lang, 0) + 1
            
            # Count categories
            categories = metadata.get("category", [])
            if isinstance(categories, list):
                for cat in categories:
                    stats["categories"][cat] = stats["categories"].get(cat, 0) + 1
        
        return stats