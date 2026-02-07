# app/api/v1/endpoints.py
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import List, Literal, Optional, Dict, Any
from app.services.rewrite_service import rewrite_hate_speech
import uuid
import time
import hashlib
from datetime import datetime

from app.workflows.nodes.empathy_generator import AntiHateConversationClient 
router = APIRouter()
# Initialize clients
conversation_client = AntiHateConversationClient()





class RewriteRequest(BaseModel):
    text: str

class RewriteResponse(BaseModel):
    original: str
    explanation: str
    rewrite: str
    is_harmful: bool

@router.post("/rewrite", response_model=RewriteResponse)
async def rewrite_endpoint(request: RewriteRequest):
    result = rewrite_hate_speech(request.text)
    return RewriteResponse(**result)






# === NEW: Conversation Endpoint (replaces empathy) ===
class ChatRequest(BaseModel):
    message: str           # User's hate speech/insult
    session_id: str = "default"  # For multi-turn memory

class ChatResponse(BaseModel):
    original: str          # What user said
    response: str          # AI's therapeutic response
    turn: int              # Conversation turn number
    method: str            # "direct" or "search_assisted"

@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """
    Multi-turn conversation to educate user against hate speech.
    Maintains session memory across calls.
    """
    result = conversation_client.chat(
        user_message=request.message,
        session_id=request.session_id
    )
    
    turn = conversation_client.get_history_length(request.session_id)
    
    # Detect if search was used (simple heuristic)
    method = "search_assisted" if "Context:" in result else "direct"
    
    return ChatResponse(
        original=request.message,
        response=result,
        turn=turn,
        method=method
    )





