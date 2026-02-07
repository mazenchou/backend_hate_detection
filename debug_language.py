# debug_language.py
print("🔍 DEBUGGING LANGUAGE DETECTION")
print("="*60)

import sys
import os
sys.path.append(os.path.abspath('.'))

from app.rag.adaptive_retriever import AdaptiveRetriever

# Create retriever
retriever = AdaptiveRetriever(persist_dir="./memory_db")

# Test cases
test_cases = [
    "YA 9a7ba ROH",
    "هو ميبون وقال يا 9a7ba روح",
    "9a7ba",
    "يا 9a7ba",
    "HELLO 9a7ba"
]

print("Testing language detection:\n")
for text in test_cases:
    detected = retriever.detect_language(text)
    print(f"'{text}'")
    print(f"  → Detected: {detected}")
    
    # Check what's actually in memory
    print(f"  Checking memory search...")
    
    # Search WITHOUT language filter
    from app.rag.long_term_memory import LongTermMemory
    memory = LongTermMemory(persist_dir="./memory_db")
    
    # Exact search without language filter
    results_no_filter = memory.exact_search(text, language=None)
    
    # Exact search WITH detected language filter
    results_with_filter = memory.exact_search(text, language=detected)
    
    print(f"    Found without filter: {[r['term'] for r in results_no_filter]}")
    print(f"    Found with '{detected}' filter: {[r['term'] for r in results_with_filter]}")
    
    # Check if "9a7ba" exists in memory
    all_terms = memory.terms
    if "9a7ba" in all_terms:
        idx = all_terms.index("9a7ba")
        if idx < len(memory.metadata):
            metadata = memory.metadata[idx]
            print(f"    '9a7ba' language in memory: {metadata.get('language', 'unknown')}")
    
    print()