#!/usr/bin/env python3
"""
Test script for HITL workflow.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.workflows.nodes.analyzer import analyze_content
from app.workflows.nodes.hitl_queue import hitl_queue

def test_hitl_workflow():
    """Test the HITL workflow with example cases."""
    
    print("=" * 60)
    print("🧪 TESTING HITL WORKFLOW")
    print("=" * 60)
    
    # Clear any existing queue for clean test
    if os.path.exists("./data/hitl_queue.json"):
        os.remove("./data/hitl_queue.json")
    
    # Test cases that should trigger HITL
    test_cases = [
        ("no way bum", "en"),           # High confidence harmful → RAG verification
        ("are you a mid?", "en"),       # Low confidence → Review
        ("smd", "en"),                  # High confidence harmful → RAG verification
        ("69", "en"),          # Should NOT trigger HITL
    ]
    
    print("\n1️⃣  Running analysis on test cases...")
    print("-" * 40)
    
    results = []
    for text, lang in test_cases:
        print(f"\n🔍 Analyzing: '{text}'")
        result = analyze_content(text, lang)
        
        hitl_triggered = result.get("needs_human_review", False)
        hitl_reason = result.get("workflow_debug", {}).get("hitl_reason", "")
        
        status = "🚨 HITL TRIGGERED" if hitl_triggered else "✅ No HITL"
        
        print(f"   Result: is_hate_speech={result['is_hate_speech']}, confidence={result['confidence']}")
        print(f"   Status: {status}")
        if hitl_reason:
            print(f"   Reason: {hitl_reason}")
        
        results.append((text, result, hitl_triggered))
    
    print("\n" + "=" * 60)
    print("2️⃣  Checking HITL Queue Status")
    print("-" * 40)
    
    stats = hitl_queue.get_stats()
    pending_cases = hitl_queue.get_pending_cases()
    
    print(f"📊 Queue Stats:")
    print(f"   Total cases: {stats['total_cases']}")
    print(f"   Pending: {stats['pending']}")
    print(f"   Reviewed: {stats['reviewed']}")
    print(f"   RAG additions: {stats['rag_additions']}")
    
    print(f"\n📋 Pending Cases ({len(pending_cases)}):")
    for i, case in enumerate(pending_cases, 1):
        print(f"\n   {i}. Case ID: {case['id']}")
        print(f"      Text: '{case['text']}'")
        print(f"      Reason: {case['flagged_reason']}")
        print(f"      RAG Addition: {'Yes' if case['rag_addition'] else 'No'}")
        if case['rag_addition'] and case['harmful_term']:
            print(f"      Term to add: '{case['harmful_term']}'")
    
    print("\n" + "=" * 60)
    print("3️⃣  Simulating Human Reviews")
    print("-" * 40)
    
    # Simulate human reviewing each pending case
    for case in pending_cases:
        print(f"\n📝 Reviewing case: {case['id']}")
        print(f"   Text: '{case['text']}'")
        
        # Different decisions based on case type
        if case['rag_addition']:
            # For RAG verification cases, human approves the harmful term
            decision = "approve_harmful"
            explanation = "Confirmed as derogatory slang"
            rag_explanation = "Derogatory term for lazy or irresponsible person"
            
            print(f"   🚨 This is a RAG verification case!")
            print(f"   🤖 Model says: {case['model_response'].get('reasons', [])}")
            print(f"   👤 Human decision: APPROVE for RAG addition")
            
            success = hitl_queue.submit_review(
                case_id=case['id'],
                human_decision=decision,
                explanation=explanation,
                rag_explanation=rag_explanation
            )
            
            if success and case.get('harmful_term'):
                # Simulate adding to RAG
                print(f"   📚 Adding '{case['harmful_term']}' to RAG knowledge base")
                print(f"   📝 Explanation: {rag_explanation}")
        else:
            # For low confidence cases, human reviews and rejects
            decision = "reject_harmful"
            explanation = "Not actually harmful, just slang"
            
            print(f"   👤 Human decision: REJECT - not harmful")
            
            hitl_queue.submit_review(
                case_id=case['id'],
                human_decision=decision,
                explanation=explanation
            )
    
    print("\n" + "=" * 60)
    print("4️⃣  Final Queue Status")
    print("-" * 40)
    
    final_stats = hitl_queue.get_stats()
    print(f"📊 Final Stats:")
    print(f"   Total cases: {final_stats['total_cases']}")
    print(f"   Pending: {final_stats['pending']}")
    print(f"   Reviewed: {final_stats['reviewed']}")
    print(f"   RAG additions: {final_stats['rag_additions']}")
    
    print("\n" + "=" * 60)
    print("✅ TEST COMPLETE")
    print("=" * 60)
    
    # Print summary
    print("\n📋 SUMMARY:")
    print(f"   • {final_stats['total_cases']} cases were flagged for HITL")
    print(f"   • {final_stats['rag_additions']} terms approved for RAG addition")
    print(f"   • All cases have been reviewed by human")
    
    # Show what would be added to RAG
    print("\n📚 Terms that would be added to RAG:")
    for case in hitl_queue.queue:
        if case.get('rag_added') and case.get('harmful_term'):
            print(f"   • '{case['harmful_term']}' - {case.get('rag_explanation', 'No explanation')}")

if __name__ == "__main__":
    test_hitl_workflow()