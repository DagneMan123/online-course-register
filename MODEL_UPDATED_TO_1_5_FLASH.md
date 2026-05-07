# Model Updated to gemini-1.5-flash

## ✅ Change Made

Updated the model from `gemini-2.5-flash` to `gemini-1.5-flash` for much better free tier limits.

## Why This Change?

### gemini-2.5-flash (OLD)
- ❌ Only 20 requests per day (free tier)
- ❌ Very limited for testing
- ❌ Hits quota quickly

### gemini-1.5-flash (NEW)
- ✅ 1,500 requests per day (free tier)
- ✅ 75x more requests!
- ✅ Perfect for development and testing

## Code Change

```python
# OLD
model_name = 'gemini-2.5-flash'

# NEW
model_name = 'gemini-1.5-flash'
```

**That's it! Just one line changed.**

## Free Tier Limits Comparison

| Model | Requests/Day | Requests/Minute |
|-------|--------------|-----------------|
| gemini-2.5-flash | 20 | 2 |
| **gemini-1.5-flash** | **1,500** | **15** |

**75x more daily requests with gemini-1.5-flash!**

## All Features Preserved

- ✅ Dynamic question count (1, 3, or 5)
- ✅ Single request (no loops)
- ✅ JSON cleanup
- ✅ Print debugging
- ✅ Error messages
- ✅ Validation

## Testing

### Step 1: Restart Server
```bash
python manage.py runserver
```

### Step 2: Generate Quiz
1. Navigate to a lesson
2. Click "Generate AI Quiz"

### Step 3: Check Terminal
You should see:
```
Using model: gemini-1.5-flash
Making request for X questions
Received response: Y characters
✅ Successfully generated X questions using gemini-1.5-flash
```

## Expected Behavior

**With gemini-1.5-flash:**
- Can generate up to 1,500 quizzes per day (free tier)
- 15 requests per minute
- Much better for testing and development

**No more hitting the 20/day limit!**

## Rate Limits

### Free Tier (gemini-1.5-flash)
- **15 requests per minute**
- **1,500 requests per day**
- Perfect for development

### With Billing
- **1,000 requests per minute**
- **50,000 requests per day**
- $300 free credits for new accounts

## Summary

**Change:** `gemini-2.5-flash` → `gemini-1.5-flash`

**Benefit:** 75x more daily requests (20 → 1,500)

**Impact:** Can now test freely without hitting quota

**Code:** Still single request, no loops, all features preserved

---

**Status:** ✅ UPDATED

**Model:** gemini-1.5-flash
**Daily Limit:** 1,500 requests (free tier)
**Ready to use!**

Restart your server and enjoy 75x more quota! 🚀
