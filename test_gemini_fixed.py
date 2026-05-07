"""
Test script to verify Gemini API is working with direct HTTP requests
"""

import requests
import json

# Your API key
API_KEY = "AIzaSyAXeDlWPQOMTBuRfySlc52jKubbA6U1bm0"

# Test with the new model
MODEL = "gemini-1.5-flash"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={API_KEY}"

print("=" * 60)
print("Testing Gemini API with Direct HTTP Requests")
print("=" * 60)
print(f"Model: {MODEL}")
print(f"URL: {URL[:80]}...")
print()

# Simple test payload
payload = {
    "contents": [{
        "parts": [{
            "text": "Say 'Hello, the API is working!' in a friendly way."
        }]
    }],
    "generationConfig": {
        "temperature": 0.4,
        "maxOutputTokens": 100
    }
}

print("Sending request...")
try:
    response = requests.post(URL, json=payload, timeout=10)
    
    print(f"Status Code: {response.status_code}")
    print()
    
    if response.status_code == 200:
        result = response.json()
        
        if 'candidates' in result and len(result['candidates']) > 0:
            text = result['candidates'][0]['content']['parts'][0]['text']
            print("✅ SUCCESS! API is working!")
            print()
            print("Response from Gemini:")
            print("-" * 60)
            print(text)
            print("-" * 60)
        else:
            print("❌ ERROR: No candidates in response")
            print(json.dumps(result, indent=2))
    else:
        print(f"❌ ERROR: API returned status {response.status_code}")
        print()
        print("Response:")
        print(response.text)
        
except requests.exceptions.RequestException as e:
    print(f"❌ ERROR: Request failed")
    print(f"Error: {e}")

print()
print("=" * 60)
print("Test Complete")
print("=" * 60)
