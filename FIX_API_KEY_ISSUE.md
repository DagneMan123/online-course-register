# Fix API Key Issue - All Models Returning 404

## Problem
All 14 model combinations are returning 404 errors. This indicates an API key or access issue, not just wrong model names.

## Diagnosis

Your logs show:
```
Model gemini-1.5-flash-latest not found (404) on v1, trying next...
Model gemini-1.5-flash not found (404) on v1, trying next...
...
(All 14 combinations failed)
```

This pattern suggests:
1. ❌ API key doesn't have Gemini API access enabled
2. ❌ API key is invalid or expired
3. ❌ Gemini API not available in your region
4. ❌ API endpoint has changed completely

## Solution Steps

### Step 1: Verify API Key is Valid

**Go to:** https://makersuite.google.com/app/apikey

1. Check if your API key `AIzaSyAXeD...U1bm0` is listed
2. Check if it shows as "Active"
3. Check the creation date (might be expired)

**If key is missing or inactive:**
- Create a new API key
- Copy the new key
- Update in `.env` file
- Update in `settings.py` line 38

### Step 2: Enable Generative Language API

**Go to:** https://console.cloud.google.com/apis/library/generativelanguage.googleapis.com

1. Make sure you're in the correct Google Cloud project
2. Click "ENABLE" if not already enabled
3. Wait 5-10 minutes for changes to propagate
4. Try again

### Step 3: Check API Restrictions

**Go to:** https://console.cloud.google.com/apis/credentials

1. Find your API key in the list
2. Click on it to see details
3. Check "API restrictions":
   - Should be "Don't restrict key" OR
   - Should include "Generative Language API"
4. Check "Application restrictions":
   - Should be "None" for testing

**If restricted:**
- Remove restrictions or add Generative Language API
- Save changes
- Wait 5 minutes
- Try again

### Step 4: Test API Key Manually

**Option A: Use Google AI Studio**

1. Go to: https://aistudio.google.com/
2. Try to generate content there
3. If it works there, the API key is valid
4. If it doesn't work, there's an account issue

**Option B: Use curl command**

Open PowerShell and run:

```powershell
$apiKey = "AIzaSyAXeDlWPQOMTBuRfySlc52jKubbA6U1bm0"
$url = "https://generativelanguage.googleapis.com/v1beta/models?key=$apiKey"
Invoke-RestMethod -Uri $url -Method Get
```

**Expected output if working:**
```json
{
  "models": [
    {
      "name": "models/gemini-1.5-flash",
      "displayName": "Gemini 1.5 Flash",
      ...
    }
  ]
}
```

**If you get an error:**
- API key is invalid or not enabled

### Step 5: Create New API Key (Recommended)

Since all models are failing, the safest solution is to create a fresh API key:

1. **Go to:** https://makersuite.google.com/app/apikey
2. Click "Create API Key"
3. Select your Google Cloud project (or create new one)
4. Copy the new key
5. **Update `.env` file:**
   ```
   GEMINI_API_KEY=your_new_api_key_here
   ```
6. **Update `EduFlow/settings.py` line 38:**
   ```python
   GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', 'your_new_api_key_here')
   ```
7. **Restart server:**
   ```bash
   python manage.py runserver
   ```
8. **Test again**

### Step 6: Check Regional Availability

Gemini API might not be available in your region.

**Check:** https://ai.google.dev/available_regions

**If not available in your region:**
- Use VPN to connect to a supported region (US, UK, etc.)
- Or create Google Cloud project in a supported region
- Or wait for availability in your region

### Step 7: Check Billing

Some Google AI APIs require billing to be enabled.

**Go to:** https://console.cloud.google.com/billing

1. Check if billing is enabled for your project
2. If not, enable it (you get free credits)
3. Wait 5 minutes
4. Try again

## Alternative: Use OpenAI Instead

If Gemini continues to have issues, you could switch to OpenAI:

1. Get OpenAI API key from: https://platform.openai.com/api-keys
2. Install: `pip install openai`
3. Update the code to use OpenAI's API instead

(Let me know if you want me to implement this alternative)

## Quick Diagnostic Commands

Run these to diagnose the issue:

```bash
# Test 1: Check if API key can list models
python test_api_key_simple.py

# Test 2: List available models
python list_gemini_models.py

# Test 3: Test specific models
python check_available_models.py
```

## Common Error Messages and Solutions

### Error: "API key not valid. Please pass a valid API key."

**Solution:**
- API key is wrong or expired
- Create new API key
- Update in `.env` and `settings.py`

### Error: "The API is not enabled for your project"

**Solution:**
- Enable Generative Language API at: https://console.cloud.google.com/apis/library/generativelanguage.googleapis.com
- Wait 5-10 minutes
- Try again

### Error: "User location is not supported for the API use"

**Solution:**
- Gemini not available in your region
- Use VPN to supported region
- Or wait for regional availability

### Error: All models return 404 (your current issue)

**Solution:**
- Most likely: API key not enabled for Gemini
- Go to: https://console.cloud.google.com/apis/library/generativelanguage.googleapis.com
- Click ENABLE
- Wait 10 minutes
- Try again

## Manual Test in Browser

You can test the API directly in your browser:

**URL:**
```
https://generativelanguage.googleapis.com/v1beta/models?key=AIzaSyAXeDlWPQOMTBuRfySlc52jKubbA6U1bm0
```

**Expected result if working:**
- JSON response with list of models

**If you see error:**
- API key issue confirmed

## What to Check in Google Cloud Console

1. **Project is active:**
   - https://console.cloud.google.com/

2. **Generative Language API is enabled:**
   - https://console.cloud.google.com/apis/library/generativelanguage.googleapis.com

3. **API key exists and is active:**
   - https://console.cloud.google.com/apis/credentials

4. **No restrictions on API key:**
   - Click on API key → Check restrictions

5. **Billing is enabled (if required):**
   - https://console.cloud.google.com/billing

## Expected Behavior After Fix

Once the API key is properly configured, you should see:

**Server logs:**
```
Trying v1 API with model: gemini-1.5-flash-latest
Received response: 1234 characters
✅ Successfully generated 3 questions using v1/gemini-1.5-flash-latest
```

**Browser:**
```
Successfully generated 3 questions
```

## Still Not Working?

If you've tried everything above:

1. **Create completely new Google Cloud project:**
   - https://console.cloud.google.com/projectcreate
   - Enable Generative Language API
   - Create new API key
   - Use that key

2. **Contact Google Support:**
   - There might be an account-level issue
   - Google AI support can help

3. **Switch to alternative AI service:**
   - OpenAI GPT-4
   - Anthropic Claude
   - Cohere
   - (I can help implement any of these)

## Summary

**Most Likely Cause:** Generative Language API not enabled for your API key

**Quick Fix:**
1. Go to: https://console.cloud.google.com/apis/library/generativelanguage.googleapis.com
2. Click "ENABLE"
3. Wait 10 minutes
4. Restart server
5. Try again

**If that doesn't work:**
- Create new API key
- Update in `.env` and `settings.py`
- Restart server

---

**Next Step:** Enable the Generative Language API in Google Cloud Console, then restart your server and try again.
