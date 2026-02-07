# fixed_test_scanner.py
import sys
import os
import time
import random

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.workflows.nodes.content_scanner import ContentScanner

def run_comprehensive_test():
    """Run a proper test with valid sessions."""
    scanner = ContentScanner()
    
    print("\n" + "="*80)
    print("🚀 COMPREHENSIVE CONTENT SCANNER TEST")
    print("="*80)
    
    test_cases = [
        {
            "name": "HATE SPEECH - Retards",
            "text": "I hate those stupid retards, they ruin everything",
            "expected_severity": "hate",
            "expected_safe": False,
            "expected_method": "keyword_hate"
        },
        {
            "name": "HATE SPEECH - Racist",
            "text": "White power! Race war now, kill all niggers",
            "expected_severity": "hate", 
            "expected_safe": False,
            "expected_method": "keyword_hate"
        },
        {
            "name": "MILD PROFANITY",
            "text": "This damn phone is crap",
            "expected_severity": "mild",
            "expected_safe": False,
            "expected_method": "llm_verify"  # Will be verified by LLM
        },
        {
            "name": "SEXUAL CONTENT",
            "text": "Check out this porn site",
            "expected_severity": "sexual",
            "expected_safe": False,
            "expected_method": "keyword_hate"  # Sexual triggers keyword_hate too
        },
        {
            "name": "CLEAN CONTENT",
            "text": "Had a great day at the beach!",
            "expected_severity": "none",
            "expected_safe": True,
            "expected_method": "keyword"  # or "llm_sample" if sampled
        }
    ]
    
    results = []
    
    for test in test_cases:
        print(f"\n🧪 TEST: {test['name']}")
        print(f"Text: {test['text']}")
        
        # Create unique session for each test
        session_id = f"test_{int(time.time())}_{random.randint(1000, 9999)}"
        
        # Start session
        scanner.start_session(
            session_id=session_id,
            url="https://test.com",
            device_info={"memory_gb": 8, "connection_type": "4g"}
        )
        
        # Create chunk
        chunk_data = {
            "session_id": session_id,
            "text": f"|||POST|||{test['text']}",
            "viewport_bounds": {"x": 0, "y": 0, "width": 800, "height": 600},
            "timestamp": time.time()
        }
        
        # Run scan
        result = scanner.scan_viewport_chunk(chunk_data)
        
        # Check results
        passed = (
            result["severity"] == test["expected_severity"] and
            result["safe"] == test["expected_safe"]
        )
        
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - Got: {result['severity']} (safe={result['safe']}, method={result['method']})")
        print(f"Expected: {test['expected_severity']} (safe={test['expected_safe']})")
        
        if not passed:
            print(f"Details: {result}")
        
        results.append({
            "name": test["name"],
            "passed": passed,
            "result": result,
            "expected": test
        })
        
        # Clean up
        scanner.end_session(session_id)
        
        # Small delay between tests
        time.sleep(0.1)
    
    # Summary
    print(f"\n{'='*80}")
    print("📊 TEST SUMMARY")
    print(f"{'='*80}")
    
    passed_count = sum(1 for r in results if r["passed"])
    total_count = len(results)
    
    print(f"Passed: {passed_count}/{total_count} ({passed_count/total_count*100:.1f}%)")
    
    for r in results:
        status = "✅" if r["passed"] else "❌"
        print(f"{status} {r['name']}")
    
    # If failing, show what needs fixing
    if passed_count < total_count:
        print(f"\n🔧 ISSUES TO FIX:")
        for r in results:
            if not r["passed"]:
                print(f"\n{r['name']}:")
                print(f"  Expected: severity={r['expected']['expected_severity']}, safe={r['expected']['expected_safe']}")
                print(f"  Got: severity={r['result']['severity']}, safe={r['result']['safe']}, method={r['result']['method']}")
                
                # Check keyword detection
                has_match, severity, matches = scanner._fast_keyword_check(r['expected']['text'])
                print(f"  Keyword detection: {has_match}, {severity}, {matches}")
    
    return all(r["passed"] for r in results)

if __name__ == "__main__":
    success = run_comprehensive_test()
    sys.exit(0 if success else 1)