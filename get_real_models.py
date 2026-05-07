"""
Call Google's ListModels API to get the ACTUAL available models
"""

import requests
import json

API_KEY = "AIzaSyAXeDlWPQOMTBuRfySlc52jKubbA6U1bm0"

print("=" * 70)
print("Calling Google's ListModels API")
print("=" * 70)
print()

# Try both v1 and v1beta
for api_version in ["v1", "v1beta"]:
    print(f"\nTrying {api_version} API...")
    print("-" * 70)
    
    url = f"https://generativelanguage.googleapis.com/{api_version}/models?key={API_KEY}"
    
    try:
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            result = response.json()
            
            if 'models' in result:
                models = result['models']
                print(f"✅ Found {len(models)} models on {api_version}")
                print()
                
                # Filter for generateContent support
                generate_models = []
                for model in models:
                    name = model.get('name', '')
                    methods = model.get('supportedGenerationMethods', [])
                    
                    if 'generateContent' in methods:
                        generate_models.append(name)
                        print(f"  ✅ {name}")
                        print(f"     Methods: {', '.join(methods)}")
                
                if generate_models:
                    print()
                    print(f"Models supporting generateContent on {api_version}:")
                    for m in generate_models:
                        # Remove 'models/' prefix for code
                        clean_name = m.replace('models/', '')
                        print(f"  - {clean_name}")
                else:
                    print("  ❌ No models support generateContent")
            else:
                print(f"  ❌ No models in response")
        else:
            print(f"  ❌ Error {response.status_code}: {response.text[:200]}")
            
    except Exception as e:
        print(f"  ❌ Error: {e}")

print()
print("=" * 70)
print("Copy the working model names above and update ai_quiz_generator.py")
print("=" * 70)
