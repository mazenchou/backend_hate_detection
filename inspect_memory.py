# inspect_memory.py how the memory locate it 
print("🔍 INSPECTING MEMORY CONTENT")
print("="*60)

import pickle
import os
import json

if not os.path.exists("./memory_db"):
    print("❌ No memory found!")
    exit()

# Load the vectorizer
vectorizer_path = "./memory_db/vectorizer.pkl"
if os.path.exists(vectorizer_path):
    with open(vectorizer_path, 'rb') as f:
        vectorizer = pickle.load(f)
    print(f"✅ Vectorizer loaded")
    print(f"   Vocabulary size: {len(vectorizer.get_feature_names_out())}")
else:
    print("⚠️ No vectorizer found")

# Load the memory data
memory_path = "./memory_db/memory.pkl"
if os.path.exists(memory_path):
    with open(memory_path, 'rb') as f:
        memory_data = pickle.load(f)
    
    print(f"\n📊 Memory content:")
    print(f"  Total terms: {len(memory_data['terms'])}")
    print(f"  Unique terms: {len(set(memory_data['terms']))}")
    
    # Check for duplicates
    from collections import Counter
    term_counts = Counter(memory_data['terms'])
    duplicates = {term: count for term, count in term_counts.items() if count > 1}
    
    if duplicates:
        print(f"  ⚠️  Duplicates found: {len(duplicates)}")
        for term, count in list(duplicates.items())[:5]:  # Show first 5
            print(f"    '{term}' appears {count} times")
    else:
        print(f"  ✅ No duplicates")
    
    # Show first 10 terms
    print(f"\n  First 10 terms:")
    for i, term in enumerate(memory_data['terms'][:10], 1):
        metadata = memory_data['metadata'][i-1] if i-1 < len(memory_data['metadata']) else {}
        lang = metadata.get('language', 'unknown')
        print(f"    {i}. '{term}' ({lang})")
    
    # Count by language
    if memory_data['metadata']:
        lang_counts = {}
        for metadata in memory_data['metadata']:
            lang = metadata.get('language', 'unknown')
            lang_counts[lang] = lang_counts.get(lang, 0) + 1
        
        print(f"\n  Terms by language:")
        for lang, count in lang_counts.items():
            print(f"    {lang}: {count}")

# Check your original JSON
json_path = "data/rag/harm_lexicon.json"
if os.path.exists(json_path):
    with open(json_path, 'r', encoding='utf-8') as f:
        json_data = json.load(f)
    
    print(f"\n📄 Original JSON has: {len(json_data)} entries")
    print(f"  Sample: {[item['term'] for item in json_data[:3]]}")