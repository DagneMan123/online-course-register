"""
Simple test to check if Gemini API works
Run: python test_api_simple.py
"""

import google.generativeai as genai

# Your API key
API_KEY = "AIzaSyAXeDlWPQOMTBuRfySlc52jKubbA6U1bm0"

print("Testing Gemini API...")
print("=" * 60)

try:
    # Configure API
    genai.configure(api_key=API_KEY)
    print("✅ API configured")
    
    # List available models
    print("\n📋 Available models:")
    for model in genai.list_models():
        if 'generateContent' in model.supported_generation_methods:
            print(f"   - {model.name}")
    
    # Try to generate content
    print("\n🧪 Testing content generation...")
    model = genai.GenerativeModel('gemini-pro')
    response = model.generate_content("Say 'Hello World'")
    
    print(f"✅ Response: {response.text}")
    print("\n" + "=" * 60)
    print("✅ API is working correctly!")
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    print("\nPossible issues:")
    print("1. Invalid API key")
    print("2. API not enabled in Google Cloud Console")
    print("3. Network connectivity issues")
    print("4. Quota exceeded")
