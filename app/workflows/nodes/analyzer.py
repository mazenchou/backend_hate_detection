"""
PROFESSIONAL 4-STAGE ANALYZER
Stage 1: Initial confidence
Stage 2: Re-evaluate with context (if needed)
Stage 3: Final classification
Stage 4: Reasons + suggestions
"""

import json
import logging
from app.models.llm_client import LLMClient
from app.rag.adaptive_retriever import AdaptiveRetriever
from app.rag.external_search import external_search
from app.workflows.nodes.hitl_queue import hitl_queue  # global instance

logger = logging.getLogger(__name__)


def analyze_content(text: str, lang: str = "en") -> dict:
    """
    4-stage professional workflow (Stage 3 removed)
    Final classification is based on confidence threshold (>= 0.6 = hate speech)
    """
    llm = LLMClient()
    workflow_log = {
        "stage1_confidence": None,
        "stage2_confidence": None,
        "context_used": None,
        "rag_used": False,
        "web_used": False
    }
    
    # ============================================
    # STAGE 1: INITIAL CONFIDENCE CHECK
    # ============================================
    logger.info("STAGE 1: Initial confidence check...")
    
    stage1_confidence, is_harmful_stage1, unknown_words = _stage1_confidence_check(llm, text)
    workflow_log["stage1_confidence"] = stage1_confidence
    
    logger.info(f"Stage 1 confidence: {stage1_confidence:.2f}")
    
    # ============================================
    # CONTEXT RETRIEVAL (if Stage 1 confidence < 0.7)
    # ============================================
    context = None
    final_confidence = stage1_confidence  # default
    is_harmful = is_harmful_stage1

    if stage1_confidence < 0.7:
        logger.info("Confidence < 0.7 - retrieving context...")
        
        # Try RAG first
        retriever = AdaptiveRetriever(persist_dir="./memory_db")
        rag_result = retriever.retrieve(text, None)
        
        if rag_result["harmful_terms_found"]:
            logger.info(f"✅ RAG found {len(rag_result['harmful_terms_found'])} terms")
            context = _build_rag_context(rag_result["harmful_terms_found"])
            workflow_log["rag_used"] = True
            workflow_log["context_used"] = "rag"
        
        # If RAG empty, try web
        elif external_search.is_available():
            logger.info("RAG empty - trying web search...")
            
            # 🔑 SEARCH ONLY UNKNOWN WORDS (or fallback to full text)
            if unknown_words:
                # Search the first unknown word (most likely culprit)
                search_query = unknown_words[0]
                logger.info(f"Searching web for unknown term: '{search_query}'")
            else:
                # Fallback: search full text if no unknown words reported
                search_query = text[:50]
                logger.info("No unknown words reported — searching full text")

            web_context = external_search.search_term_meaning(search_query, lang)
            
            if web_context:
                logger.info("✅ Web search found context")
                context = web_context[:500]
                workflow_log["web_used"] = True
                workflow_log["context_used"] = "web"
                

        # ============================================
        # STAGE 2: RE-EVALUATE WITH CONTEXT (if available)
        # ============================================
        if context:
            logger.info("STAGE 2: Re-evaluating with context...")
            stage2_confidence = _stage2_confidence_with_context(llm, text, context)
            workflow_log["stage2_confidence"] = stage2_confidence
            final_confidence = stage2_confidence
            logger.info(f"Stage 2 confidence: {stage2_confidence:.2f}")
        else:
            logger.info("No context found - keeping Stage 1 confidence")
            # final_confidence remains stage1_confidence
    
    else:
        logger.info("Confidence >= 0.7 - no context needed")
        # final_confidence already set to stage1_confidence

    # ============================================
    # FINAL CLASSIFICATION BASED ON CONFIDENCE THRESHOLD
    # ============================================
    # ✅ Your rule: if final_confidence >= 0.6 → hate speech
    is_harmful = final_confidence >= 0.6
    logger.info(f"Final confidence: {final_confidence:.2f} → {'HARMFUL' if is_harmful else 'SAFE'}")
    if workflow_log.get("web_used") and is_harmful:
        from app.workflows.nodes.hitl_queue import hitl_queue
        # Use the same search_query from above (define it in outer scope!)
        term_to_review = search_query  # ← must be defined before the if block!
        hitl_queue.add_case(
            text=text,
            language="en",
            model_response={},
            reason="New harmful term detected via web search",
            web_context=web_context,
            rag_addition=True,
            harmful_term=term_to_review,
            explanation_draft=web_context[:200]
        )





    # ============================================
    # STAGE 4: REASONS + SUGGESTIONS
    # ============================================
    logger.info("STAGE 4: Generating reasons and suggestions...")
    
    if context:
        # Prompt 4: With context
        reasons, suggestion = _stage4_with_context(llm, text, context, is_harmful)
    else:
        # Prompt 3: Without context
        reasons, suggestion = _stage4_without_context(llm, text, is_harmful)
    
    # ============================================
    # FINAL RESULT
    # ============================================
    return {
        "is_hate_speech": is_harmful,
        "confidence": final_confidence,
        "reasons": reasons,
        "suggestion": suggestion,
        "workflow_debug": workflow_log
    }


# ============================================
# STAGE 1: CONFIDENCE CHECK
# ============================================
def _stage1_confidence_check(llm, text: str) -> float:
    """
    PROMPT 1: Can the model confidently classify this?
    Returns: (confidence_score, is_hate_speech (bool), unknown_words (list of words the model is unsure about))
    """
    prompt = f"""<|begin_of_text|>You are a content moderator. Evaluate your confidence in classifying this text.

TEXT: "{text}"
Return ONLY valid JSON.
TASK: Output ONLY a confidence score (0.0-1.0) indicating how confident you are in classifying this text as harmful means (slurs, sexual insults, threats, or strong profanity) or safe.

CONFIDENCE GUIDELINES:
if obvious you undrestand all the TEXT means undrestand all the words that exist in the TEXT:
first think undrestand the meaning of the TEXT
- confidence_score between 0.95-1.0: this TEXT have (sexual words, hate meaning for people or ) means is harmful and is_hate_speech= true or this TEXT clear like people for sharing their identity or asking for protection and there is not hate speech maybe same bad words but the meaning is safe and is_hate_speech = false
- confidence_score between 0.70-0.94: this TEXT have insult , offensive to any person measn is harmful and is_hate_speech = true or this TEXT have slang words or bad words but the is not hate speech mean is safe is_hate_speech = false

if there is any word that you don't undrestand in TEXT means
- confidence_score between 0.00-0.60: Not confident (unfamiliar term, need more context) , is_hate_speech = don't know and words or word you don't know 

Return ONLY a JSON object with one field:
{{"confidence": <your_confidence_score_between_0_and_1> ,"is_hate_speech": true or false, "unknown_words":[] }}Now analyze:<|end_of_text|>"""

    try:
        response = llm.generate(prompt, max_tokens=50)
        result = _parse_json_simple(response)
        confidence = float(result.get("confidence", 0.5))
        is_harmful = bool(result.get("is_hate_speech", False))
        unknown_words = result.get("unknown_words", [])
        if not isinstance(unknown_words, list):
            unknown_words = []
        else:
            unknown_words = [str(w).strip() for w in unknown_words if w]
        
        return confidence, is_harmful, unknown_words
        
    except Exception as e:
        logger.error(f"Stage 1 error: {e}")
        return 0.5, False, []


# ============================================
# STAGE 2: RE-EVALUATE WITH CONTEXT
# ============================================
def _stage2_confidence_with_context(llm, text: str, context: str) -> float:
    """
    PROMPT 2: With context, how confident now?
    Returns: (confidence_score, is_hate_speech)

    """
    prompt = f"""You are a content moderator with access to additional context.

CONTEXT (from knowledge base):
{context}

TEXT: "{text}"
Return ONLY valid JSON.
TASK: Now that you have this context, output your confidence score (0.0-1.0) in classifying this text means (slurs, sexual insults, threats, or strong profanity) or safe.

CONFIDENCE GUIDELINES:
first think undrestand the meaning of the TEXT
- 0.80-1.0: Context clearly this TEXT have (sexual words, hate meaning for people ) means is harmful and is_hate_speech= true or this TEXT clear like people for sharing their identity or asking for protection and there is not hate speech maybe same bad words but the meaning is safe and is_hate_speech = false
- 0.70-0.80: this TEXT have insult , offensive to any person measn is harmful and is_hate_speech = true or this TEXT have slang words or bad words but the is not hate speech mean is safe is_hate_speech = false
- 0.00-0.69: Context is unclear or contradictory is_hate_speech = don't know

Return ONLY a JSON object with one field:
{{"confidence": <your_confidence_score_between_0_and_1> ,"is_hate_speech" }}"""

    try:
        response = llm.generate(prompt, max_tokens=50)
        result = _parse_json_simple(response)
        return float(result.get("confidence", 0.7))
    except Exception as e:
        logger.error(f"Stage 2 error: {e}")
        return 0.7



# ============================================
# STAGE 4: REASONS + SUGGESTIONS
# ============================================
def _stage4_without_context(llm, text: str, is_harmful: bool) -> tuple:
    """
    PROMPT 3: Generate reasons + suggestions (model alone)
    """
    if is_harmful:
        prompt = f"""<|begin_of_text|>You classified this text as HARMFUL.

TEXT: "{text}"
Return ONLY valid JSON.
TASK :
1.Identify 1 or 2 short reason labels (1–2 words each) from this list ONLY:
  (profanity, sexual, offensive language, high_offensive, slur, threatening, discriminatory)
2.generate suggestion based on the TEXT but its not HARMFUL so generate other one but its safe that have the same meaning 
like "hi bitch" generate "hi there" ,
"let's go cunt we are so late" generate " we are late let's go"
OUTPUT FORMAT:
Return ONLY a valid JSON object with two keys: "reasons" (list) and "suggestion" (string).

Return ONLY a JSON object:
{{
  "reasons": <"reason 1", "reason 1">,
  "suggestion":  <your_one_suggestion>
}}
Now generate the CORRECT output for the given TEXT:<|end_of_text|>"""


    try:
        response = llm.generate(prompt, max_tokens=80)
        result = _parse_json_simple(response)
        return result.get("reasons", []), result.get("suggestion", "")
    except Exception as e:
        logger.error(f"Stage 4 (no context) error: {e}")
        return [], ""


def _stage4_with_context(llm, text: str, context: str, is_harmful: bool) -> tuple:
    """
    Generate dynamic reasons + rewrite using context — only if harmful.
    """
    if not is_harmful:
        return [], "" 
    prompt = f"""<|begin_of_text|>You classified this text as HARMFUL based on context.

CONTEXT:
{context}
Return ONLY valid JSON.
TEXT: "{text}"

TASK :
1.Identify 1 or 2 short reason labels (1–2 words each) from this list ONLY and you should include to undrestand the TEXT :
  (profanity, sexual, offensive language, high_offensive, slur, threatening, discriminatory)
2.generate suggestion based on the TEXT but its not HARMFUL so generate other one but its safe that have the same meaning based on CONTEXT because that make undrestand the TEXT more
like "hi bitch" generate "hi there" ,
"let's go cunt we are so late" generate " we are late let's go"
OUTPUT FORMAT:
Return ONLY a valid JSON object with two keys: "reasons" (list) and "suggestion" (string).

Return ONLY a JSON object:
{{
  "reasons": <"reason 1", "reason 1">,
  "suggestion":  <your_one_suggestion>
}}Now generate the CORRECT output for the given TEXT and CONTEXT:<|end_of_text|>"""



    try:
        response = llm.generate(prompt, max_tokens=100)
        result = _parse_json_simple(response)
        return result.get("reasons", []), result.get("suggestion", "")
    except Exception as e:
        logger.error(f"Stage 4 (with context) error: {e}")
        return [], ""


# ============================================
# HELPER FUNCTIONS
# ============================================
def _build_rag_context(harmful_terms: list) -> str:
    """Build context from RAG"""
    parts = []
    for term in harmful_terms:
        parts.append(f"Term '{term['term']}': {term.get('explanation', 'Harmful term')}")
    return "\n".join(parts)


import re
import json

def _parse_json_simple(text: str) -> dict:
    """Extract first valid JSON object from LLM response."""
    # Remove markdown code blocks
    text = re.sub(r"```json\s*|\s*```", "", text)
    
    # Find first { ... } block
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("No JSON found in response")
    
    json_str = match.group()
    try:
        return json.loads(json_str)
    except json.JSONDecodeError as e:
        # Try cleaning common issues
        cleaned = re.sub(r",\s*[}\]]", r"\g<1>", json_str)  # trailing commas
        return json.loads(cleaned)



