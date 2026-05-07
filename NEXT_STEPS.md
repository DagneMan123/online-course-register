# Next Steps to Fix 404 Error

## What Happened
You're getting: **"API Error: All models failed. Last error: Model gemini-1.5-pro not found"**

This means Google has changed their model names or API structure again.

## Quick Fix (3 Steps)

### Step 1: Find Available Models
```bash
python list_gemini_models.py
```

This will show you which models are actually available for your API key.

**What to look for:**
```
✅ models/gemini-1.5-flash-latest
✅ models/gemini-1.5-pro-latest
```

### Step 2: Restart Server
```bash
python manage.py runserver
```

The code has been updated to try **14 different model/API combinations**, including:
- v1 API with various models
- v1beta API with various models
- Different model name formats

### Step 3: Test Quiz Generation
1. Navigate to any lesson
2. Click "Generate AI Quiz"
3. Check the server logs to see which model works

## What I Changed

### Updated `courses/ai_quiz_generator.py`

**Before:** Tried 5 models on v1beta API only
**After:** Tries 14 combinations across v1 and v1beta APIs

```python
api_configs = [
    # v1 API (newer)
    {"version": "v1", "model": "gemini-1.5-flash-latest"},
    {"version": "v1", "model": "gemini-1.5-flash"},
    {"version": "v1", "model": "gemini-1.5-flash-001"},
    {"version": "v1", "model": "gemini-1.5-flash-002"},
    {"version": "v1", "model": "gemini-1.5-pro-latest"},
    {"version": "v1", "model": "gemini-1.5-pro"},
    {"version": "v1", "model": "gemini-2.0-flash-exp"},
    
    # v1beta API (older)
    {"version": "v1beta", "model": "gemini-1.5-flash-latest"},
    {"version": "v1beta", "model": "gemini-1.5-flash"},
    {"version": "v1beta", "model": "gemini-1.5-pro-latest"},
    {"version": "v1beta", "model": "gemini-1.5-pro"},
    {"version": "v1beta", "model": "gemini-2.0-flash-exp"},
    
    # With models/ prefix
    {"version": "v1beta", "model": "models/gemini-1.5-flash-latest", "use_prefix": True},
    {"version": "v1beta", "model": "models/gemini-1.5-flash", "use_prefix": True},
]
```

## Diagnostic Tools Created

### 1. `list_gemini_models.py`
Lists all models available for your API key using Google's official API.

**Run:**
```bash
python list_gemini_models.py
```

**Output:**
```
✅ models/gemini-1.5-flash-latest
   Display Name: Gemini 1.5 Flash Latest
   Methods: generateContent, countTokens
```

### 2. `check_available_models.py`
Tests many model name variations to find which ones work.

**Run:**
```bash
python check_available_models.py
```

**Output:**
```
✅ WORKING: gemini-1.5-flash-latest
❌ 404: gemini-1.5-flash
✅ WORKING: gemini-2.0-flash-exp
```

## What to Expect

### If a Model Works
```
Server logs:
Trying v1 API with model: gemini-1.5-flash-latest
Received response: 1234 characters
✅ Successfully generated 3 questions using v1/gemini-1.5-flash-latest

Browser:
"Successfully generated 3 questions"
```

### If All Models Fail
```
Server logs:
Trying v1 API with model: gemini-1.5-flash-latest
Model gemini-1.5-flash-latest not found (404) on v1, trying next...
Trying v1 API with model: gemini-1.5-flash
Model gemini-1.5-flash not found (404) on v1, trying next...
...
All models failed. Last error: Model gemini-1.5-pro not found on v1beta

Browser:
"API Error: All models failed. Last error: Model gemini-1.5-pro not found on v1beta. Please run 'python list_gemini_models.py' to see available models."
```

## Possible Causes

### 1. Model Names Changed (Most Likely)
Google frequently changes model names. The diagnostic tools will find the current names.

### 2. API Version Changed
Google might have deprecated v1beta and moved to v1 (or vice versa). The code now tries both.

### 3. API Key Issues
- Not enabled for Gemini API
- Expired or invalid
- Regional restrictions

**Check:** https://makersuite.google.com/app/apikey

### 4. Regional Availability
Gemini might not be available in your region.

**Check:** Try with VPN to US/UK

## Troubleshooting

### Issue: list_gemini_models.py shows no models

**Solution:**
1. Check API key is valid
2. Enable "Generative Language API" at: https://console.cloud.google.com/apis/library/generativelanguage.googleapis.com
3. Wait 5 minutes after enabling
4. Try again

### Issue: list_gemini_models.py shows models, but quiz generation still fails

**Solution:**
1. Check server logs to see which models are being tried
2. Compare with models shown by list_gemini_models.py
3. If different, manually update the api_configs list in ai_quiz_generator.py

### Issue: "API key not valid" error

**Solution:**
1. Generate new API key at: https://makersuite.google.com/app/apikey
2. Update in `.env` file: `GEMINI_API_KEY=your_new_key`
3. Update in `settings.py` line 38 (temporary fallback)
4. Restart server

## Manual Override

If you know which model works, you can force it:

1. Open `courses/ai_quiz_generator.py`
2. Find line ~60 where `api_configs` is defined
3. Add your working model at the top:

```python
api_configs = [
    # Force this model first
    {"version": "v1", "model": "YOUR_WORKING_MODEL"},
    
    # Existing fallbacks...
]
```

## Success Indicators

You'll know it's working when you see:

**Server Logs:**
```
Using lesson description: 250 characters
Generating 3 questions based on content length
Trying v1 API with model: gemini-1.5-flash-latest
Received response: 1234 characters
Raw response preview: [{"question": "What is...
✅ Successfully generated 3 questions using v1/gemini-1.5-flash-latest
```

**Browser:**
```
Successfully generated 3 questions
```

**Database:**
- Quiz created
- 3 questions added
- Each question has 4 options
- Exactly 1 correct answer per question

## Files Modified

1. ✅ `courses/ai_quiz_generator.py` - Now tries 14 model/API combinations
2. ✅ `list_gemini_models.py` - Diagnostic tool to list available models
3. ✅ `check_available_models.py` - Tests many model variations
4. ✅ `TROUBLESHOOT_404_ERROR.md` - Detailed troubleshooting guide
5. ✅ `NEXT_STEPS.md` - This file

## Summary

**Problem:** All models returning 404
**Cause:** Google changed model names/API structure
**Solution:** Code now tries 14 combinations + diagnostic tools to find working models

**Action Required:**
1. Run: `python list_gemini_models.py`
2. Restart server: `python manage.py runserver`
3. Test quiz generation
4. Check server logs to see which model works

---

**Status:** Code updated to handle Google's frequent changes
**Next:** Run diagnostic tools to find current working models
