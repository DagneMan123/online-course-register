# Quiz Generation Troubleshooting Guide

## Error: "AI generation failed. Please ensure your lesson description contains specific technical concepts and try again."

This error means the AI quiz generator couldn't create questions. Here's how to fix it:

## Step 1: Check if google-generativeai is installed

Run this command:
```bash
pip install google-generativeai
```

Or check if it's installed:
```bash
pip list | grep google-generativeai
```

## Step 2: Verify API Key is configured

Check your `.env` file has:
```
GEMINI_API_KEY=AIzaSy...your-key-here
```

The API key should start with `AIzaSy` and be about 39 characters long.

## Step 3: Test the API Connection

Run the test script:
```bash
python test_gemini_api.py
```

This will check:
- ✅ API key is configured
- ✅ Library is installed
- ✅ API connection works
- ✅ Quiz generation works

## Step 4: Check Server Logs

When you try to generate a quiz, check the Django console output for detailed error messages. Look for lines starting with:
- `ERROR` - Critical errors
- `WARNING` - Potential issues
- `INFO` - Status messages

## Step 5: Verify Lesson Content

The lesson description should:
- ✅ Be at least 50 characters long
- ✅ Contain specific technical concepts (not just "This is a lesson about programming")
- ✅ Have concrete terms (e.g., "Python", "variables", "functions", "XSS attacks")

### Good Example:
```
Python is a high-level programming language that uses indentation for code blocks. 
Variables in Python don't need type declarations. Python supports object-oriented 
programming with classes and inheritance.
```

### Bad Example:
```
This lesson covers programming basics.
```

## Step 6: Common Issues and Solutions

### Issue: "Library not installed"
**Solution:**
```bash
pip install google-generativeai
```

### Issue: "API Key not configured"
**Solution:** Add to `.env` file:
```
GEMINI_API_KEY=your-actual-api-key-here
```

Then restart the Django server.

### Issue: "Invalid API Key"
**Solution:** 
1. Go to https://makersuite.google.com/app/apikey
2. Create a new API key
3. Update `.env` file
4. Restart Django server

### Issue: "Quota exceeded"
**Solution:** 
- Wait for quota to reset (usually daily)
- Or upgrade your Gemini API plan
- Check quota at: https://console.cloud.google.com/

### Issue: "Empty response from API"
**Solution:**
- Check your internet connection
- Verify API key is valid
- Try again in a few minutes

## Step 7: Manual Test

Try generating a quiz with this test content:

1. Create a lesson with this description:
```
JavaScript is a programming language used for web development. 
Variables can be declared using var, let, or const keywords. 
Functions in JavaScript can be defined using function keyword or arrow syntax. 
The DOM (Document Object Model) allows JavaScript to manipulate HTML elements.
```

2. Click "Generate AI Quiz"

3. If it works, your setup is correct!

## Step 8: Enable Debug Logging

To see detailed logs, the code now includes:
- API request logging
- Response parsing logging
- Validation logging
- Error stack traces

Check your Django console for these messages.

## Still Not Working?

If none of the above works:

1. **Check Django logs** - Look for the actual error message
2. **Verify internet connection** - API needs internet access
3. **Try a different lesson** - Some content might not generate well
4. **Check API status** - Visit https://status.cloud.google.com/

## Quick Fix Checklist

- [ ] `pip install google-generativeai` installed
- [ ] `.env` has `GEMINI_API_KEY=...`
- [ ] Django server restarted after adding API key
- [ ] Lesson description is 50+ characters
- [ ] Lesson description has specific technical terms
- [ ] Internet connection is working
- [ ] API key is valid (test with `python test_gemini_api.py`)

## Contact Support

If you've tried everything and it still doesn't work, provide:
1. Output of `python test_gemini_api.py`
2. Django console logs when generating quiz
3. Lesson description you're trying to use
4. Screenshot of the error message
