"""
Diagnostic view to test AI API
Access at: /courses/test-ai-api/
"""

from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


@require_http_methods(["GET"])
def test_ai_api(request):
    """Test if Gemini API is working"""
    
    results = {
        'api_key_configured': False,
        'library_installed': False,
        'api_connection': False,
        'models_available': [],
        'test_generation': False,
        'errors': []
    }
    
    # Check 1: API Key
    api_key = getattr(settings, 'GEMINI_API_KEY', None)
    if api_key and api_key.strip():
        results['api_key_configured'] = True
        results['api_key_preview'] = f"{api_key[:10]}...{api_key[-5:]}"
    else:
        results['errors'].append("GEMINI_API_KEY not configured")
        return JsonResponse(results, status=500)
    
    # Check 2: Library
    try:
        import google.generativeai as genai
        results['library_installed'] = True
        results['library_version'] = getattr(genai, '__version__', 'unknown')
    except ImportError as e:
        results['errors'].append(f"google-generativeai not installed: {e}")
        return JsonResponse(results, status=500)
    
    # Check 3: API Connection
    try:
        genai.configure(api_key=api_key)
        results['api_connection'] = True
        
        # List models
        try:
            models = []
            for model in genai.list_models():
                if 'generateContent' in model.supported_generation_methods:
                    models.append(model.name)
            results['models_available'] = models
        except Exception as e:
            results['errors'].append(f"Failed to list models: {e}")
        
        # Test generation
        try:
            model = genai.GenerativeModel('gemini-pro')
            response = model.generate_content("Say 'API Test Successful'")
            if response and hasattr(response, 'text'):
                results['test_generation'] = True
                results['test_response'] = response.text
        except Exception as e:
            results['errors'].append(f"Failed to generate content: {e}")
            
    except Exception as e:
        results['errors'].append(f"API connection failed: {e}")
        return JsonResponse(results, status=500)
    
    # Success
    if results['test_generation']:
        return JsonResponse(results, status=200)
    else:
        return JsonResponse(results, status=500)
