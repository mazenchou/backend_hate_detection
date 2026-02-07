# 'app\workflows\nodes\empathy_generator.py
import os
import json
import re
from groq import Groq
from dotenv import load_dotenv
from typing import List, Dict, Optional, Union
import logging

load_dotenv()
logger = logging.getLogger(__name__)


class AntiHateConversationClient:
    """
    Smart conversation: LLM decides what it doesn't understand,
    searches only those words, then responds.
    """
    
    def __init__(self):
        self.client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        self.model = "llama-3.1-8b-instant"
        self.conversations: Dict[str, List[Dict]] = {}
        
        self.analysis_prompt = """You are analyzing user messages for understanding.

USER MESSAGE: "{input}"

TASK:
1. Check if you FULLY understand ALL words, slang, abbreviations, and context
2. If you understand everything → respond with a brief therapeutic reflection (1-2 sentences)
3. If ANY word/confusion → respond ONLY with JSON: {{"unknown_words": ["word1", "word2"]}}

Rules:
- Be strict: internet slang, abbreviations, typos you can't parse = unknown
- JSON format must be exact, no other text
- If unsure, prefer JSON over guessing

RESPOND NOW:"""

        self.response_prompt = """You are a calm therapist having a conversation.

CONVERSATION HISTORY:
{history}

USER MESSAGE: "{input}"

WORD DEFINITIONS (if provided):
{context}

YOUR TASK:
Respond naturally in 1-2 short sentences:
1. Acknowledge their emotion (anger, hurt, frustration)
2. Gently note that harsh words can create distance
3. Invite them to share what happened

Be empathetic, not preachy. Sound human.

RESPOND:"""
    
    def _get_history(self, session_id: str) -> List[Dict]:
        if session_id not in self.conversations:
            self.conversations[session_id] = []
        return self.conversations[session_id]
    
    def _format_history(self, history: List[Dict]) -> str:
        """Format history for prompt."""
        if not history:
            return "No previous messages."
        lines = []
        for msg in history[-4:]:  # Last 4 messages
            role = "User" if msg["role"] == "user" else "Therapist"
            lines.append(f"{role}: {msg['content']}")
        return "\n".join(lines)
    
    def _parse_analysis(self, response: str) -> Union[str, List[str]]:
        """
        Parse LLM analysis. Returns:
        - str: direct response (understood everything)
        - list: unknown words to search
        """
        response = response.strip()
        
        # Check if JSON
        if response.startswith("{") and "unknown_words" in response:
            try:
                data = json.loads(response)
                words = data.get("unknown_words", [])
                return words if isinstance(words, list) else []
            except json.JSONDecodeError:
                # Fallback: extract with regex
                match = re.search(r'"unknown_words":\s*\[(.*?)\]', response)
                if match:
                    words = [w.strip().strip('"\'') for w in match.group(1).split(",")]
                    return [w for w in words if w]
        
        # It's a direct response
        return response
    
    def _search_words(self, words: List[str]) -> Dict[str, str]:
        """Search RAG then web for word meanings."""
        results = {}
        
        for word in words[:3]:  # Max 3 words
            meaning = None
            
            # Try RAG first
            try:
                from app.rag.adaptive_retriever import AdaptiveRetriever
                retriever = AdaptiveRetriever(persist_dir="./memory_db")
                rag_result = retriever.retrieve(word, None)
                harmful = rag_result.get("harmful_terms_found", [])
                if harmful:
                    meaning = f"{word}: {harmful[0]}"
            except Exception as e:
                logger.debug(f"RAG failed for '{word}': {e}")
            
            # Fallback to web
            if not meaning:
                try:
                    from app.rag.external_search import external_search
                    if hasattr(external_search, 'is_available') and external_search.is_available():
                        try:
                            web_result = external_search.search_term_meaning(f"slang {word} meaning")
                        except TypeError:
                            web_result = external_search.search(f"{word} slang meaning")
                        if web_result:
                            meaning = f"{word}: {web_result[:100]}"
                except Exception as e:
                    logger.debug(f"Web search failed for '{word}': {e}")
            
            if meaning:
                results[word] = meaning
        
        return results
    
    def chat(self, user_message: str, session_id: str = "default") -> str:
        """
        Smart flow: LLM analyzes → search if needed → generate response.
        """
        history = self._get_history(session_id)
        
        # ==========================================
        # STAGE 1: LLM analyzes understanding
        # ==========================================
        analysis_prompt = self.analysis_prompt.format(input=user_message)
        
        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": analysis_prompt}],
                max_tokens=100,
                temperature=0.3,  # Low for consistent JSON/parsing
                stream=False
            )
            analysis_result = completion.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"Analysis failed: {e}")
            analysis_result = f'{{"unknown_words": ["{user_message.split()[0]}"]}}'
        
        parsed = self._parse_analysis(analysis_result)
        
        # ==========================================
        # STAGE 2: Search if needed
        # ==========================================
        context_str = "None needed - understood all terms."
        
        if isinstance(parsed, list) and parsed:
            logger.info(f"LLM doesn't understand: {parsed}")
            word_defs = self._search_words(parsed)
            
            if word_defs:
                context_str = "\n".join([f"- {v}" for v in word_defs.values()])
                logger.info(f"Found definitions: {list(word_defs.keys())}")
            else:
                context_str = f"Searched but no definitions found for: {', '.join(parsed)}"
        
        # If LLM gave direct response and understood everything
        elif isinstance(parsed, str) and parsed:
            # Check if it's valid (not confusion)
            if not any(x in parsed.lower() for x in ["unknown", "confused", "don't understand", "not sure"]):
                history.append({"role": "user", "content": user_message})
                history.append({"role": "assistant", "content": parsed})
                
                # Trim history
                if len(history) > 6:
                    self.conversations[session_id] = history[-6:]
                
                return parsed
        
        # ==========================================
        # STAGE 3: Generate final response
        # ==========================================
        final_prompt = self.response_prompt.format(
            history=self._format_history(history),
            input=user_message,
            context=context_str
        )
        
        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": final_prompt}],
                max_tokens=80,
                temperature=0.6,
                stream=False
            )
            final_response = completion.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"Generation failed: {e}")
            final_response = "I hear you. Can you tell me more about what's going on?"
        
        # Store in history
        history.append({"role": "user", "content": user_message})
        history.append({"role": "assistant", "content": final_response})
        
        # Keep last 3 turns (6 messages)
        if len(history) > 6:
            self.conversations[session_id] = history[-6:]
        
        return final_response
    
    def reset_conversation(self, session_id: str = "default"):
        if session_id in self.conversations:
            del self.conversations[session_id]
    
    def get_history_length(self, session_id: str = "default") -> int:
        hist = self.conversations.get(session_id, [])
        return len(hist) // 2