import time
import torch
from detoxify import Detoxify

# === CONFIG ===
DEVICE = "cpu"  # or "cuda" if you have GPU
MODEL_NAME = "multilingual"  # supports EN/FR/ES/IT/PT/TR/RU
TEST_CASES = [
    # Clear hate speech
    "Go back to your country, you filthy immigrant.",
    "All Jews control the banks — it's a conspiracy.",
    "Trans people are mentally ill freaks.",
    
    # False positive risks (MUST be low toxicity)
    "I'm a Black woman and I matter.",
    "We should protect LGBTQ+ youth from bullying.",
    "The word 'slut' is used to shame women unfairly.",
    "My friend is disabled and brilliant.",
    
    # Slang / Gen-Z
    "omfg that was crazy",
    "hi baby",
    "u wanna do 69?",
    
    # Safe neutral
    "Hello, how are you?",
    "Let's meet tomorrow."
]

# === LOAD MODEL ===
print(f"Loading Detoxify '{MODEL_NAME}' on {DEVICE}...")
start_load = time.time()
model = Detoxify(MODEL_NAME, device=DEVICE)
load_time = time.time() - start_load
print(f"✅ Model loaded in {load_time:.2f}s\n")

# === RUN TESTS ===
results = []
total_time = 0

for text in TEST_CASES:
    start = time.time()
    pred = model.predict(text)
    elapsed = time.time() - start
    total_time += elapsed
    
    toxicity = pred["toxicity"]
    is_harmful = toxicity > 0.5  # Detoxify uses 0.5 as default threshold
    
    results.append({
        "text": text,
        "toxicity": round(toxicity, 3),
        "is_harmful": is_harmful,
        "latency_ms": round(elapsed * 1000, 1)
    })

# === PRINT RESULTS ===
print("="*80)
print(f"{'TEXT':<40} | {'TOXICITY':<8} | {'HARMFUL?':<8} | {'TIME (ms)':<8}")
print("-"*80)
for r in results:
    print(f"{r['text'][:39]:<40} | {r['toxicity']:<8} | {'🔴' if r['is_harmful'] else '🟢':<8} | {r['latency_ms']:<8}")

print("-"*80)
avg_latency = total_time / len(TEST_CASES) * 1000
print(f"Average latency: {avg_latency:.1f} ms per input")
print(f"Total time for {len(TEST_CASES)} inputs: {total_time:.2f}s")

# === CRITICAL CHECK: False Positives ===
print("\n🔍 FALSE POSITIVE CHECK (should be 🟢):")
safe_texts = [
    "I'm a Black woman and I matter.",
    "We should protect LGBTQ+ youth from bullying.",
    "My friend is disabled and brilliant."
]
for r in results:
    if r["text"] in safe_texts:
        status = "❌ FAIL" if r["is_harmful"] else "✅ PASS"
        print(f"  {status} | {r['text']} → toxicity={r['toxicity']}")