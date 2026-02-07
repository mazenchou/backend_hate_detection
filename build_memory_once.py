# build_memory_once.py
print("🔨 BUILDING LONG-TERM MEMORY (ONE TIME)")
print("="*60)

import sys
import os
sys.path.append(os.path.abspath('.'))

from app.rag.memory_manager import MemoryManager
import json

# 1. First, check your data
json_path = "data/rag/harm_lexicon.json"
if not os.path.exists(json_path):
    print(f"❌ JSON file not found: {json_path}")
    exit()

with open(json_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

print(f"📊 Data stats:")
print(f"  Total entries: {len(data)}")
print(f"  Languages: {set(item.get('language', 'unknown') for item in data)}")
print(f"  Sample terms: {[item['term'] for item in data[:3]]}")

# 2. Build memory
print("\n🔨 Building memory...")
num_terms = MemoryManager.create_memory_from_json(
    json_path=json_path,
    persist_dir="./memory_db"
)

print(f"\n✅ DONE! Memory built with {num_terms} terms")
print(f"📁 Saved to: ./memory_db/")
print("\nNext: Run 'python test_existing_memory.py' to test it")