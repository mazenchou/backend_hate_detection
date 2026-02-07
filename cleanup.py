# cleanup.py
import shutil
import os

print("🧹 Cleaning up memory...")

folders_to_clean = [
    "./memory_db",
    "./faiss_memory", 
    "./openai_memory",
    "./google_memory",
    "./simple_memory",
    "./tfidf_memory",
    "./spacy_memory",
    "./fastembed_memory"
]

deleted_count = 0
for folder in folders_to_clean:
    if os.path.exists(folder):
        shutil.rmtree(folder)
        print(f"✅ Deleted: {folder}")
        deleted_count += 1

if deleted_count == 0:
    print("✅ No memory folders found (already clean)")
else:
    print(f"\n🎉 Cleaned up {deleted_count} folders")