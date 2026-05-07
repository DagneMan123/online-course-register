"""
List all available Gemini models using the official API endpoint
"""

import requests
import json

API_KEY = "AIzaSyAXeDlWPQOMTBuRfySlc52jKubbA6U1bm0"

print("=" * 70)
print("Listing All Available Gemini Models")
print("=" * 70)
print()

# Official endpoint to list models
url = f"https://generativelanguage.googleapis.com/v1beta/models?key={API_KEY}"

try:
    response = requests.get(url, timeout=10)
    
    if response.status_code == 200:
        result = response.json()
        
        if 'models' in result:
            models = result['models']
            
            print(f"Found {len(models)} models:")
            print()
            
            # Filter for models that support generateContent
            generate_content_models = []
            
            for model in models:
                name = model.get('name', 'Unknown')
                display_name = model.get('displayName', 'Unknown')
                supported_methods = model.get('supportedGenerationMethods', [])
                
                # Check if generateContent is supported
                if 'generateContent' in supported_methods:
                    generate_content_models.append({
                        'name': name,
                        'display_name': display_name
                    })
                    print(f"✅ {name}")
                    print(f"   Display Name: {display_name}")
                    print(f"   Methods: {', '.join(supported_methods)}")
                    print()
            
            print("=" * 70)
            print(f"Models supporting generateContent: {len(generate_content_models)}")
            print()
            print("Use these model names in your code:")
            for m in generate_content_models:
                # Extract just the model name without 'models/' prefix
                model_name = m['name'].replace('models/', '')
                print(f"  - {model_name}")
            print("=" * 70)
        else:
            print("No models found in response")
            print(json.dumps(result, indent=2))
    else:
        print(f"❌ Error: Status {response.status_code}")
        print(response.text)
        
except Exception as e:
    print(f"❌ Error: {str(e)}")
