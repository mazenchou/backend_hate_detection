# app/services/language_service.py
import re
from langdetect import detect

def detect_language(text: str) -> str:
    """
    Unified language detection for the entire system.
    Returns standardized codes: 'ar_TN', 'fr', 'en', 'ar', 'unknown'
    """
    text_lower = text.lower()
    
    # === TUNISIAN ARABIC DETECTION ===
    # Latin-script slang (numbers for Arabic letters)
    tunisian_latin = [
        '9a7ba', 'miboun', '7abibi', '7bib', '9a7', '7ba',
        '3lech', '3andek', '3andi', '3la', '5ir', '5o', '5dem'
    ]
    
    # Phrase-based slang
    tunisian_phrases = [
        "yekhreb", "yekhreb daro", "el-wafed", "wafed",
        "7chouma", "bledna", "darou", "zlema", "barra"
    ]
    
    # Check Latin slang
    if any(slang in text_lower for slang in tunisian_latin):
        return "ar_TN"
    
    # Check phrase slang
    if any(phrase in text_lower for phrase in tunisian_phrases):
        return "ar_TN"
    
    # Check Arabic script
    arabic_pattern = r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]'
    if re.search(arabic_pattern, text):
        return "ar_TN"
    
    # === OTHER LANGUAGES ===
    french_keywords = ["les", "des", "pour", "avec", "dans", "sont", "nous"]
    english_keywords = ["the", "and", "for", "with", "are", "our", "they"]
    
    if any(kw in text_lower for kw in french_keywords):
        return "fr"
    
    if any(kw in text_lower for kw in english_keywords):
        return "en"
    
    # Fallback to langdetect
    try:
        lang = detect(text)
        if lang in ["ar", "fr", "en"]:
            return "ar" if lang == "ar" else lang
    except:
        pass
    
    return "unknown"