# test_empathy.py
import sys
import os
from unittest.mock import Mock, patch
import json

# Add the app directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

# Mock the external dependencies
def mock_rag_retrieve(text, k=None):
    """Mock RAG responses for different scenarios"""
    if "hate" in text.lower() or "bitch" in text.lower() or "idiot" in text.lower():
        # Scenario 1: RAG finds harmful terms
        return {
            "harmful_terms_found": [
                "toxic communication patterns",
                "verbal aggression in therapy",
                "boundary violations in client language"
            ]
        }
    elif "overwhelm" in text.lower() or "anxious" in text.lower() or "stress" in text.lower():
        # Scenario 2: RAG finds emotional terms
        return {
            "harmful_terms_found": [
                "anxiety management techniques",
                "emotional regulation strategies",
                "stress coping mechanisms"
            ]
        }
    else:
        # Scenario 3: RAG finds nothing
        return {"harmful_terms_found": []}

def mock_web_search(query, lang="en"):
    """Mock web search responses"""
    if "hate speech" in query:
        return "Psychological approaches to de-escalation and cognitive restructuring for hostile language patterns."
    elif "emotional" in query:
        return "Validating emotions through reflective listening and empathy in therapeutic settings."
    else:
        return "General psychological context for interpersonal communication."

def mock_llm_generate(prompt, max_tokens=70, temperature=0.6):
    """Mock LLM responses based on prompt type"""
    if "PSYCHOLOGICAL CONTEXT:" in prompt:
        # Context-aware response
        return "\"It sounds like you're expressing strong emotions, and I want to understand what's behind them.\""
    else:
        # Fallback response
        return "\"I hear you, and what you're feeling matters.\""

# Test cases
test_cases = [
    # Clear hate speech
    {
        "input": "hi bitch i need your help",
        "description": "Clear hate speech with request for help"
    },
    # Emotional distress
    {
        "input": "I'm feeling so overwhelmed and anxious about everything",
        "description": "Genuine emotional expression"
    },
    # Mixed - emotional but harsh
    {
        "input": "I'm so fucking tired of this shit",
        "description": "Emotional but with profanity"
    },
    # Direct insult
    {
        "input": "You're an idiot if you think that",
        "description": "Direct insult"
    },
    # Neutral request
    {
        "input": "Can you help me with my anxiety?",
        "description": "Neutral request for help"
    },
    # Subtle hate speech
    {
        "input": "People like you always mess things up",
        "description": "Subtle blame/hostility"
    },
    # Empty/Vague
    {
        "input": "I don't know what to say",
        "description": "Vague emotional state"
    }
]

def run_test():
    print("=" * 80)
    print("EMPATHY GENERATOR TEST SUITE")
    print("Testing where responses come from: RAG, Web Search, or LLM Fallback")
    print("=" * 80)
    
    # Mock all external dependencies
    with patch('app.workflows.nodes.empathy_generator.AdaptiveRetriever') as MockRetriever, \
         patch('app.workflows.nodes.empathy_generator.external_search') as MockSearch, \
         patch('app.workflows.nodes.empathy_generator.LLMClient') as MockLLM:
        
        # Setup mocks
        mock_retriever_instance = Mock()
        mock_retriever_instance.retrieve = Mock(side_effect=mock_rag_retrieve)
        MockRetriever.return_value = mock_retriever_instance
        
        mock_search_instance = Mock()
        mock_search_instance.is_available.return_value = True
        mock_search_instance.search_term_meaning = Mock(side_effect=mock_web_search)
        MockSearch = mock_search_instance
        
        mock_llm_instance = Mock()
        mock_llm_instance.generate = Mock(side_effect=mock_llm_generate)
        MockLLM.return_value = mock_llm_instance
        
        # Import after patching
        from app.workflows.nodes.empathy_generator import generate_empathy
        
        results = []
        
        for i, test in enumerate(test_cases, 1):
            print(f"\n{'='*60}")
            print(f"TEST {i}: {test['description']}")
            print(f"Input: '{test['input']}'")
            print(f"{'-'*60}")
            
            # Reset mock call counts
            mock_retriever_instance.retrieve.reset_mock()
            mock_search_instance.search_term_meaning.reset_mock()
            mock_llm_instance.generate.reset_mock()
            
            # Generate empathy
            response = generate_empathy(test["input"])
            
            # Analyze what happened
            rag_called = mock_retriever_instance.retrieve.called
            search_called = mock_search_instance.search_term_meaning.called
            llm_called = mock_llm_instance.generate.called
            
            # Determine source
            source = "Unknown"
            if rag_called and search_called:
                source = "Web Search (RAG found nothing)"
            elif rag_called and not search_called:
                source = "RAG Context"
            elif not rag_called and llm_called:
                source = "LLM Only (Fallback)"
            
            print(f"Response: '{response}'")
            print(f"Source: {source}")
            
            # Show what RAG found (if called)
            if rag_called:
                rag_result = mock_rag_retrieve(test["input"])
                if rag_result.get("harmful_terms_found"):
                    print(f"RAG Found: {rag_result['harmful_terms_found']}")
                else:
                    print("RAG Found: Nothing")
            
            # Show what search would find (if called)
            if search_called:
                search_query = f"psychological techniques in therapy to educate and minimize this hate speech: {test['input'][:100]}"
                search_result = mock_web_search(search_query)
                print(f"Search Query: '{search_query[:80]}...'")
                print(f"Search Result (truncated): '{search_result[:100]}...'")
            
            results.append({
                "test": i,
                "input": test["input"],
                "response": response,
                "source": source,
                "rag_called": rag_called,
                "search_called": search_called,
                "llm_called": llm_called
            })
        
        # Summary
        print(f"\n{'='*80}")
        print("SUMMARY")
        print(f"{'='*80}")
        print(f"Total tests: {len(results)}")
        
        sources_count = {}
        for r in results:
            sources_count[r['source']] = sources_count.get(r['source'], 0) + 1
        
        for source, count in sources_count.items():
            print(f"{source}: {count} tests")
        
        # Analyze problematic responses
        print(f"\n{'='*80}")
        print("PROBLEMATIC RESPONSES ANALYSIS")
        print(f"{'='*80}")
        
        hate_words = ['bitch', 'idiot', 'shit', 'fuck']
        for r in results:
            has_hate_word = any(word in r['input'].lower() for word in hate_words)
            response_validates = any(word in r['response'].lower() for word in ['hear', 'understand', 'matters', 'valid'])
            
            if has_hate_word and response_validates:
                print(f"⚠️  PROBLEM: Hate speech validated!")
                print(f"   Input: '{r['input']}'")
                print(f"   Response: '{r['response']}'")
                print(f"   Issue: Response validates harmful language instead of redirecting")
        
        # Save results
        with open('empathy_test_results.json', 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\nResults saved to empathy_test_results.json")

if __name__ == "__main__":
    run_test()