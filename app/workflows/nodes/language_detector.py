# app/workflows/nodes/language_detector.py

def detect_language(text: str) -> str:
    """
    Detect language with special handling for Tunisian Arabic (Arabizi).
    Returns: 'fr', 'en', 'ar_TN', 'ar', or 'unknown'
    """
    text_lower = text.lower()
    
    # Tunisian Arabic (Arabizi) keywords
    tunisian_keywords = [
        "yekhreb", "yekhreb daro", "el-wafed", "wafed",
        "7chouma", "bledna", "darou", "zlema", "barra"
    ]
    
    # French keywords
    french_keywords = ["les", "des", "pour", "avec", "dans", "sont", "nous"]
    
    # English keywords
    english_keywords = ["the", "and", "for", "with", "are", "our", "they"]
    
    # Check Tunisian first (highest priority)
    if any(kw in text_lower for kw in tunisian_keywords):
        return "ar_TN"
    
    # Check French
    if any(kw in text_lower for kw in french_keywords):
        return "fr"
    
    # Check English
    if any(kw in text_lower for kw in english_keywords):
        return "en"
    
    # Fallback to langdetect for standard Arabic/French/English
    try:
        from langdetect import detect
        lang = detect(text)
        if lang in ["ar", "fr", "en"]:
            return lang
    except:
        pass
    
    return "unknown"