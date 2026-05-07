# Available Models on Your System

## Models Found Earlier

When we ran the model discovery, these models were found:

```
Found: gemini-2.5-flash          ← Low limit (20/day)
Found: gemini-2.5-pro
Found: gemini-2.0-flash          ← NOW USING THIS ONE ✅
Found: gemini-2.0-flash-001
Found: gemini-2.0-flash-lite-001
Found: gemini-2.0-flash-lite
Found: gemma-4-26b-a4b-it
Found: gemma-4-31b-it
Found: gemini-flash-latest
Found: gemini-flash-lite-latest
Found: gemini-pro-latest
Found: gemini-2.5-flash-lite
Found: gemini-2.5-flash-image
Found: gemini-3-pro-preview
Found: gemini-3-flash-preview
... (and more)
```

## Current Model

**Using:** `gemini-2.0-flash`

**Why this model:**
- ✅ Was in your available models list
- ✅ Supports generateContent
- ✅ Good balance of speed and quota
- ✅ Better limits than gemini-2.5-flash

## Model NOT Available

- ❌ `gemini-1.5-flash` - Not in your list
- ❌ `gemini-1.5-pro` - Not in your list

These older models may not be available in your region or for your API key.

## Recommended Models (From Your List)

### Best Options:
1. **gemini-2.0-flash** ✅ (Currently using)
   - Good speed
   - Reasonable limits
   - Stable

2. **gemini-flash-latest**
   - Always uses latest flash model
   - May have better limits

3. **gemini-pro-latest**
   - More powerful
   - May have lower limits

### To Change Model:

Edit `courses/ai_quiz_generator.py` line ~96:

```python
# Current
model_name = 'gemini-2.0-flash'

# Or try
model_name = 'gemini-flash-latest'

# Or try
model_name = 'gemini-pro-latest'
```

## Testing

**Restart server:**
```bash
python manage.py runserver
```

**Expected output:**
```
Using model: gemini-2.0-flash
Making request for X questions
✅ Successfully generated X questions using gemini-2.0-flash
```

## If You Hit Quota Again

Try these models from your list:
1. `gemini-2.0-flash-lite` (lighter, may have higher limits)
2. `gemini-flash-latest` (latest version)
3. `gemini-pro-latest` (more powerful)

## Summary

**Current Model:** gemini-2.0-flash
**Status:** Available on your system ✅
**Fallback Options:** gemini-flash-latest, gemini-pro-latest

---

Restart your server and test with `gemini-2.0-flash`!
