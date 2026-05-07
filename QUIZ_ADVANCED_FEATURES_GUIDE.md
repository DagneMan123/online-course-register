# Quiz Advanced Features Guide

## Overview
This guide covers two advanced features added to the Quiz Analytics system:
1. **Teacher's Feedback Box** - Instructors can provide personalized feedback on quiz attempts
2. **Time Spent per Question** - Track and display how long students spend on each question

---

## Feature 1: Teacher's Feedback Box

### Description
Instructors can provide personalized, written feedback for each student's quiz attempt. The feedback is saved via AJAX without page reload and displayed in a professional, modern interface.

### Database Changes

**Model:** `QuizAttempt` (courses/models.py)

**New Field:**
```python
teacher_feedback = models.TextField(
    blank=True,
    null=True,
    help_text='Instructor feedback on this quiz attempt'
)
```

### Backend Implementation

#### View Function
**File:** `accounts/views.py`

**Function:** `save_quiz_feedback(request, attempt_id)`

**Features:**
- AJAX endpoint for saving feedback
- Validates instructor owns the course
- Returns JSON response with success/error status
- Uses `@login_required` and `@instructor_required` decorators

**URL Pattern:**
```python
path('instructor/quiz-attempt/<int:attempt_id>/save-feedback/', 
     views.save_quiz_feedback, 
     name='save_quiz_feedback')
```

### Frontend Implementation

#### UI Components

**Location:** `templates/accounts/instructor/quiz_drilldown.html`

**Feedback Box Features:**
- Professional gradient background (#f0f9ff to #e0f2fe)
- Inter font family for consistency
- Auto-expanding textarea
- Real-time save status indicators
- Smooth animations and transitions

**CSS Classes:**
- `.feedback-box` - Main container with gradient background
- `.feedback-textarea` - Styled textarea with focus effects
- `.save-feedback-btn` - Modern gradient button with hover effects
- `.feedback-status` - Success/error message display

#### JavaScript Functionality

**Function:** `saveFeedback(attemptId)`

**Features:**
- Fetches feedback text from textarea
- Sends POST request with CSRF token
- Disables button during save
- Shows success/error messages
- Auto-clears success message after 3 seconds

**AJAX Request:**
```javascript
fetch(`/instructor/quiz-attempt/${attemptId}/save-feedback/`, {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCookie('csrftoken')
    },
    body: JSON.stringify({ feedback: feedback })
})
```

### Usage Instructions

#### For Instructors:

1. Navigate to **Analytics Dashboard**
2. Click **View Details** on a student's quiz performance
3. Scroll to any quiz card
4. Find the **Instructor Feedback** section (blue gradient box)
5. Type your feedback in the textarea
6. Click **Save Feedback** button
7. See success confirmation message

#### Feedback Best Practices:

- **Be Specific:** Reference particular questions or concepts
- **Be Constructive:** Focus on improvement areas
- **Be Encouraging:** Acknowledge what they did well
- **Be Actionable:** Suggest specific study resources or practice areas

**Example Feedback:**
```
Great job on questions 1-5! You have a solid understanding of the basics.

For questions 6-8, I noticed you struggled with the advanced concepts. 
I recommend reviewing the lesson video at timestamp 15:30 where I explain 
this topic in detail.

Keep up the good work! You're making excellent progress.
```

---

## Feature 2: Time Spent per Question

### Description
Automatically tracks how long students spend on each quiz question and displays this data to instructors in the drill-down view.

### Database Changes

**Model:** `StudentAnswer` (courses/models.py)

**New Field:**
```python
time_spent = models.PositiveIntegerField(
    default=0,
    help_text='Time spent on this question in seconds'
)
```

### Backend Implementation

#### Quiz Submission Update
**File:** `courses/quiz_views.py`

**Function:** `take_quiz(request, lesson_id)`

**Changes:**
- Extracts time data from POST request
- Saves time_spent for each StudentAnswer
- Handles invalid time values gracefully

**Code Addition:**
```python
time_spent = request.POST.get(f'question_{question.id}_time', 0)
try:
    time_spent = int(time_spent)
except (ValueError, TypeError):
    time_spent = 0

StudentAnswer.objects.create(
    attempt=attempt,
    question=question,
    selected_option=selected_option,
    is_correct=is_correct,
    time_spent=time_spent  # New field
)
```

### Frontend Implementation

#### Time Tracking JavaScript

**Location:** `templates/courses/take_quiz.html`

**Tracking Methods:**

1. **Focus Tracking:** Starts timer when student clicks on a question
2. **Scroll Tracking:** Uses Intersection Observer API to detect visible questions
3. **Automatic Submission:** Adds hidden inputs with time data before form submit

**Key Variables:**
```javascript
const questionTimes = {};  // Stores time per question
let currentQuestionId = null;  // Currently active question
let questionStartTime = null;  // Timestamp when question became active
```

**Functions:**

1. **`startQuestionTimer(questionName)`**
   - Saves time for previous question
   - Starts tracking new question
   - Records current timestamp

2. **`stopQuestionTimer()`**
   - Calculates elapsed time
   - Adds to question's total time
   - Resets timer variables

3. **Form Submit Handler**
   - Stops current timer
   - Creates hidden inputs for each question's time
   - Submits form with time data

**Intersection Observer:**
```javascript
const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            const firstInput = entry.target.querySelector('.question-input');
            if (firstInput) {
                const questionName = firstInput.getAttribute('name');
                startQuestionTimer(questionName);
            }
        }
    });
}, { threshold: 0.5 });
```

#### Time Display in Drill-down

**Location:** `templates/accounts/instructor/quiz_drilldown.html`

**Display Component:**
```html
{% if answer.time_spent > 0 %}
    <span class="time-spent-badge">
        <i class="bi bi-stopwatch"></i>
        {{ answer.time_spent }}s
    </span>
{% endif %}
```

**CSS Styling:**
- Gradient background (yellow/amber)
- Stopwatch icon
- Positioned next to correct/wrong badge
- Responsive design

### Usage Instructions

#### For Students:
- **Automatic:** Time tracking happens automatically
- **No Action Required:** Just take the quiz normally
- **Privacy:** Time data helps instructors understand difficulty

#### For Instructors:
- **View Time Data:** Check drill-down page for each question
- **Identify Difficult Questions:** Long times may indicate confusion
- **Improve Content:** Use data to enhance lessons

### Analytics Insights

**What Time Data Reveals:**

1. **Question Difficulty**
   - Long times = difficult or confusing questions
   - Very short times = too easy or guessing

2. **Student Engagement**
   - Consistent times = careful reading
   - Erratic times = rushing or distraction

3. **Content Quality**
   - If all students spend long time = unclear question
   - If fast times with wrong answers = need better explanation

**Recommended Actions:**

| Time Pattern | Possible Issue | Action |
|-------------|---------------|---------|
| >120s on simple question | Confusing wording | Rewrite question |
| <10s on complex question | Students guessing | Add more context |
| High variance across students | Mixed understanding | Review lesson content |
| Consistently high times | Too difficult | Break into smaller concepts |

---

## Migration Instructions

### Step 1: Create Migration
```bash
python manage.py makemigrations courses
```

**Or use the provided migration file:**
`courses/migrations/0030_add_feedback_and_time_tracking.py`

### Step 2: Apply Migration
```bash
python manage.py migrate courses
```

### Step 3: Verify Changes
```bash
python manage.py shell
```

```python
from courses.models import QuizAttempt, StudentAnswer

# Check QuizAttempt has teacher_feedback field
attempt = QuizAttempt.objects.first()
print(hasattr(attempt, 'teacher_feedback'))  # Should be True

# Check StudentAnswer has time_spent field
answer = StudentAnswer.objects.first()
print(hasattr(answer, 'time_spent'))  # Should be True
```

---

## Design Specifications

### Color Scheme

**Feedback Box:**
- Background: Linear gradient #f0f9ff to #e0f2fe (light blue)
- Border: #3b82f6 (blue)
- Text: #1e293b (dark slate)
- Button: Linear gradient #3b82f6 to #2563eb (blue)

**Time Badge:**
- Background: Linear gradient #fef3c7 to #fde68a (yellow/amber)
- Border: #fbbf24 (amber)
- Text: #92400e (brown)
- Icon: Stopwatch (bi-stopwatch)

### Typography

**Font Family:** Inter (consistent with EduFlow dashboard)

**Font Sizes:**
- Feedback heading: 1rem (16px), weight 700
- Feedback textarea: 0.9375rem (15px)
- Button text: 0.9375rem (15px), weight 600
- Time badge: 0.8125rem (13px), weight 600
- Status messages: 0.875rem (14px), weight 500

### Spacing

**Feedback Box:**
- Padding: 1.5rem (24px)
- Margin top: 1.5rem (24px)
- Border radius: 12px
- Border width: 2px

**Time Badge:**
- Padding: 0.375rem 0.75rem (6px 12px)
- Border radius: 6px
- Gap between icon and text: 0.375rem (6px)

### Animations

**Button Hover:**
```css
transform: translateY(-1px);
box-shadow: 0 4px 12px rgba(59, 130, 246, 0.4);
```

**Textarea Focus:**
```css
border-color: #3b82f6;
box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
```

---

## Testing Checklist

### Teacher Feedback Feature

- [ ] Feedback box appears on drill-down page
- [ ] Textarea accepts text input
- [ ] Save button is clickable
- [ ] AJAX request sends correctly
- [ ] Success message appears after save
- [ ] Feedback persists after page reload
- [ ] Only course instructor can save feedback
- [ ] Error handling works for network issues
- [ ] Button disables during save operation
- [ ] Existing feedback loads correctly

### Time Tracking Feature

- [ ] Time tracking starts when quiz loads
- [ ] Timer switches when scrolling to new question
- [ ] Timer switches when clicking on question
- [ ] Time data submits with quiz answers
- [ ] Time saves to database correctly
- [ ] Time displays in drill-down view
- [ ] Time badge shows correct seconds
- [ ] Time badge only shows if time > 0
- [ ] Multiple attempts track time separately
- [ ] Timer stops on form submission

---

## Troubleshooting

### Common Issues

**Issue:** Feedback doesn't save
**Solution:** 
- Check browser console for JavaScript errors
- Verify CSRF token is present
- Confirm instructor owns the course
- Check network tab for 403/404 errors

**Issue:** Time tracking not working
**Solution:**
- Verify JavaScript is enabled
- Check console for Intersection Observer errors
- Ensure hidden inputs are created on submit
- Verify POST data includes time fields

**Issue:** Migration fails
**Solution:**
```bash
# Reset migrations if needed
python manage.py migrate courses zero
python manage.py migrate courses
```

**Issue:** Time shows as 0 for all questions
**Solution:**
- Check if JavaScript timer is running
- Verify form submission includes time data
- Check quiz_views.py processes time_spent field
- Ensure StudentAnswer model has time_spent field

---

## Future Enhancements

### Potential Improvements:

1. **Feedback Templates**
   - Pre-written feedback snippets
   - Common suggestions library
   - Auto-complete for frequent phrases

2. **Time Analytics Dashboard**
   - Average time per question across all students
   - Time distribution charts
   - Identify outlier questions

3. **Student Feedback View**
   - Allow students to see instructor feedback
   - Notification when feedback is added
   - Reply/question feature

4. **Advanced Time Tracking**
   - Track time spent reviewing results
   - Measure time between attempts
   - Idle time detection

5. **Bulk Feedback**
   - Apply same feedback to multiple students
   - Feedback templates per quiz
   - AI-assisted feedback suggestions

---

## API Reference

### Save Feedback Endpoint

**URL:** `/instructor/quiz-attempt/<attempt_id>/save-feedback/`

**Method:** POST

**Headers:**
```
Content-Type: application/json
X-CSRFToken: <csrf_token>
```

**Request Body:**
```json
{
    "feedback": "Your feedback text here..."
}
```

**Success Response:**
```json
{
    "success": true,
    "message": "Feedback saved successfully",
    "feedback": "Your feedback text here..."
}
```

**Error Response:**
```json
{
    "success": false,
    "error": "Error message here"
}
```

**Status Codes:**
- 200: Success
- 400: Invalid JSON data
- 403: Permission denied
- 404: Attempt not found
- 405: Invalid request method
- 500: Server error

---

## Support

For issues or questions:
1. Check Django logs for backend errors
2. Check browser console for JavaScript errors
3. Verify database migrations are applied
4. Test with different browsers
5. Review this documentation

---

**Last Updated:** May 7, 2026
**Feature Version:** 1.0
**Status:** ✅ Complete and Ready for Production
