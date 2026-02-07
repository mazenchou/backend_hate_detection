# test_fixed_backend.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.workflows.nodes.content_scanner import ContentScanner
import time
import re

def test_html_detection():
    """Specifically test HTML detection."""
    scanner = ContentScanner()
    
    print("🧪 Testing HTML Detection")
    print("="*60)
    
    # Monkey-patch to access the method
    test_cases = [
        ("Check <script>alert('xss')</script> this", True),
        ("Normal text without HTML", False),
        ("Text with <b>bold</b> tags", True),
        ("Text with &lt; escaped tags", True),
        ("|||POST|||Text with <div>html</div>", True),
        ("|||POST|||Clean text here", False),
        ("Text with > greater than but no < less than", False),
        ("<single tag>", True),
        ("Self-closing <br/> tag", True),
    ]
    
    all_passed = True
    
    for text, should_detect in test_cases:
        # Create a new scanner to test the method
        scanner = ContentScanner()
        has_html = scanner._contains_html(text)
        
        passed = (has_html == should_detect)
        
        if passed:
            print(f"✅ '{text[:30]}...' → HTML: {has_html} (expected: {should_detect})")
        else:
            print(f"❌ '{text[:30]}...' → HTML: {has_html} (expected: {should_detect})")
            all_passed = False
    
    return all_passed

def test_complete_validation():
    """Test the complete validation flow."""
    scanner = ContentScanner()
    
    print("\n🧪 Testing Complete Validation")
    print("="*60)
    
    session_id = "test_val_" + str(int(time.time()))
    scanner.start_session(
        session_id=session_id,
        url="https://test.com",
        device_info={"memory_gb": 8, "connection_type": "4g"}
    )
    
    test_cases = [
        {
            "name": "Valid chunk",
            "data": {
                "session_id": session_id,
                "text": "|||POST|||Valid content more than twenty characters long",
                "viewport_bounds": {"x": 100, "y": 200, "width": 300, "height": 400},
                "timestamp": time.time()
            },
            "should_pass": True
        },
        {
            "name": "HTML in content",
            "data": {
                "session_id": session_id,
                "text": "|||POST|||Check <script>alert('xss')</script> attack",
                "viewport_bounds": {"x": 100, "y": 200, "width": 300, "height": 400},
                "timestamp": time.time()
            },
            "should_pass": False,
            "expected_error": "Text contains HTML"
        },
        {
            "name": "Invalid bounds (negative width)",
            "data": {
                "session_id": session_id,
                "text": "|||POST|||Valid content here",
                "viewport_bounds": {"x": 0, "y": 0, "width": -100, "height": 400},
                "timestamp": time.time()
            },
            "should_pass": False,
            "expected_error": "Invalid viewport bounds"
        },
        {
            "name": "Old chunk",
            "data": {
                "session_id": session_id,
                "text": "|||POST|||This chunk is too old",
                "viewport_bounds": {"x": 0, "y": 0, "width": 300, "height": 400},
                "timestamp": time.time() - 5  # 5 seconds old
            },
            "should_pass": False,
            "expected_error": "Chunk too old"
        }
    ]
    
    all_passed = True
    
    for test in test_cases:
        print(f"\nTest: {test['name']}")
        
        is_valid, error_msg, viewport_chunk = scanner.validate_viewport_chunk(test['data'])
        
        passed = (is_valid == test['should_pass'])
        
        if passed:
            print(f"✅ PASS - Valid: {is_valid}, Error: {error_msg}")
            
            # Check error message if expected
            if 'expected_error' in test and not is_valid:
                if test['expected_error'].lower() in error_msg.lower():
                    print(f"   Correct error: {error_msg}")
                else:
                    print(f"   ⚠️ Wrong error format: {error_msg}")
                    all_passed = False
        else:
            print(f"❌ FAIL - Expected valid: {test['should_pass']}, Got: {is_valid}")
            print(f"   Error message: {error_msg}")
            all_passed = False
    
    return all_passed

if __name__ == "__main__":
    print("🚀 TESTING FIXED BACKEND VALIDATION")
    print("="*60)
    
    html_pass = test_html_detection()
    val_pass = test_complete_validation()
    
    print(f"\n{'='*60}")
    print("📊 FINAL RESULTS:")
    print(f"HTML Detection: {'✅ PASS' if html_pass else '❌ FAIL'}")
    print(f"Complete Validation: {'✅ PASS' if val_pass else '❌ FAIL'}")
    
    if html_pass and val_pass:
        print("\n🎉 BACKEND VALIDATION IS NOW FIXED!")
        print("Ready for Chrome extension integration.")
    else:
        print("\n⚠️ Need to fix remaining issues.")
        sys.exit(1)