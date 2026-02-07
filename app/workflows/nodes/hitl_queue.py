"""
Human-in-the-loop queue for review cases with RAG ingestion workflow.
"""

import json
import os
from typing import Dict, List, Optional
from datetime import datetime
import uuid

class HITLQueue:
    """
    File-based queue for human review with RAG knowledge base integration.
    """
    
    def __init__(self, queue_file: str = "./data/hitl_queue.json"):
        self.queue_file = queue_file
        os.makedirs(os.path.dirname(queue_file), exist_ok=True)
        
        # Load existing queue
        if os.path.exists(queue_file):
            with open(queue_file, 'r', encoding='utf-8') as f:
                self.queue = json.load(f)
        else:
            self.queue = []
    
    def add_case(
        self,
        text: str,
        language: str,
        model_response: Dict,
        reason: str,
        web_context: Optional[str] = None,
        rag_addition: bool = False,
        harmful_term: Optional[str] = None,
        explanation_draft: Optional[str] = None  # ✅ NEW: Draft explanation from web search
    ) -> str:
        """
        Add case to review queue.
        
        Args:
            rag_addition: If True, this case is for verifying harmful term for RAG ingestion
            harmful_term: The specific term to potentially add to RAG knowledge base
            explanation_draft: Auto-generated explanation from web search (human will refine)
        
        Returns:
            Case ID
        """
        case_id = str(uuid.uuid4())
        
        case = {
            "id": case_id,
            "text": text,
            "language": language,
            "model_response": model_response,
            "web_context": web_context,
            "flagged_reason": reason,
            "rag_addition": rag_addition,
            "harmful_term": harmful_term,
            "explanation_draft": explanation_draft,  # ✅ STORE DRAFT FOR HUMAN REVIEW
            "created_at": datetime.now().isoformat(),
            "reviewed": False,
            "human_feedback": None,
            "rag_added": False,
            "rag_explanation": None  # Final human-approved explanation
        }
        
        self.queue.append(case)
        self._save()
        
        # Console feedback
        if rag_addition and harmful_term:
            print(f"🚨 RAG VERIFICATION CASE: {case_id}")
            print(f"   Term: '{harmful_term}' needs verification for RAG addition")
            if explanation_draft:
                preview = explanation_draft[:70] + "..." if len(explanation_draft) > 70 else explanation_draft
                print(f"   Draft explanation: \"{preview}\"")
        else:
            print(f"🚨 REVIEW CASE: {case_id}")
        
        print(f"   Reason: {reason}")
        print(f"   Text: '{text[:60]}{'...' if len(text) > 60 else ''}'")
        
        return case_id
    
    def get_pending_cases(self, limit: int = 10) -> List[Dict]:
        """Get cases needing review"""
        pending = [c for c in self.queue if not c["reviewed"]]
        return pending[:limit]
    
    def get_pending_rag_cases(self) -> List[Dict]:
        """Get ONLY cases flagged for RAG addition awaiting human verification"""
        return [
            c for c in self.queue 
            if not c["reviewed"] and c["rag_addition"] and c["harmful_term"]
        ]
    
    def get_case(self, case_id: str) -> Optional[Dict]:
        """Get a specific case by ID"""
        for case in self.queue:
            if case["id"] == case_id:
                return case
        return None
    
    def submit_review(
        self,
        case_id: str,
        human_decision: str,  # "approve_harmful", "reject_harmful", "approve_benign"
        explanation: str,
        rag_explanation: Optional[str] = None
    ) -> bool:
        """
        Submit human feedback for a case.
        
        For RAG cases:
        - human_decision="approve_harmful" → term added to knowledge base
        - rag_explanation → human-refined explanation (required for RAG approval)
        
        Returns:
            True if successful, False if case not found
        """
        for case in self.queue:
            if case["id"] == case_id:
                case["reviewed"] = True
                case["human_feedback"] = {
                    "decision": human_decision,
                    "explanation": explanation,
                    "reviewed_at": datetime.now().isoformat()
                }
                
                # Handle RAG addition approval
                if case["rag_addition"] and human_decision == "approve_harmful":
                    if not rag_explanation:
                        print("⚠️  Warning: RAG approval without refined explanation. Using draft.")
                        rag_explanation = case.get("explanation_draft", explanation)
                    
                    case["rag_added"] = True
                    case["rag_explanation"] = rag_explanation
                    
                    # Log RAG addition
                    print(f"\n✅ RAG APPROVED: Term '{case['harmful_term']}' added to knowledge base")
                    print(f"   Explanation: {rag_explanation}")
                    print(f"   Case ID: {case_id}\n")
                
                self._save()
                print(f"✅ Review submitted for case {case_id}")
                return True
        
        print(f"❌ Case {case_id} not found")
        return False
    
    def add_to_rag_knowledge(self, case: Dict) -> bool:
        """
        Add verified harmful term to RAG knowledge base.
        Integrates with AdaptiveRetriever for permanent storage.
        """
        if not case.get("rag_added") or not case.get("harmful_term") or not case.get("rag_explanation"):
            return False
        
        try:
            from app.rag.adaptive_retriever import AdaptiveRetriever
            
            retriever = AdaptiveRetriever(persist_dir="./memory_db")
            retriever.add_term(
                term=case["harmful_term"],
                explanation=case["rag_explanation"],
                language=case["language"],
                category="profanity"  # Could be enhanced to detect category from context
            )
            
            print(f"📚 RAG INGESTION SUCCESS: '{case['harmful_term']}' permanently stored")
            return True
            
        except Exception as e:
            print(f"❌ RAG ingestion failed: {e}")
            return False
    
    def _save(self):
        """Save queue to disk"""
        with open(self.queue_file, 'w', encoding='utf-8') as f:
            json.dump(self.queue, f, ensure_ascii=False, indent=2)
    
    def get_stats(self) -> Dict:
        """Get queue statistics"""
        total = len(self.queue)
        reviewed = sum(1 for c in self.queue if c["reviewed"])
        pending = total - reviewed
        rag_pending = sum(1 for c in self.queue if c.get("rag_addition") and not c["reviewed"])
        rag_approved = sum(1 for c in self.queue if c.get("rag_added"))
        
        return {
            "total_cases": total,
            "reviewed": reviewed,
            "pending": pending,
            "rag_pending": rag_pending,
            "rag_approved": rag_approved,
            "review_rate": round((reviewed / total * 100), 1) if total > 0 else 0
        }


# Global instance for easy import
hitl_queue = HITLQueue()