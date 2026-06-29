# test_groq.py
import os
from groq import Groq

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

response = client.chat.completions.create(
    model="openai/gpt-oss-20b",
    messages=[{"role": "user", "content": "Reply with just: KEY OK"}],
)

print(response.choices[0].message.content)
print(f"\nModel : {response.model}")
print(f"Tokens: {response.usage.total_tokens}")