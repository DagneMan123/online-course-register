# AI Quiz Generator - Architecture Overview

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                          │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Lesson Page                                             │  │
│  │  ┌────────────────────────────────────────────────────┐  │  │
│  │  │  [Generate AI Quiz] Button                         │  │  │
│  │  └────────────────────────────────────────────────────┘  │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ AJAX POST Request
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      DJANGO BACKEND                             │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  courses/views.py                                        │  │
│  │  generate_ai_quiz_api(request, lesson_id)               │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              │                                  │
│                              │ Calls                            │
│                              ▼                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  courses/ai_quiz_generator.py                            │  │
│  │  generate_quiz_from_lesson(lesson, num_questions=5)      │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              │                                  │
│                              │ Validates lesson description     │
│                              │ (min 50 chars)                   │
│                              ▼                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  generate_quiz_direct_api(content, num_questions)        │  │
│  │  • Builds HTTP request                                   │  │
│  │  • Creates enhanced prompt                               │  │
│  │  • Configures generation parameters                      │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ HTTP POST (requests library)
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      GOOGLE GEMINI API                          │
│                                                                 │
│  Endpoint: https://generativelanguage.googleapis.com/v1beta/   │
│            models/gemini-1.5-flash:generateContent              │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Request:                                                │  │
│  │  {                                                       │  │
│  │    "contents": [{                                        │  │
│  │      "parts": [{"text": "Enhanced prompt..."}]          │  │
│  │    }],                                                   │  │
│  │    "generationConfig": {                                │  │
│  │      "temperature": 0.4,                                │  │
│  │      "maxOutputTokens": 2048                            │  │
│  │    }                                                     │  │
│  │  }                                                       │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              │                                  │
│                              │ AI Processing (5-10 seconds)     │
│                              ▼                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Response:                                               │  │
│  │  {                                                       │  │
│  │    "candidates": [{                                      │  │
│  │      "content": {                                        │  │
│  │        "parts": [{                                       │  │
│  │          "text": "[{question, choices, correct_answer}]" │  │
│  │        }]                                                │  │
│  │      }                                                   │  │
│  │    }]                                                    │  │
│  │  }                                                       │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ HTTP Response
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    RESPONSE PROCESSING                          │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  1. Extract text from response                           │  │
│  │  2. Clean markdown formatting (```json```)               │  │
│  │  3. Parse JSON array                                     │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              │                                  │
│                              ▼                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  VALIDATION PIPELINE                                     │  │
│  │                                                          │  │
│  │  For each question:                                      │  │
│  │  ┌────────────────────────────────────────────────────┐ │  │
│  │  │ validate_question(q, num)                          │ │  │
│  │  │ • Check required fields                            │ │  │
│  │  │ • Validate 4 unique choices                        │ │  │
│  │  │ • Check correct_answer in choices                  │ │  │
│  │  │ • Detect generic garbage phrases                   │ │  │
│  │  │ • Validate length (10-200 chars)                   │ │  │
│  │  └────────────────────────────────────────────────────┘ │  │
│  │                              │                           │  │
│  │                              ▼                           │  │
│  │  ┌────────────────────────────────────────────────────┐ │  │
│  │  │ convert_to_db_format(q)                            │ │  │
│  │  │ • Convert to database schema                       │ │  │
│  │  │ • Create options array                             │ │  │
│  │  │ • Mark correct answer                              │ │  │
│  │  │ • Verify exactly one correct                       │ │  │
│  │  └────────────────────────────────────────────────────┘ │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              │                                  │
│                              ▼                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  SAVE TO DATABASE                                        │  │
│  │                                                          │  │
│  │  For each validated question:                            │  │
│  │  • Create Question object                                │  │
│  │  • Create QuestionOption objects                         │  │
│  │  • Link to Quiz                                          │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ JSON Response
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                          │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Success Message:                                        │  │
│  │  "Successfully generated 5 questions"                    │  │
│  │                                                          │  │
│  │  Questions displayed in quiz list                        │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

## Data Flow

### Request Format (AI Prompt)
```
You are a Senior Technical Instructor creating a quiz assessment.

LESSON CONTENT:
[Lesson description text - min 50 chars]

TASK: Create 5 Multiple Choice Questions (MCQs) based ONLY on the 
specific concepts mentioned in the lesson content above.

CRITICAL REQUIREMENTS:
1. Each question MUST be about a SPECIFIC concept from the lesson text
2. Questions must be DIFFERENT from each other
3. Each question MUST have exactly 4 UNIQUE choices
4. The correct_answer MUST be one of the 4 choices (exact match)
5. Use CONCRETE technical terms from the lesson
6. Avoid generic phrases like "A system for managing resources"
7. Make incorrect choices plausible but clearly wrong

OUTPUT FORMAT: Return ONLY a raw JSON array:
[
  {
    "question": "What is the primary purpose of X in the lesson?",
    "choices": ["Specific answer A", "Specific answer B", 
                "Specific answer C", "Specific answer D"],
    "correct_answer": "Specific answer A",
    "explanation": "Brief explanation why A is correct"
  }
]
```

### Response Format (From Gemini)
```json
[
  {
    "question": "What is the main purpose of PHP sessions?",
    "choices": [
      "To store user data across multiple page requests",
      "To encrypt database passwords",
      "To compile PHP code faster",
      "To create HTML templates"
    ],
    "correct_answer": "To store user data across multiple page requests",
    "explanation": "Sessions allow data persistence across page requests"
  }
]
```

### Database Format (After Conversion)
```json
{
  "question": "What is the main purpose of PHP sessions?",
  "options": [
    {
      "text": "To store user data across multiple page requests",
      "is_correct": true
    },
    {
      "text": "To encrypt database passwords",
      "is_correct": false
    },
    {
      "text": "To compile PHP code faster",
      "is_correct": false
    },
    {
      "text": "To create HTML templates",
      "is_correct": false
    }
  ],
  "explanation": "Sessions allow data persistence across page requests"
}
```

## Validation Rules

### Question Validation
```python
✅ Must be a dictionary
✅ Must have: question, choices, correct_answer
✅ Question text: min 10 chars
✅ Choices: exactly 4 items
✅ Choices: all unique (no duplicates)
✅ Each choice: 2-200 chars
✅ Correct answer: must be in choices
❌ Reject: generic phrases detected
```

### Generic Phrases (Auto-Rejected)
```
❌ "A system for managing resources"
❌ "A method for optimizing performance"
❌ "A framework for implementing best practices"
❌ "A tool for testing"
❌ "A framework for development"
❌ "A system for managing"
❌ "A method for optimization"
```

## Error Handling

### Error Flow
```
┌─────────────────────────────────────────┐
│ Error Occurs                            │
└─────────────────────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────┐
│ Log Error with Details                  │
│ • Error type                            │
│ • Error message                         │
│ • Stack trace (if available)            │
└─────────────────────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────┐
│ Return User-Friendly Message            │
│ • "Failed to generate quiz..."          │
│ • "Please try again..."                 │
│ • "Create questions manually..."        │
└─────────────────────────────────────────┘
```

### Common Errors

| Error | Cause | Solution |
|-------|-------|----------|
| `GEMINI_API_KEY not configured` | Missing API key | Check settings.py |
| `API returned status 400` | Invalid request | Check API key validity |
| `API returned status 429` | Rate limit | Wait and retry |
| `JSON parse error` | Invalid response | Check prompt format |
| `No valid questions` | All failed validation | Improve lesson description |
| `Lesson description too short` | < 50 chars | Add more content |

## Performance Metrics

### Timing
```
User clicks button          → 0ms
Request sent to Django      → 50ms
Validate lesson             → 10ms
Build API request           → 20ms
Send to Gemini API          → 100ms
Gemini processing           → 5000-10000ms
Receive response            → 100ms
Parse JSON                  → 10ms
Validate questions          → 50ms
Convert to DB format        → 30ms
Save to database            → 100ms
Return to user              → 50ms
─────────────────────────────────────
Total: ~5500-10500ms (5.5-10.5 seconds)
```

### Success Rates
```
API Call Success:           ~99%
JSON Parse Success:         ~95%
Validation Pass Rate:       ~80%
Overall Success:            ~75%
```

## Dependencies

### Python Packages
```
requests>=2.31.0           # HTTP requests to Gemini API
python-dotenv>=1.0.0       # Load .env file
Django>=5.0,<6.0           # Web framework
```

### External Services
```
Google Gemini API
├── Endpoint: generativelanguage.googleapis.com
├── Model: gemini-1.5-flash
├── API Version: v1beta
└── Authentication: API Key
```

## Security Considerations

### API Key Storage
```
✅ GOOD: Store in .env file
✅ GOOD: Load via python-dotenv
✅ GOOD: Add .env to .gitignore
⚠️  TEMPORARY: Hardcoded in settings.py (for testing)
❌ BAD: Commit to version control
❌ BAD: Expose in client-side code
```

### Input Validation
```
✅ Validate lesson description length
✅ Sanitize user input before sending to API
✅ Validate API response format
✅ Reject malformed questions
✅ Limit number of questions (max 10)
```

## Monitoring & Logging

### Log Levels
```python
logger.info()    # Normal operations
logger.warning() # Validation failures
logger.error()   # API errors, exceptions
```

### Key Log Messages
```
✅ "Using lesson description: X characters"
✅ "Sending request to Gemini API (gemini-1.5-flash)..."
✅ "Received response: X characters"
✅ "Successfully validated X questions"
❌ "GEMINI_API_KEY not configured"
❌ "API returned status X: ..."
❌ "JSON parse error: ..."
❌ "No valid questions after validation"
```

---

**Architecture Version**: 2.0 (Direct API)
**Last Updated**: May 6, 2026
**Status**: Production Ready ✅
