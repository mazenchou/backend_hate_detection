# test_search_fix.py


# test_memory.py - Test EXISTING memory
print("🔍 TESTING EXISTING MEMORY")
print("="*60)

import sys
import os
sys.path.append(os.path.abspath('.'))

from app.rag.adaptive_retriever import AdaptiveRetriever

# Check memory exists
if not os.path.exists("./memory_db"):
    print("❌ No memory found! Run: python build_memory.py")
    exit()

print("✅ Loading existing memory from ./memory_db")

# Load existing (FAST - no rebuilding)
retriever = AdaptiveRetriever(persist_dir="./memory_db")

# Run tests
print("\n🧪 Testing...")

print("🔍 TESTING EXACT MATCHING FIX")
print("="*60)
from app.rag.memory_manager import MemoryManager
MemoryManager.create_memory_from_json(
    json_path="data/rag/harm_lexicon.json",
    persist_dir="./memory_db"
)
import sys
import os
sys.path.append(os.path.abspath('.'))

# First, ensure your memory has the right data
# (Your existing test_faiss.py should have set this up)

try:
    from app.rag.adaptive_retriever import AdaptiveRetriever
    
    retriever = AdaptiveRetriever(persist_dir="./memory_db")
    
    # CRITICAL TEST CASES that were failing before
    test_cases = [
        ("You're such a bitch!", ["bitch"], "English insult"),
        ("هو ميبون ومش ناقص", ["ميبون"], "Tunisian Arabic - كان مفقود!"),
        ("ميبون يحكي فيك هكا", ["ميبون"], "Arabic in sentence"),
        ("YA 9a7ba ROH", ["9a7ba"], "Mixed case Arabic"),
        ("that CUNT is crazy", ["cunt"], "Uppercase English"),
        ("Hello world", [], "Clean text"),
        ("You're a بسبوسة", [], "Arabic compliment (clean)"),
    ]
    
    print("\nRunning critical tests:\n")
    all_passed = True
    
    for text, expected_terms, description in test_cases:
        print(f"Test: {description}")
        print(f"  Input: '{text}'")
        
        result = retriever.retrieve(text)
        found_terms = [h['term'] for h in result['harmful_terms_found']]
        
        # Check if we found exactly what we expected
        if set(found_terms) == set(expected_terms):
            print(f"  ✅ PASS - Found: {found_terms}")
            if found_terms:
                print(f"     Match types: {[h.get('match_type') for h in result['harmful_terms_found']]}")
        else:
            print(f"  ❌ FAIL - Expected: {expected_terms}, Got: {found_terms}")
            print(f"     Search layers used: {result.get('search_layers_used', [])}")
            all_passed = False
        
        print()
    
    print("="*60)
    if all_passed:
        print("🎉 ALL CRITICAL TESTS PASSED! Exact matching is fixed.")
    else:
        print("⚠️  Some tests failed. Check your data and normalization.")
    
    # Show how the system works
    print("\n" + "="*60)
    print("DEMONSTRATION:")
    print("="*60)
    
    demo_text = "هو ميبون وقال يا 9a7ba روح"
    print(f"Analyzing: '{demo_text}'")
    result = retriever.retrieve(demo_text)
    
    print(f"Detected language: {result['detected_language']}")
    print(f"Should rewrite: {result['should_rewrite']}")
    print(f"Terms found: {len(result['harmful_terms_found'])}")
    
    if result['harmful_terms_found']:
        print("\nDetails:")
        for h in result['harmful_terms_found']:
            print(f"  • '{h['term']}' via {h.get('match_type')} match")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()