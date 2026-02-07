# test_speed.py
print("⚡ PERFORMANCE TEST - FAST SYSTEM")
print("="*50)

import time
from simple_fast_detector import FastHarmfulDetector

# Initialize
start = time.time()
detector = FastHarmfulDetector("data/rag/harm_lexicon.json")
init_time = (time.time() - start) * 1000
print(f"Initialization: {init_time:.2f}ms")

# Test cases
test_cases = [
    ("Single word", "bitch"),
    ("Short sentence", "You're a cunt!"),
    ("Arabic short", "هو ميبون"),
    ("Mixed", "YA 9a7ba ROH"),
    ("Clean", "Hello friend"),
    ("Multiple harmful", "bitch cunt asshole"),
]

print("\n" + "="*50)
print("PERFORMANCE RESULTS:")
print("="*50)

for name, text in test_cases:
    # Warm up
    detector.check(text)
    
    # Benchmark
    times = []
    for _ in range(1000):  # 1000 iterations for accuracy
        start = time.perf_counter()
        result = detector.check(text)
        times.append((time.perf_counter() - start) * 1000)
    
    avg_time = sum(times) / len(times)
    
    print(f"\n{name}: '{text}'")
    print(f"  Time: {avg_time:.3f}ms (avg over 1000 runs)")
    print(f"  Found: {len(result['harmful_terms'])} terms")
    print(f"  Rewrite: {result['should_rewrite']}")
    
    if avg_time > 1:
        print(f"  ⚠️  SLOW - should be < 1ms")
    else:
        print(f"  ✅ FAST - good!")

print("\n" + "="*50)
print("SUMMARY: Should see 0.05ms to 0.5ms per check!")
print("="*50)