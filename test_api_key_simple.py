"""
Simple test to check if API key works at all
"""

import requests

API_KEY = "AIzaSyAXeDlWPQOMTBuRfySlc52jKubbA6U1bm0"

print("Testing API key...")
print(f"Key: {API_KEY[:10]}...{API_KEY[-5:]}")
print()

# Try to list models
url = f"https://generativelanguage.googleapis.com/v1beta/models?key={API_KEY}"

try:
    response = requests.get(url, timeout=10)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        print("✅ API key is valid!")
        result = response.json()
        
        if 'models' in result:
            print(f"\nFound {len(result['models'])} models")
            
            # Show first 3 models
            for i, model in enumerate(result['models'][:3]):
                name = model.get('name', 'Unknown')
                print(f"  {i+1}. {name}")
        else:
            print("No models in response")
    else:
        print(f"❌ Error: {response.status_code}")
        print(response.text[:200])
        
except Exception as e:
    print(f"❌ Error: {e}")
