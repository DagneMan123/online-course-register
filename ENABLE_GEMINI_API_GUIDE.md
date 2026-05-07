# Step-by-Step: Enable Gemini API

## The Problem
All models are returning 404 errors because the **Generative Language API is not enabled** for your API key.

## The Solution (5 Minutes)

### Step 1: Go to Google Cloud Console

**URL:** https://console.cloud.google.com/apis/library/generativelanguage.googleapis.com

Or:
1. Go to: https://console.cloud.google.com/
2. Click "APIs & Services" → "Library"
3. Search for "Generative Language API"
4. Click on it

### Step 2: Enable the API

You'll see a page that says "Generative Language API"

**Click the blue "ENABLE" button**

```
┌─────────────────────────────────────────────────────┐
│  Generative Language API                            │
│                                                     │
│  [ENABLE]  ← Click this button                     │
│                                                     │
│  This API provides access to Google's              │
│  generative AI models like Gemini                  │
└─────────────────────────────────────────────────────┘
```

### Step 3: Wait

After clicking ENABLE:
- Wait 5-10 minutes for the API to be fully activated
- Don't close the browser
- You'll see a confirmation message

### Step 4: Verify API Key

**Go to:** https://console.cloud.google.com/apis/credentials

1. Find your API key in the list
2. Click on it
3. Check "API restrictions":
   - Should show "Generative Language API" OR
   - Should show "Don't restrict key"

### Step 5: Test

**Restart your Django server:**
```bash
# Stop server (CTRL+C)
python manage.py runserver
```

**Try generating a quiz:**
1. Navigate to a lesson
2. Click "Generate AI Quiz"
3. Should now work!

## Visual Guide

```
┌──────────────────────────────────────────────────────────┐
│                                                          │
│  1. Go to Google Cloud Console                          │
│     https://console.cloud.google.com/                   │
│                                                          │
│  2. Navigate to APIs & Services → Library               │
│                                                          │
│  3. Search: "Generative Language API"                   │
│                                                          │
│  4. Click on "Generative Language API"                  │
│                                                          │
│  5. Click [ENABLE] button                               │
│                                                          │
│  6. Wait 5-10 minutes                                   │
│                                                          │
│  7. Restart Django server                               │
│                                                          │
│  8. Test quiz generation                                │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

## Alternative: Create New API Key with API Enabled

If the above doesn't work, create a fresh API key:

### Step 1: Go to Google AI Studio

**URL:** https://makersuite.google.com/app/apikey

### Step 2: Create API Key

1. Click "Create API Key"
2. Select your Google Cloud project
3. Click "Create API key in existing project"
4. Copy the new key

### Step 3: Update Your Code

**Update `.env` file:**
```
GEMINI_API_KEY=your_new_api_key_here
```

**Update `EduFlow/settings.py` (line 38):**
```python
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', 'your_new_api_key_here')
```

### Step 4: Restart and Test

```bash
python manage.py runserver
```

## Quick Test

After enabling the API, test if it works:

**Open PowerShell and run:**
```powershell
$apiKey = "AIzaSyAXeDlWPQOMTBuRfySlc52jKubbA6U1bm0"
$url = "https://generativelanguage.googleapis.com/v1beta/models?key=$apiKey"
Invoke-RestMethod -Uri $url -Method Get
```

**If working, you'll see:**
```json
{
  "models": [
    {
      "name": "models/gemini-1.5-flash",
      ...
    }
  ]
}
```

**If still not working:**
- Wait another 5 minutes (API activation can be slow)
- Try creating a new API key
- Check if billing is enabled

## Common Issues

### Issue 1: "API not enabled" error

**Solution:**
- Make sure you clicked ENABLE
- Wait full 10 minutes
- Refresh the page

### Issue 2: Still getting 404 after enabling

**Solution:**
- Clear browser cache
- Wait longer (up to 30 minutes sometimes)
- Create new API key

### Issue 3: "Billing must be enabled"

**Solution:**
- Go to: https://console.cloud.google.com/billing
- Enable billing (you get free credits)
- Link billing account to project

## Checklist

Before testing, make sure:

- [ ] Generative Language API is enabled
- [ ] Waited at least 10 minutes after enabling
- [ ] API key has no restrictions (or includes Generative Language API)
- [ ] Billing is enabled (if required)
- [ ] Django server restarted
- [ ] Using correct API key in `.env` and `settings.py`

## Expected Result

After enabling the API and restarting, your server logs should show:

```
Trying v1 API with model: gemini-1.5-flash-latest
Received response: 1234 characters
✅ Successfully generated 3 questions using v1/gemini-1.5-flash-latest
```

And in browser:
```
Successfully generated 3 questions
```

## Still Not Working?

If you've enabled the API and waited 30 minutes but it still doesn't work:

1. **Create new Google Cloud project:**
   - https://console.cloud.google.com/projectcreate
   - Name it "EduFlow-AI"
   - Enable Generative Language API
   - Create new API key
   - Use that key

2. **Check Google's status:**
   - https://status.cloud.google.com/
   - Look for Generative AI issues

3. **Try different region:**
   - Gemini might not be available in your region
   - Use VPN to US/UK

---

**Most Important:** Enable the Generative Language API at https://console.cloud.google.com/apis/library/generativelanguage.googleapis.com

**Then:** Wait 10 minutes, restart server, and test!
