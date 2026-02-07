import json
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

class CulturalRAG:
    def __init__(self):
        # Load KB
        kb_path = Path(__file__).parent.parent.parent / "data" / "rag" / "cultural_kb.json"
        with open(kb_path, "r", encoding="utf-8") as f:
            self.kb = json.load(f)
        
        # Extract texts for TF-IDF
        self.kb_texts = [entry["text"] for entry in self.kb]
        
        # Create TF-IDF vectorizer (lightweight, no GPU needed)
        self.vectorizer = TfidfVectorizer()
        self.kb_vectors = self.vectorizer.fit_transform(self.kb_texts)
    
    def retrieve(self, query: str, top_k: int = 1) -> list:
        """Retrieve using both TF-IDF and keyword matching"""
        query_lower = query.lower()
        
        # First: check for exact keyword matches
        for entry in self.kb:
            if any(kw in query_lower for kw in entry.get("keywords", [])):
                return [entry]
        
        # Fallback: TF-IDF
        query_vec = self.vectorizer.transform([query])
        similarities = cosine_similarity(query_vec, self.kb_vectors).flatten()
        top_indices = np.argsort(similarities)[-top_k:][::-1]
        return [self.kb[i] for i in top_indices if similarities[i] > 0.1]