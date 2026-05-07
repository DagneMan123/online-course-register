# QUICK FIX: Quiz Generation Not Working

## The Problem
```
GEMINI_API_KEY not configured in settings
Quiz generation failed: AI generation failed
```

## The Solution (2 Commands)

### Step 1: Install Required Libraries
```bash
pip install python-dotenv google-generativeai
```

### Step 2: Restart Django Server
```bash
# Press Ctrl+C to stop the server
# Then run:
python manage.py runserver
```

## That's It!

After restarting, you should see in the console:
```
✅ Successfully loaded .env file
✅ GEMINI_API_KEY loaded: AIzaSyAXeD...1bm0
```

Now quiz generation will work!

## Why This Fixes It

Your `.env` file has the API key:
```
GEMINI_API_KEY=AIzaSyAXeDlWPQOMTBuRfySlc52jKubbA6U1bm0
```

But Django needs `python-dotenv` to read this file. Without it, Django doesn't see the API key.

## Verify It Works

1. Go to any lesson in your course
2. Click "Generate AI Quiz"
3. Should generate 5 questions successfully!

## If It Still Doesn't Work

Check the console output when you start Django. You should see:
- ✅ `Successfully loaded .env file`
- ✅ `GEMINI_API_KEY loaded: AIzaSy...`

If you see:
- ❌ `WARNING: python-dotenv not installed`
- ❌ `GEMINI_API_KEY not found`

Then the libraries didn't install correctly. Try:
```bash
pip install --upgrade python-dotenv google-generativeai
```

## Need More Help?

See these detailed guides:
- `INSTALL_DEPENDENCIES.md` - Detailed installation instructions
- `QUIZ_GENERATION_TROUBLESHOOTING.md` - Complete troubleshooting guide
- `test_gemini_api.py` - Test script to verify everything works
