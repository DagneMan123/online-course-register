"""
Check which Gemini models are currently available
"""

import requests
import json

API_KEY = "AIzaSyAXeDlWPQOMTBuRfySlc52jKubbA6U1bm0"

print("=" * 70)
print("Checking Available Gemini Models")
print("=" * 70)
print()

# List of model names to try
model_variations = [
    # Flash models
    "gemini-1.5-flash-latest",
    "gemini-1.5-flash",
    "gemini-1.5-flash-001",
    "gemini-1.5-flash-002",
    "models/gemini-1.5-flash-latest",
    "models/gemini-1.5-flash",
    
    # Pro models
    "gemini-1.5-pro-latest",
    "gemini-1.5-pro",
    "gemini-1.5-pro-001",
    "gemini-1.5-pro-002",
    "models/gemini-1.5-pro-latest",
    "models/gemini-1.5-pro",
    
    # Older models
    "gemini-pro",
    "models/gemini-pro",
    
    # Experimental
    "gemini-2.0-flash-exp",
    "models/gemini-2.0-flash-exp",
]

working_models = []

for model_name in model_variations:
    # Build URL
    if model_name.startswith("models/"):
        url = f"https://generativelanguage.googleapis.com/v1beta/{model_name}:generateContent?key={API_KEY}"
    else:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={API_KEY}"
    
    # Simple test payload
    payload = {
        "contents": [{
            "parts": [{
                "text": "Say hello"
            }]
        }]
    }
    
    try:
        response = requests.post(url, json=payload, timeout=10)
        
        if response.status_code == 200:
            print(f"✅ WORKING: {model_name}")
            working_models.append(model_name)
        elif response.status_code == 404:
            print(f"❌ 404: {model_name}")
        else:
            print(f"⚠️  Status {response.status_code}: {model_name}")
            # Print first 100 chars of error
            error_text = response.text[:100]
            print(f"   Error: {error_text}")
    except Exception as e:
        print(f"❌ ERROR: {model_name} - {str(e)}")

print()
print("=" * 70)
print(f"Found {len(working_models)} working models:")
for model in working_models:
    print(f"  - {model}")
print("=" * 70)
