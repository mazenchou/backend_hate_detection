# test_groq.py
from app.models.llm_client import LLMClient

client = LLMClient()
response = client.generate("Explain why fast inference is critical for reasoning models")
print(response)