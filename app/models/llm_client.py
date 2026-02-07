# app/models/llm_client.py
import os
from groq import Groq
from dotenv import load_dotenv

# Load .env file
load_dotenv()

class LLMClient:
    def __init__(self):
        self.client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        self.model = "llama-3.1-8b-instant"  # Fast, multilingual, free
    
    def generate(self, prompt: str, max_tokens: int = 200) -> str:
        """
        Generate text using Llama 3 on Groq.
        Prompt should be plain text (no special formatting needed).
        """
        completion = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=0.7,
            top_p=1,
            stream=False
        )
        return completion.choices[0].message.content.strip()