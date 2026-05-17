import os
import sys
from pathlib import Path

# Load env file from project directory
base_dir = Path(__file__).resolve().parent
env_path = base_dir / ".env"
gemini_key = None

if env_path.exists():
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, val = line.split("=", 1)
            if key.strip() == "GEMINI_API_KEY":
                gemini_key = val.strip().strip("'\"")

if not gemini_key:
    print("❌ Error: GEMINI_API_KEY not found in your .env file!")
    sys.exit(1)

print(f"🔑 Loaded GEMINI_API_KEY: {gemini_key[:8]}...{gemini_key[-4:] if len(gemini_key) > 4 else ''}")

try:
    import openai
    print("✅ The 'openai' python package is successfully installed.")
except ImportError:
    print("❌ Error: 'openai' package is not installed! Please run: pip install openai")
    sys.exit(1)

print("\n🚀 Testing Gemini API Connection (gemini-1.5-flash)...")
try:
    client = openai.OpenAI(
        api_key=gemini_key,
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
    )
    response = client.chat.completions.create(
        model="gemini-1.5-flash",
        messages=[{"role": "user", "content": "Hello! Say: 'API connection is successful!'"}]
    )
    print("\n🎉 SUCCESS! Gemini API replied:")
    print("-" * 40)
    print(response.choices[0].message.content)
    print("-" * 40)
except Exception as e:
    print("\n❌ API Call Failed!")
    print("Error details:")
    print(e)
