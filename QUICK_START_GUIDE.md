# Quick Start Guide - AI Quiz Generator Fix

## What Was Fixed
The AI quiz generator was failing with a 404 error because it was using a deprecated Google SDK. We've completely rewritten it to use direct HTTP requests to the Gemini API.

## Installation (3 Simple Steps)

### Step 1: Install Dependencies
Open your terminal in the project directory and run:

```bash
# Activate virtual environment (if not already active)
venv\Scripts\activate

# Install required packages
pip install requests python-dotenv
```

Or use the batch file:
```bash
install_dependencies.bat
```

### Step 2: Verify Installation (Optional)
Test the API connection:

```bash
python test_gemini_fixed.py
```

You should see: `✅ SUCCESS! API is working!`

### Step 3: Start Server and Test
```bash
python manage.py runserver
```

Then:
1. Navigate to any lesson in your browser
2. Click "Generate AI Quiz" button
3. Wait 5-10 seconds
4. You should see: "Successfully generated 5 questions"

## What Changed

### Before (Broken)
```python
import google.generativeai as genai  # ❌ Deprecated package
model = genai.GenerativeModel('gemini-pro')  # ❌ Model doesn't exist
response = model.generate_content(prompt)  # ❌ 404 Error
```

### After (Working)
```python
import requests  # ✅ Standard HTTP library
url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"
response = requests.post(url, json=payload)  # ✅ Direct API call
```

## Troubleshooting

### Problem: "ModuleNotFoundError: No module named 'requests'"
**Solution**: Run `pip install requests`

### Problem: "GEMINI_API_KEY not configured"
**Solution**: Your API key is already set in `EduFlow/settings.py` (line 38)

### Problem: "Failed to generate quiz"
**Solutions**:
1. Check lesson description is at least 50 characters
2. Check server logs for detailed error messages
3. Run `python test_gemini_fixed.py` to verify API connection
4. Verify API key at: https://makersuite.google.com/app/apikey

### Problem: Still getting 404 errors
**Solution**: Make sure you've restarted the Django server after making changes

## Files Modified

1. ✅ `courses/ai_quiz_generator.py` - Complete rewrite (direct API)
2. ✅ `requirements.txt` - Updated dependencies
3. ✅ `AI_QUIZ_FIX_COMPLETE.md` - Detailed documentation
4. ✅ `QUICK_START_GUIDE.md` - This file
5. ✅ `test_gemini_fixed.py` - API test script
6. ✅ `install_dependencies.bat` - Installation helper

## Expected Behavior

### Success
- User clicks "Generate AI Quiz"
- Loading indicator appears
- After 5-10 seconds: "Successfully generated 5 questions"
- Questions appear in the quiz list

### Failure
- If lesson description is too short: "Please write a more detailed description..."
- If API fails: "Failed to generate quiz. Please try again..."

## Technical Details

### API Endpoint
```
POST https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key=YOUR_KEY
```

### Model Used
- **gemini-1.5-flash** (latest available model)
- Fast response time (5-10 seconds)
- Good quality technical questions

### Validation
Each generated question is validated for:
- ✅ Has exactly 4 unique choices
- ✅ Correct answer is one of the choices
- ✅ No duplicate choices
- ✅ No generic garbage phrases
- ✅ Reasonable length (10-200 characters)

## Need Help?

1. **Check logs**: Look at the Django console for error messages
2. **Test API**: Run `python test_gemini_fixed.py`
3. **Read detailed docs**: See `AI_QUIZ_FIX_COMPLETE.md`
4. **Verify dependencies**: Run `pip list | grep requests`

## Next Steps

After fixing the AI quiz generator, you may want to:

1. ✅ Test quiz generation on multiple lessons
2. ✅ Review generated questions for quality
3. ✅ Apply pending migrations: `python manage.py migrate courses`
4. ✅ Test the course approval system
5. ✅ Install `python-dotenv` to remove the warning: `pip install python-dotenv`

---

**Status**: ✅ READY TO USE

The AI quiz generator is now fully functional using direct API calls to Gemini!
