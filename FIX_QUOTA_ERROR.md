# Fix Quota Exceeded Error (429)

## The Problem

You're seeing:
```
429 Error: "You exceeded your current quota, please check your plan and billing details"
```

This means you've used up your **free API requests** for today.

## Good News

✅ **The code is working!** It's finding models and trying to generate quizzes.
✅ **The API key is valid** and properly configured.
✅ **The models are available** and accessible.

The only issue is you've hit the free tier limit.

## Solutions

### Option 1: Wait for Quota Reset (Free) ⏰

**Google's free tier resets every 24 hours.**

**What to do:**
1. Wait 24 hours
2. Quota will automatically reset
3. Try again tomorrow

**Free Tier Limits:**
- 15 requests per minute
- 1,500 requests per day
- 1 million tokens per day

### Option 2: Enable Billing (Recommended) 💳

**Get higher quotas + $300 free credits for new accounts!**

#### Step 1: Go to Billing
https://console.cloud.google.com/billing

#### Step 2: Link Billing Account
1. Click "Link a billing account"
2. If you don't have one, click "Create billing account"
3. Add payment method (credit/debit card)
4. Accept terms

#### Step 3: Enable Billing for Project
1. Select your project
2. Click "Set account"
3. Wait 5 minutes for activation

#### Step 4: Test
1. Restart Django server
2. Try generating quiz
3. Should work now!

**Pricing (Very Cheap):**
- Gemini 1.5 Flash: $0.075 per 1M input tokens
- Gemini 1.5 Pro: $1.25 per 1M input tokens
- **For quiz generation:** ~$0.001 per quiz (less than 1 cent!)

**Free Credits:**
- New Google Cloud accounts get $300 free credits
- Valid for 90 days
- More than enough for development

### Option 3: Use Different API Key 🔑

If you have multiple Google accounts:

1. Create new Google Cloud project with different account
2. Enable Generative Language API
3. Create new API key
4. Update in `.env` and `settings.py`
5. Each account gets its own free tier quota

### Option 4: Optimize Requests (Reduce Usage) 📉

**Reduce the number of API calls:**

1. **Generate fewer questions:**
   - Currently: 1, 3, or 5 questions based on description length
   - Change to: Always 1 question for testing

2. **Cache generated quizzes:**
   - Don't regenerate if quiz already exists
   - Only generate once per lesson

3. **Use manual quiz creation:**
   - Create questions manually instead of AI
   - Save API quota for production

## What I Fixed

### 1. Filter Out TTS Models ✅

The code now skips text-to-speech models that don't support TEXT generation:

```python
# Skip TTS models
if 'tts' in name.lower():
    continue

# Skip embedding models  
if 'embedding' in name.lower():
    continue
```

### 2. Better Quota Error Message ✅

Now shows clear message when quota is exceeded:

```
API quota exceeded. Please enable billing or wait 24 hours for quota reset.
Visit: https://console.cloud.google.com/billing
```

## Check Your Current Quota

### View Quota Usage

1. Go to: https://console.cloud.google.com/apis/api/generativelanguage.googleapis.com/quotas
2. See how many requests you've used
3. See when quota resets

### Increase Quota Limits

1. Go to: https://console.cloud.google.com/apis/api/generativelanguage.googleapis.com/quotas
2. Click on a quota
3. Click "Edit quotas"
4. Request increase (requires billing enabled)

## Temporary Workaround

While waiting for quota reset or billing setup, you can:

### 1. Create Quizzes Manually

Instead of AI generation:
1. Click "Create Quiz" button
2. Add questions manually
3. Add 4 choices per question
4. Mark correct answer

### 2. Use Sample Data

Create a few sample quizzes manually for testing other features.

### 3. Test Other Features

Focus on testing features that don't use AI:
- Course creation
- Lesson management
- Student enrollment
- Quiz taking (with manual quizzes)
- Certificates
- Reviews

## Understanding the Error

### Error Breakdown

```json
{
  "error": {
    "code": 429,
    "message": "You exceeded your current quota",
    "status": "RESOURCE_EXHAUSTED"
  }
}
```

**429 = Too Many Requests**
- You've hit the rate limit
- Need to wait or upgrade

### Why It Happened

You probably:
1. Tested quiz generation multiple times
2. Hit the 15 requests/minute limit
3. Or hit the 1,500 requests/day limit

Each quiz generation = 1 API request

## Enable Billing - Step by Step

### Step 1: Go to Google Cloud Console
https://console.cloud.google.com/

### Step 2: Select Your Project
Click the project dropdown at the top

### Step 3: Go to Billing
- Click hamburger menu (☰)
- Click "Billing"
- Or go directly to: https://console.cloud.google.com/billing

### Step 4: Create/Link Billing Account
- If you have billing account: Click "Link a billing account"
- If you don't: Click "Create billing account"

### Step 5: Add Payment Method
- Enter credit/debit card details
- Verify card (small charge, immediately refunded)
- Accept terms

### Step 6: Link to Project
- Select your project
- Click "Set account"
- Confirm

### Step 7: Wait & Test
- Wait 5-10 minutes
- Restart Django server
- Try generating quiz
- Should work now!

## After Enabling Billing

### What Changes:
- ✅ Higher quota limits
- ✅ No more 429 errors
- ✅ Can generate unlimited quizzes (within reason)
- ✅ Get $300 free credits (new accounts)

### Costs:
- **Development:** Essentially free with $300 credits
- **Production:** ~$0.001 per quiz (very cheap)
- **Monthly:** Probably < $5 for small app

### Monitor Usage:
- Go to: https://console.cloud.google.com/billing/reports
- See daily costs
- Set budget alerts

## Alternative: Use OpenAI

If you don't want to enable billing for Google:

1. Get OpenAI API key: https://platform.openai.com/api-keys
2. OpenAI also has free tier
3. I can update code to use OpenAI instead

(Let me know if you want this option)

## Summary

**Problem:** API quota exceeded (429 error)
**Cause:** Used up free tier requests
**Solutions:**
1. ⏰ Wait 24 hours (free)
2. 💳 Enable billing (recommended, $300 free credits)
3. 🔑 Use different API key (if you have multiple accounts)
4. 📉 Reduce usage (generate fewer quizzes)

**Recommended:** Enable billing to get $300 free credits and higher quotas.

**Quick Fix:** Wait 24 hours for quota reset.

---

**Status:** Code is working perfectly! Just need more quota.

**Next Step:** Enable billing at https://console.cloud.google.com/billing or wait 24 hours.
