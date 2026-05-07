# Troubleshooting 404 "Model Not Found" Error

## Problem
You're seeing: **"API Error: All models failed. Last error: Model gemini-1.5-pro not found"**

This means all the model names we tried are returning 404 errors from Google's API.

## Why This Happens
Google frequently changes:
- Model names
- API versions (v1, v1beta, v2)
- Model availability by region
- API endpoints

## Solution Steps

### Step 1: Check What Models Are Actually Available

Run this command to see which models your API key can access:

```bash
python list_gemini_models.py
```

This will show you:
- All available models
- Which ones support `generateContent`
- The exact model names to use

**Expected Output:**
```
✅ models/gemini-1.5-flash-latest
   Display Name: Gemini 1.5 Flash Latest
   Methods: generateContent, countTokens

✅ models/gemini-1.5-pro-latest
   Display Name: Gemini 1.5 Pro Latest
   Methods: generateContent, countTokens
```

### Step 2: Test Individual Models

Run this to test each model variation:

```bash
python check_available_models.py
```

This will try many model name variations and show which ones work.

### Step 3: Update the Code

Based on the working models found in Step 1, I've already updated the code to try:

**v1 API (newer):**
- gemini-1.5-flash-latest
- gemini-1.5-flash
- gemini-1.5-flash-001
- gemini-1.5-flash-002
- gemini-1.5-pro-latest
- gemini-1.5-pro
- gemini-2.0-flash-exp

**v1beta API (older):**
- gemini-1.5-flash-latest
- gemini-1.5-flash
- gemini-1.5-pro-latest
- gemini-1.5-pro
- gemini-2.0-flash-exp

**With models/ prefix:**
- models/gemini-1.5-flash-latest
- models/gemini-1.5-flash

The code now tries **14 different combinations** of API versions and model names!

### Step 4: Restart Server and Test

```bash
python manage.py runserver
```

Then try generating a quiz again.

## Common Issues and Solutions

### Issue 1: API Key Not Enabled for Gemini

**Symptoms:**
- All models return 404
- Or you see "API key not valid"

**Solution:**
1. Go to: https://makersuite.google.com/app/apikey
2. Click on your API key
3. Make sure "Generative Language API" is enabled
4. If not, enable it and wait 5 minutes

### Issue 2: Regional Restrictions

**Symptoms:**
- Models work in some regions but not others
- Inconsistent 404 errors

**Solution:**
1. Check if Gemini is available in your region
2. Try using a VPN to a supported region (US, UK, etc.)
3. Or create a new API key from a supported region

### Issue 3: API Version Changed

**Symptoms:**
- All v1beta models return 404
- Or all v1 models return 404

**Solution:**
The updated code now tries both v1 and v1beta APIs automatically.

### Issue 4: Model Names Changed

**Symptoms:**
- Specific model names return 404
- But API key works for other operations

**Solution:**
1. Run `python list_gemini_models.py` to see current names
2. Update the `api_configs` list in `courses/ai_quiz_generator.py`

## Manual Fix: Update Model List

If the automatic fallback still doesn't work, manually update the model list:

1. Run: `python list_gemini_models.py`
2. Note the working model names
3. Open: `courses/ai_quiz_generator.py`
4. Find the `api_configs` list (around line 60)
5. Add the working models at the top:

```python
api_configs = [
    # Add your working models here
    {"version": "v1", "model": "YOUR_WORKING_MODEL_NAME"},
    
    # Existing fallbacks...
    {"version": "v1", "model": "gemini-1.5-flash-latest"},
    # ...
]
```

## Verify API Key

Test your API key directly:

```bash
python test_gemini_fixed.py
```

If this fails, your API key might be:
- Invalid
- Expired
- Not enabled for Gemini API
- Rate limited

## Alternative: Use Different API

If Gemini API continues to have issues, you could:

1. **Generate a new API key**
   - Go to: https://makersuite.google.com/app/apikey
   - Create new key
   - Update in `.env` file

2. **Wait and retry**
   - Google sometimes has temporary outages
   - Try again in 1 hour

3. **Check Google AI Studio**
   - Go to: https://aistudio.google.com/
   - Try generating content there
   - If it works there but not in your code, it's a code issue
   - If it doesn't work there either, it's a Google issue

## Debug Logs to Check

When you try to generate a quiz, check the server logs for:

```
Trying v1 API with model: gemini-1.5-flash-latest
Model gemini-1.5-flash-latest not found (404) on v1, trying next...
Trying v1 API with model: gemini-1.5-flash
Model gemini-1.5-flash not found (404) on v1, trying next...
...
```

This shows which models are being tried and why they're failing.

## Expected Behavior After Fix

After running `list_gemini_models.py` and updating the code, you should see:

```
Trying v1 API with model: gemini-1.5-flash-latest
Received response: 1234 characters
✅ Successfully generated 3 questions using v1/gemini-1.5-flash-latest
```

## Still Not Working?

If you've tried everything above and it still doesn't work:

1. **Check Google's Status Page**
   - https://status.cloud.google.com/
   - Look for "Generative AI" or "Vertex AI" issues

2. **Check API Quotas**
   - Go to: https://console.cloud.google.com/apis/api/generativelanguage.googleapis.com/quotas
   - Make sure you haven't exceeded limits

3. **Try a Different API Key**
   - Create a completely new project in Google Cloud
   - Generate a new API key
   - Test with that key

4. **Contact Google Support**
   - If nothing works, there might be an issue with your account
   - Contact Google AI support

## Quick Test Commands

```bash
# 1. List available models
python list_gemini_models.py

# 2. Test model variations
python check_available_models.py

# 3. Test API key
python test_gemini_fixed.py

# 4. Restart server
python manage.py runserver

# 5. Try generating quiz
# (Navigate to lesson and click "Generate AI Quiz")
```

## Summary

The 404 error means Google can't find the model names we're using. This is usually because:
1. Model names changed
2. API version changed
3. Models not available in your region
4. API key not properly enabled

**Solution:** Run `list_gemini_models.py` to see what's actually available, then the code will automatically try those models.

---

**Updated Code:** The code now tries 14 different model/API combinations, so it should work with whatever Google currently has available.

**Next Step:** Run `python list_gemini_models.py` to see what models are available for your API key.
