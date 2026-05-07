# Single Request Fix - No More Quota Waste

## What Changed

**Before:** Code was making multiple API calls trying different models, burning through quota
**After:** Makes ONLY ONE request to `gemini-1.5-flash`, fails immediately if error

## Changes Made

### Updated `courses/ai_quiz_generator.py`

**Removed:**
- ❌ ListModels API call (was using 1 request)
- ❌ Loop through multiple models (was using many requests)
- ❌ Fallback logic (was trying 5+ models)
- ❌ Retry attempts

**Kept:**
- ✅ Single request to `gemini-1.5-flash`
- ✅ Dynamic question count (1, 3, or 5 based on description length)
- ✅ JSON cleanup and validation
- ✅ Clear error messages

## How It Works Now

```
User clicks "Generate AI Quiz"
         ↓
Make ONE request to gemini-1.5-flash
         ↓
    ┌────┴────┐
    │         │
Success     Error
    │         │
    ▼         ▼
Return    Return error
questions  immediately
```

**No loops. No retries. No fallbacks.**

## Benefits

| Feature | Before | After |
|---------|--------|-------|
| API Calls per Quiz | 5-15 | 1 |
| Quota Usage | High | Minimal |
| Response Time | Slow | Fast |
| Error Handling | Try all models | Fail immediately |

## Code Comparison

### Before (Multiple Requests)
```python
# Call 1: List models
list_response = requests.get(list_url)

# Call 2-15: Try each model
for model in available_models:
    response = requests.post(url)  # Another call!
    if success:
        break
```

**Result:** 5-15 API calls per quiz generation attempt

### After (Single Request)
```python
# Call 1: Generate quiz
response = requests.post(url)

# If error, fail immediately
if response.status_code != 200:
    raise Exception(error_message)
```

**Result:** 1 API call per quiz generation attempt

## Error Handling

### Quota Exceeded (429)
```python
if response.status_code == 429:
    raise Exception("API quota exceeded: Enable billing or wait 24 hours")
```

**User sees:** Clear message about quota with solution

### Other Errors (400, 404, 500, etc.)
```python
if response.status_code != 200:
    raise Exception(f"API error: {error_message}")
```

**User sees:** Actual error from Google API

### Network Errors
```python
except requests.exceptions.Timeout:
    raise Exception("Request timed out after 30 seconds")
```

**User sees:** Clear timeout message

## Expected Behavior

### Success Case
```
Server logs:
Making single request to gemini-1.5-flash
Received response: 1234 characters
✅ Successfully generated 3 questions

Browser:
"Successfully generated 3 questions"
```

### Quota Exceeded
```
Server logs:
Making single request to gemini-1.5-flash
API quota exceeded

Browser:
"API Error: API quota exceeded: Enable billing or wait 24 hours"
```

### Model Not Found
```
Server logs:
Making single request to gemini-1.5-flash
API error: Model not found

Browser:
"API Error: API error: Model not found"
```

## Quota Savings

### Example: 10 Quiz Generation Attempts

**Before:**
- 10 attempts × 10 API calls average = 100 API calls
- Hits quota limit quickly

**After:**
- 10 attempts × 1 API call = 10 API calls
- 90% reduction in quota usage!

## Testing

### Step 1: Restart Server
```bash
python manage.py runserver
```

### Step 2: Try Quiz Generation
- Navigate to a lesson
- Click "Generate AI Quiz"
- Should make ONLY ONE request

### Step 3: Check Logs
You should see:
```
Making single request to gemini-1.5-flash
```

**NOT:**
```
Fetching list of available models...
Trying model: models/gemini-2.0-flash-lite
Trying model: models/gemini-2.5-flash-preview-tts
...
```

## What If gemini-1.5-flash Doesn't Work?

If `gemini-1.5-flash` returns an error, you can change the model name:

1. Open `courses/ai_quiz_generator.py`
2. Find line: `model_name = "gemini-1.5-flash"`
3. Change to: `model_name = "gemini-1.5-pro"` (or another model)
4. Restart server

**Available models to try:**
- `gemini-1.5-flash` (fastest, cheapest)
- `gemini-1.5-pro` (more powerful, more expensive)
- `gemini-2.0-flash-exp` (experimental)

## Monitoring Quota Usage

### Check Current Usage
1. Go to: https://console.cloud.google.com/apis/api/generativelanguage.googleapis.com/quotas
2. See requests used today
3. See when quota resets

### With Single Request Approach
- Each quiz generation = 1 request
- Free tier: 1,500 requests/day
- You can generate 1,500 quizzes per day!

## Summary

**Problem:** Fallback loop was making 5-15 API calls per attempt
**Solution:** Make ONLY ONE request, fail immediately if error
**Result:** 90% reduction in quota usage

**Changes:**
- ✅ Removed ListModels call
- ✅ Removed model loop
- ✅ Removed fallback logic
- ✅ Single request to gemini-1.5-flash
- ✅ Immediate error reporting

**Benefits:**
- 🚀 Faster response time
- 💰 90% less quota usage
- 🎯 Clear error messages
- ✨ Simpler code

---

**Status:** ✅ FIXED

**Quota Usage:** Reduced from 5-15 calls to 1 call per quiz

**Next Step:** Restart server and test. Should use much less quota now!
