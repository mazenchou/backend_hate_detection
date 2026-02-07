# app/services/rewrite_service.py
from app.workflows.nodes.analyzer import analyze_content

def rewrite_hate_speech(text: str, lang: str = "en") -> dict:
    analysis = analyze_content(text)  # 👈 PASS LANGUAGE TO ANALYZER
    
    return {
        "original": text,
        "explanation": "; ".join(analysis["reasons"]) if analysis["reasons"] else "This message appears respectful.",
        "rewrite": analysis["suggestion"],
        "is_harmful": analysis["is_hate_speech"]
    }