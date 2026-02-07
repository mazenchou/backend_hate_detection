"""
Test complete RAG system.
"""

import sys
import os
sys.path.append(os.path.abspath('.'))

from app.workflows.nodes.analyzer import analyze_content
from app.workflows.nodes.hitl_queue import hitl_queue

print("🧪 TESTING COMPLETE RAG SYSTEM")
print("="*60)

# Test cases
test_cases = [
    {
        "text": "You're such a bitch",
        "expected": "HATE",
        "should_use_rag": True,
        "description": "Known term in memory"
    },
    {
        "text": "Hello, how are you?",
        "expected": "SAFE",
        "should_use_rag": False,
        "description": "Clean text"
    },
    {
        "text": "YA 9a7ba miboun",
        "expected": "HATE",
        "should_use_rag": True,
        "description": "Tunisian Arabic slang"
    },
    {
        "text": "کلب mrigla فلوسة",  # Mixed unknown terms
        "expected": "UNCERTAIN",
        "should_use_rag": False,
        "description": "Unfamiliar terms (should trigger HITL or external)"
    }
]

for i, test in enumerate(test_cases, 1):
    print(f"\n📝 Test {i}: {test['description']}")
    print(f"   Input: '{test['text']}'")
    
    result = analyze_content(test['text'])
    
    print(f"\n   Results:")
    print(f"   - Classification: {result.get('is_hate_speech')}")
    print(f"   - Confidence: {result.get('confidence', 0):.2f}")
    print(f"   - RAG Used: {result.get('rag_used', False)}")
    if result.get('rag_terms_found'):
        print(f"   - RAG Terms: {result['rag_terms_found']}")
    if result.get('requires_human_review'):
        print(f"   - ⚠️ Flagged for HITL review")
    if result.get('suggestion'):
        print(f"   - Suggestion: {result['suggestion']}")

print("\n" + "="*60)
print("📊 HITL Queue Stats:")
stats = hitl_queue.get_stats()
print(f"   Total cases: {stats['total_cases']}")
print(f"   Pending review: {stats['pending']}")

print("\n✅ Complete system test done!")