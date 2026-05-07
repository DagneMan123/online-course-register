#!/usr/bin/env python
"""
Test script to verify Gemini API is working
Run: python test_gemini_api.py
"""

import os
import sys

# Add the project directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'EduFlow.settings')
import django
django.setup()

from django.conf import settings

def test_gemini_api():
    """Test if Gemini API is configured and working"""
    
    print("=" * 60)
    print("GEMINI API TEST")
    print("=" * 60)
    
    # Check 1: API Key Configuration
    print("\n1. Checking API Key Configuration...")
    api_key = getattr(settings, 'GEMINI_API_KEY', None)
    
    if not api_key:
        print("   ❌ GEMINI_API_KEY not found in settings")
        return False
    
    if api_key.strip() == '':
        print("   ❌ GEMINI_API_KEY is empty")
        return False
    
    print(f"   ✅ API Key found: {api_key[:10]}...{api_key[-5:]}")
    
    # Check 2: Library Installation
    print("\n2. Checking google-generativeai library...")
    try:
        import google.generativeai as genai
        print(f"   ✅ Library installed: {genai.__version__ if hasattr(genai, '__version__') else 'version unknown'}")
    except ImportError as e:
        print(f"   ❌ Library not installed: {e}")
        print("   Run: pip install google-generativeai")
        return False
    
    # Check 3: API Connection
    print("\n3. Testing API Connection...")
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        test_prompt = "Say 'Hello, API is working!' in exactly those words."
        response = model.generate_content(test_prompt)
        
        if response and hasattr(response, 'text'):
            print(f"   ✅ API Response: {response.text.strip()}")
        else:
            print("   ❌ Invalid response from API")
            return False
            
    except Exception as e:
        print(f"   ❌ API Error: {str(e)}")
        return False
    
    # Check 4: Quiz Generation Test
    print("\n4. Testing Quiz Generation...")
    try:
        test_content = """
        Python is a high-level programming language. 
        It uses indentation for code blocks instead of curly braces.
        Python supports multiple programming paradigms including object-oriented and functional programming.
        The language was created by Guido van Rossum and first released in 1991.
        """
        
        quiz_prompt = f"""Create 2 multiple choice questions about Python based on this text:
{test_content}

Return ONLY a JSON array in this exact format:
[
  {{"question": "What is Python?", "choices": ["A", "B", "C", "D"], "correct_answer": "A", "explanation": "..."}}
]"""
        
        response = model.generate_content(quiz_prompt)
        
        if response and hasattr(response, 'text'):
            response_text = response.text.strip()
            print(f"   ✅ Quiz Response Length: {len(response_text)} characters")
            print(f"   Preview: {response_text[:150]}...")
            
            # Try to parse as JSON
            import json
            if response_text.startswith('```'):
                response_text = response_text.split('```')[1]
                if response_text.startswith('json'):
                    response_text = response_text[4:].strip()
            
            try:
                data = json.loads(response_text)
                print(f"   ✅ Valid JSON with {len(data)} questions")
            except json.JSONDecodeError as e:
                print(f"   ⚠️  JSON Parse Warning: {e}")
        else:
            print("   ❌ No response from quiz generation")
            return False
            
    except Exception as e:
        print(f"   ❌ Quiz Generation Error: {str(e)}")
        return False
    
    print("\n" + "=" * 60)
    print("✅ ALL TESTS PASSED - Gemini API is working correctly!")
    print("=" * 60)
    return True

if __name__ == '__main__':
    success = test_gemini_api()
    sys.exit(0 if success else 1)
