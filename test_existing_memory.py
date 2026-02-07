# test_existing_memory.py - Tests WITHOUT rebuilding
print("🔍 TESTING EXISTING MEMORY (NO REBUILD)")
print("="*60)

import sys
import os
sys.path.append(os.path.abspath('.'))

from app.rag.adaptive_retriever import AdaptiveRetriever

# Check if memory exists
if not os.path.exists("./memory_db"):
    print("❌ No memory found!")
    print("Run: python build_memory_once.py")
    exit()

print("✅ Loading EXISTING memory from ./memory_db")
print("   (No rebuilding - using pre-computed embeddings)")

# Load existing memory (FAST)
retriever = AdaptiveRetriever(persist_dir="./memory_db")

# Test cases
test_cases = [
    ("You're such a bitch!", ["bitch"], "English insult"),
    ("هو ميبون ومش ناقص", ["ميبون"], "Tunisian Arabic"),
    ("YA 9a7ba ROH", ["9a7ba"], "Mixed case"),
    ("that CUNT is crazy", ["cunt"], "Uppercase English"),
    ("Hello world", [], "Clean text"),
]

print("\n🧪 Running tests:\n")
all_passed = True

for text, expected, description in test_cases:
    print(f"Test: {description}")
    print(f"  Input: '{text}'")
    
    result = retriever.retrieve(text)
    found = [h['term'] for h in result['harmful_terms_found']]
    
    if set(found) == set(expected):
        print(f"  ✅ PASS - Found: {found}")
        if result['harmful_terms_found']:
            match_types = [h.get('match_type', 'exact') for h in result['harmful_terms_found']]
            print(f"     Match types: {match_types}")
    else:
        print(f"  ❌ FAIL - Expected: {expected}, Got: {found}")
        all_passed = False
    
    print()

print("="*60)
if all_passed:
    print("🎉 ALL TESTS PASSED!")
    print("\nYour long-term memory is:")
    print("1. ✅ Built once")
    print("2. ✅ Loaded fast")
    print("3. ✅ Working correctly")
    print("\nNow use in your RAG system!")
else:
    print("⚠️ Some tests failed")