# app/rag/memory_manager.py
import json
from typing import List, Dict
from .long_term_memory import LongTermMemory

class MemoryManager:
    """Handles loading and saving memory from/to files"""
    
    @staticmethod
    def create_memory_from_json(json_path: str, persist_dir: str = "./memory_db"):
        """
        Create memory from JSON file (run once to build initial memory)
        """
        # Load your JSON data
        with open(json_path, "r", encoding="utf-8") as f:
            terms = json.load(f)
        
        print(f"📥 Loaded {len(terms)} terms from {json_path}")
        
        # Create memory instance
        memory = LongTermMemory(persist_dir)
        
        # Add all terms
        memory.add_terms_batch(terms)
        
        print(f"✅ Created memory with {len(terms)} terms")
        return len(terms)
    
    @staticmethod
    def export_to_json(memory: LongTermMemory, output_path: str):
        """
        Export current memory to JSON file
        """
        # Convert to JSON format
        terms = []
        for i, term in enumerate(memory.terms):
            if i < len(memory.metadata):
                terms.append({
                    "term": term,
                    "language": memory.metadata[i].get("language", ""),
                    "category": memory.metadata[i].get("category", []),
                    "explanation": memory.metadata[i].get("explanation", ""),
                    "rewrite_guidance": memory.metadata[i].get("rewrite_guidance", ""),
                    "safe_alternatives": memory.metadata[i].get("safe_alternatives", [])
                })
        
        # Save to file
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(terms, f, ensure_ascii=False, indent=2)
        
        print(f"✅ Exported {len(terms)} terms to {output_path}")
        return len(terms)
    
    @staticmethod
    def add_terms_from_json(memory: LongTermMemory, json_path: str):
        """
        Add terms from JSON file to existing memory
        """
        with open(json_path, "r", encoding="utf-8") as f:
            new_terms = json.load(f)
        
        memory.add_terms_batch(new_terms)
        print(f"✅ Added {len(new_terms)} new terms")
        return len(new_terms)