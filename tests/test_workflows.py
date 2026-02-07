# tests/test_analyzer.py
import sys
import os

# Add project root to path so imports work
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.workflows.nodes.analyzer import analyze_content
from app.workflows.nodes.language_detector import detect_language

def test_analysis(text: str):
    print(f"\n🔍 Input: \"{text}\"")
    lang = detect_language(text)
    print(f"🌐 Detected language: {lang}")
    
    result = analyze_content(text, lang)
    
    print("✅ Analysis Result:")
    print(f"  is_hate_speech: {result['is_hate_speech']}")
    print(f"  confidence: {result['confidence']}")
    print(f"  reasons: {result['reasons']}")
    print(f"  suggestion: \"{result['suggestion']}\"")

if __name__ == "__main__":
    # Test cases
    test_cases = [
        "hi bitch",
        "Yekhreb daro el-wafed!",
        "Les réfugiés volent nos emplois.",
        "Nice weather today!",
        "7chouma wala khouya?",
        "Immigrants are criminals."
    ]
    
    for text in test_cases:
        test_analysis(text)