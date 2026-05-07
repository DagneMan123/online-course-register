# Install Required Dependencies

## Problem
Quiz generation fails with: "GEMINI_API_KEY not configured in settings"

## Root Cause
Two libraries are missing:
1. `python-dotenv` - Loads environment variables from `.env` file
2. `google-generativeai` - Connects to Gemini AI API

## Solution

### Option 1: Install All Dependencies (Recommended)

```bash
pip install -r requirements.txt
```

### Option 2: Install Only Required Libraries

```bash
pip install python-dotenv google-generativeai
```

### After Installation

1. **Restart Django Server**
   ```bash
   # Press Ctrl+C to stop the server
   # Then start it again:
   python manage.py runserver
   ```

2. **Check Console Output**
   
   You should see:
   ```
   ✅ Successfully loaded .env file
   ✅ GEMINI_API_KEY loaded: AIzaSyAXeD...1bm0
   ```

   If you see:
   ```
   ⚠️  WARNING: python-dotenv not installed
   ❌ GEMINI_API_KEY not found in environment variables!
   ```
   
   Then the libraries are not installed correctly.

3. **Test Quiz Generation**
   - Go to a lesson
   - Click "Generate AI Quiz"
   - Should work now!

## Verification

Run this command to verify installation:

```bash
pip list | grep -E "python-dotenv|google-generativeai"
```

Expected output:
```
google-generativeai    0.3.x
python-dotenv          1.0.x
```

## What These Libraries Do

### python-dotenv
- Reads the `.env` file
- Loads `GEMINI_API_KEY` into Django settings
- Without it, Django can't see your API key

### google-generativeai
- Connects to Google's Gemini AI
- Generates quiz questions
- Without it, quiz generation fails

## Troubleshooting

### "pip: command not found"
Use `pip3` instead:
```bash
pip3 install -r requirements.txt
```

### "Permission denied"
Use `--user` flag:
```bash
pip install --user -r requirements.txt
```

### Using Virtual Environment
If you're using a virtual environment (recommended):
```bash
# Activate virtual environment first
source venv/bin/activate  # On Linux/Mac
# OR
venv\Scripts\activate  # On Windows

# Then install
pip install -r requirements.txt
```

### Still Not Working?
1. Check if `.env` file exists in project root
2. Check if `GEMINI_API_KEY=...` is in `.env` file
3. Restart Django server after installing
4. Check console output for error messages

## Quick Test

After installation, run:
```bash
python test_gemini_api.py
```

This will verify everything is working correctly.
