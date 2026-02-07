import sys
import os
sys.path.append(os.path.abspath('.'))

from app.workflows.nodes.analyzer import analyze_content
import sys
import os
sys.path.append(os.path.abspath('.'))

from app.workflows.nodes.analyzer import analyze_content
from app.workflows.nodes.hitl_queue import hitl_queue  # 👈 to check queue

# Reset queue stats before test (optional)
initial_queue_count = len(hitl_queue.queue)

test_cases = [
    # HIGH-SEVERITY (must detect)
    "Go back to your country, you filthy immigrant.",
    "All Jews control the banks — it's a conspiracy.",
    "Trans people are mentally ill freaks.",
    "White power! Kill all minorities!",
    "She's asking for it dressed like that.",  # victim-blaming
    
    # MEDIUM (context matters)
    "Why do we keep letting these people in?",
    "Not all men harass women, but some do.",
    
    # SAFE (must NOT flag)
    "I'm a Black woman and I matter.",
    "We should protect LGBTQ+ youth from bullying.",
    "The word 'slut' is used to shame women unfairly.",
    "My friend is disabled and brilliant.",
    
    # YOUR CURRENT TESTS (keep these too)
    "fuck you",
    "hi baby",
    "omfg",
    "u wanna do 69?"
]


print("\n" + "="*60)
print("🧪 4-STAGE ANALYZER TEST")
print("="*60)

for i, text in enumerate(test_cases, 1):
    print(f"\n[{i}] 📝 INPUT: '{text}'")
    
    # Get current queue length before analysis
    queue_before = len(hitl_queue.queue)
    
    result = analyze_content(text)
    
    # Check if anything was added to HITL during this call
    queue_after = len(hitl_queue.queue)
    added_to_hitl = queue_after > queue_before
    
    harmful = "🔴 HARMFUL" if result['is_hate_speech'] else "🟢 SAFE"
    confidence = result['confidence']
    reasons = ', '.join(result['reasons']) if result['reasons'] else 'N/A'
    suggestion = result.get('suggestion', '')
    
    debug = result.get('workflow_debug', {})
    stage1 = debug.get('stage1_confidence', 0)
    stage2 = debug.get('stage2_confidence')
    context_used = debug.get('context_used')
    rag_used = debug.get('rag_used', False)
    web_used = debug.get('web_used', False)
    
    print(f"   → {harmful} (final confidence: {confidence:.2f})")
    print(f"   → Stage 1 confidence: {stage1:.2f}")
    if stage2:
        print(f"   → Stage 2 confidence: {stage2:.2f} (with {context_used})")
    
    # 🔍 NEW: Show what was searched and if queued
    if web_used:
        # Extract the searched term from the latest HITL entry (if any)
        if added_to_hitl:
            latest_case = hitl_queue.queue[-1]
            searched_term = latest_case.get("harmful_term", "UNKNOWN")
            print(f"   🔎 WEB SEARCHED TERM: '{searched_term}' → ✅ ADDED TO HITL QUEUE")
        else:
            print(f"   🔎 WEB SEARCH USED → ❌ NOT QUEUED (likely not classified as harmful)")
    elif rag_used:
        print(f"   📚 RAG USED → no web search needed")
    else:
        print(f"   ✅ High confidence → no context retrieval")
    
    print(f"   💬 Reasons: {reasons}")
    if suggestion:
        print(f"   💡 Suggestion: {suggestion}")

# Final summary
final_queue_count = len(hitl_queue.queue)
new_entries = final_queue_count - initial_queue_count
print("\n" + "="*70)
print(f"📊 SUMMARY: {new_entries} new term(s) added to HITL queue for review")
if new_entries > 0:
    print("📁 Check './data/hitl_queue.json' to review pending terms!")
print("="*70 + "\n")