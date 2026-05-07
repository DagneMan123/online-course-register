# Quiz Generation Fix - "AI generation failed" Error

## Problem
Quiz generation fails with error: "AI generation failed. Please ensure your lesson description contains specific technical concepts and try again."

## Root Cause
The `google-generativeai` library is not installed, or there's an issue with the API connection.

## Solution

### Step 1: Install Required Library

Run this command in your terminal:

```bash
pip install google-generativeai
```

Or install all requirements:

```bash
pip install -r requirements.txt
```

### Step 2: Verify API Key

Your `.env` file already has the API key configured:
```
GEMINI_API_KEY=AIzaSyAXeDlWPQOMTBuRfySlc52jKubbA6U1bm0
```

### Step 3: Restart Django Server

After installing the library, restart your Django development server:

```bash
# Stop the server (Ctrl+C)
# Then start it again:
python manage.py runserver
```

### Step 4: Test the Fix

Run the test script to verify everything works:

```bash
python test_gemini_api.py
```

Expected output:
```
============================================================
GEMINI API TEST
============================================================

1. Checking API Key Configuration...
   ✅ API Key found: AIzaSyAXeD...1bm0

2. Checking google-generativeai library...
   ✅ Library installed: version 0.x.x

3. Testing API Connection...
   ✅ API Response: Hello, API is working!

4. Testing Quiz Generation...
   ✅ Quiz Response Length: 500 characters
   ✅ Valid JSON with 2 questions

============================================================
✅ ALL TESTS PASSED - Gemini API is working correctly!
============================================================
```

### Step 5: Try Quiz Generation Again

1. Go to your course lesson
2. Click "Generate AI Quiz"
3. It should now work!

## What Was Fixed

### 1. **Enhanced Error Logging**
The AI quiz generator now provides detailed logs:
- API request status
- Response parsing details
- Validation errors
- Full exception stack traces

### 2. **Better Error Messages**
Instead of generic "AI generation failed", you'll now see specific errors like:
- "Google Generative AI library not installed. Run: pip install google-generativeai"
- "GEMINI_API_KEY not configured in settings"
- "Failed to parse JSON response: ..."

### 3. **Created Test Script**
`test_gemini_api.py` - Comprehensive test to verify:
- API key configuration
- Library installation
- API connectivity
- Quiz generation capability

### 4. **Created Requirements File**
`requirements.txt` - Lists all dependencies including:
- Django
- Pillow (for images)
- google-generativeai (for AI quiz generation)
- PyPDF2 and pdfplumber (for PDF processing)

## Verification

After following the steps above, you should be able to:

1. ✅ Generate quizzes from lesson descriptions
2. ✅ See detailed error messages if something fails
3. ✅ Run the test script successfully
4. ✅ View logs in Django console

## Common Issues

### "ModuleNotFoundError: No module named 'google.generativeai'"
**Solution:** Run `pip install google-generativeai`

### "Invalid API Key"
**Solution:** 
1. Get a new key from https://makersuite.google.com/app/apikey
2. Update `.env` file
3. Restart Django server

### "Quota exceeded"
**Solution:** Wait for quota reset or upgrade your API plan

## Files Modified

1. ✅ `courses/ai_quiz_generator.py` - Enhanced logging
2. ✅ `requirements.txt` - Created with dependencies
3. ✅ `test_gemini_api.py` - Created test script
4. ✅ `QUIZ_GENERATION_TROUBLESHOOTING.md` - Detailed guide

## Next Steps

1. Install the library: `pip install google-generativeai`
2. Restart Django server
3. Run test: `python test_gemini_api.py`
4. Try generating a quiz

If you still have issues, check `QUIZ_GENERATION_TROUBLESHOOTING.md` for detailed troubleshooting steps.
