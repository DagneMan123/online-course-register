# Installation Checklist - AI Quiz Generator Fix

## Pre-Installation Check

- [ ] You have Python installed
- [ ] You have a virtual environment activated (`venv\Scripts\activate`)
- [ ] You have Django project running
- [ ] You have access to the project directory

## Installation Steps

### Step 1: Install Dependencies ⚙️

Choose one method:

**Method A: Using pip directly**
```bash
pip install requests python-dotenv
```

**Method B: Using requirements.txt**
```bash
pip install -r requirements.txt
```

**Method C: Using batch file (Windows)**
```bash
install_dependencies.bat
```

- [ ] Dependencies installed successfully
- [ ] No error messages during installation

### Step 2: Verify Installation ✅

**Check if packages are installed:**
```bash
pip list | grep requests
pip list | grep python-dotenv
```

Expected output:
```
requests       2.31.0 (or higher)
python-dotenv  1.0.0 (or higher)
```

- [ ] `requests` package is installed
- [ ] `python-dotenv` package is installed

### Step 3: Test API Connection 🔌

**Run the test script:**
```bash
python test_gemini_fixed.py
```

Expected output:
```
✅ SUCCESS! API is working!
Response from Gemini:
------------------------------------------------------------
Hello, the API is working!
------------------------------------------------------------
```

- [ ] Test script runs without errors
- [ ] API returns successful response
- [ ] No 404 or authentication errors

### Step 4: Restart Django Server 🔄

**Stop the current server** (if running):
- Press `CTRL+C` in the terminal

**Start the server again:**
```bash
python manage.py runserver
```

Expected output:
```
✅ GEMINI_API_KEY loaded: AIzaSyAXeD...U1bm0
Watching for file changes with StatReloader
Performing system checks...
System check identified no issues (0 silenced).
Starting development server at http://127.0.0.1:8000/
```

- [ ] Server starts without errors
- [ ] API key is loaded (check console output)
- [ ] No import errors
- [ ] No deprecation warnings about `google.generativeai`

### Step 5: Test Quiz Generation 🎯

**In your browser:**

1. Navigate to: `http://127.0.0.1:8000/`
2. Log in as an instructor
3. Go to any course
4. Click on a lesson (or create a new one)
5. Make sure lesson description has at least 50 characters
6. Click "Generate AI Quiz" button
7. Wait 5-10 seconds

Expected result:
```
✅ "Successfully generated 5 questions"
```

- [ ] "Generate AI Quiz" button is visible
- [ ] Button is clickable
- [ ] Loading indicator appears
- [ ] Success message appears after 5-10 seconds
- [ ] Questions are displayed in the quiz list
- [ ] Each question has 4 choices
- [ ] Questions are about the lesson content

## Troubleshooting

### ❌ Problem: "ModuleNotFoundError: No module named 'requests'"

**Solution:**
```bash
pip install requests
```

- [ ] Fixed

### ❌ Problem: "GEMINI_API_KEY not configured"

**Check:**
1. Open `EduFlow/settings.py`
2. Look for line 38
3. Verify: `GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', 'AIzaSyAXeD...')`

**Solution:** API key is already configured, restart server

- [ ] Fixed

### ❌ Problem: "Failed to generate quiz"

**Possible causes:**

1. **Lesson description too short**
   - [ ] Check lesson has at least 50 characters
   - [ ] Add more detailed content

2. **API connection issue**
   - [ ] Run `python test_gemini_fixed.py`
   - [ ] Check internet connection
   - [ ] Verify API key at: https://makersuite.google.com/app/apikey

3. **Server not restarted**
   - [ ] Stop server (CTRL+C)
   - [ ] Start server again (`python manage.py runserver`)

### ❌ Problem: Still getting 404 errors

**Check server logs for:**
```
google.api_core.exceptions.NotFound: 404 models/gemini-pro
```

If you see this:
- [ ] Make sure you saved `courses/ai_quiz_generator.py`
- [ ] Restart Django server
- [ ] Clear browser cache
- [ ] Try in incognito/private window

### ❌ Problem: Questions are generic/garbage

**This should not happen anymore, but if it does:**
- [ ] Check server logs for validation warnings
- [ ] Improve lesson description (be more specific)
- [ ] Try generating again

## Verification Checklist

### Code Changes ✅
- [ ] `courses/ai_quiz_generator.py` uses `requests` library
- [ ] No imports of `google.generativeai` or `google.genai`
- [ ] Uses `gemini-1.5-flash` model
- [ ] Direct API endpoint: `generativelanguage.googleapis.com`

### Dependencies ✅
- [ ] `requirements.txt` includes `requests>=2.31.0`
- [ ] `requirements.txt` includes `python-dotenv>=1.0.0`
- [ ] No `google-genai` or `google-generativeai` in requirements

### Configuration ✅
- [ ] API key is set in `EduFlow/settings.py`
- [ ] API key is also in `.env` file
- [ ] `.env` file is in `.gitignore`

### Testing ✅
- [ ] `test_gemini_fixed.py` runs successfully
- [ ] Quiz generation works in browser
- [ ] Questions are relevant to lesson content
- [ ] No 404 errors in server logs

## Post-Installation

### Optional Steps

1. **Install python-dotenv to remove warning:**
   ```bash
   pip install python-dotenv
   ```
   - [ ] Completed

2. **Apply pending migrations:**
   ```bash
   python manage.py migrate courses
   ```
   - [ ] Completed

3. **Test course approval system:**
   - [ ] Create a course as instructor
   - [ ] Submit for approval
   - [ ] Approve as admin
   - [ ] Verify visibility to students

4. **Remove hardcoded API key (production):**
   - [ ] Edit `EduFlow/settings.py` line 38
   - [ ] Remove fallback value
   - [ ] Keep only: `GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')`

## Documentation Reference

| Document | Purpose |
|----------|---------|
| `QUICK_START_GUIDE.md` | Simple installation guide |
| `AI_QUIZ_FIX_COMPLETE.md` | Detailed technical documentation |
| `AI_QUIZ_ARCHITECTURE.md` | System architecture and data flow |
| `SESSION_COMPLETE_SUMMARY.md` | Complete session summary |
| `INSTALLATION_CHECKLIST.md` | This checklist |

## Success Criteria

✅ All items checked in "Installation Steps"
✅ All items checked in "Verification Checklist"
✅ Quiz generation works without errors
✅ Questions are relevant and high quality
✅ No deprecated package warnings
✅ No 404 API errors

## Final Check

- [ ] I can generate AI quizzes successfully
- [ ] Questions are about the lesson content
- [ ] No errors in server logs
- [ ] System is ready for use

---

## Need Help?

If you're stuck:

1. **Check server logs** - Look for error messages in the terminal
2. **Run test script** - `python test_gemini_fixed.py`
3. **Read detailed docs** - `AI_QUIZ_FIX_COMPLETE.md`
4. **Verify API key** - https://makersuite.google.com/app/apikey

---

**Status**: 
- [ ] Not Started
- [ ] In Progress
- [ ] Completed ✅

**Date Completed**: _______________

**Notes**:
```
[Add any notes or issues encountered during installation]
```

---

**Checklist Version**: 1.0
**Last Updated**: May 6, 2026
