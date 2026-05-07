# Quiz and Certificate System - Implementation Guide

## Overview
This document describes the Quiz and Certificate system implementation with a 70% passing grade requirement.

## System Logic

### 1. Quiz Scoring
- **Calculation**: Score = (Correct Answers / Total Questions) × 100
- **Passing Grade**: 70% or above
- **Failing Grade**: Below 70%

### 2. Quiz Results Display

#### If Student Passes (≥70%):
- ✅ Success icon and "Congratulations! You Passed!" message
- ✅ Shows the score percentage
- ✅ **"Download Certificate" button** appears (if course completed)
- ✅ "View Certificate" button to preview
- ✅ Student can retake for practice (optional)

#### If Student Fails (<70%):
- ❌ Failure icon and "Quiz Not Passed" message
- ❌ Shows the score percentage
- ❌ **"Retake Quiz" button** appears
- ❌ Message: "You need 70% or higher to pass and earn your certificate"
- ❌ No certificate download access

### 3. Security Implementation

#### Certificate Download Security:
```python
# Only students who passed (is_passed=True) can download certificates
# Security checks in download_certificate() function:

1. Verify certificate belongs to the requesting student
2. Check all quiz attempts for the course
3. Verify best attempt for each quiz is ≥ passing_score (70%)
4. If any quiz score is below 70%, deny access
5. Show error message and redirect to dashboard
```

#### Database Security:
- `is_passed` field in QuizAttempt model tracks pass/fail status
- Certificate model links to student and course
- Only students with `is_passed=True` can access certificates

### 4. Code Changes Made

#### File: `courses/quiz_views.py`

**take_quiz() function:**
```python
# Changed from 80% to 70% passing grade
passing_score = quiz.passing_score  # Default is 70%
is_passed = score_percentage >= passing_score
attempt.is_passed = is_passed
```

**download_certificate() function:**
```python
# Added security check
for quiz in course_quizzes:
    best_attempt = QuizAttempt.objects.filter(
        student=request.user,
        quiz=quiz
    ).aggregate(Max('score'))['score__max']
    
    if best_attempt is None or best_attempt < quiz.passing_score:
        # Deny access - student hasn't passed all quizzes
        messages.error(request, "Access denied...")
        return redirect('student_dashboard')
```

#### File: `templates/courses/quiz_results.html`

**Button Logic:**
```django
{% if attempt.is_passed %}
    <!-- Show Download Certificate button -->
    <a href="{% url 'download_certificate' certificate.id %}" class="btn btn-success btn-lg">
        <i class="bi bi-download"></i> Download Certificate
    </a>
{% else %}
    <!-- Show Retake Quiz button -->
    <a href="{% url 'take_quiz' lesson.id %}" class="btn btn-danger btn-lg">
        <i class="bi bi-arrow-clockwise"></i> Retake Quiz
    </a>
{% endif %}
```

## Testing Checklist

### Test Case 1: Student Passes Quiz (≥70%)
- [ ] Take quiz and answer enough questions correctly to score ≥70%
- [ ] Verify "Congratulations! You Passed!" message appears
- [ ] Verify score is displayed correctly
- [ ] Verify "Download Certificate" button appears
- [ ] Click "Download Certificate" and verify PDF downloads
- [ ] Verify certificate contains correct student name and course

### Test Case 2: Student Fails Quiz (<70%)
- [ ] Take quiz and answer questions to score <70%
- [ ] Verify "Quiz Not Passed" message appears
- [ ] Verify score is displayed correctly
- [ ] Verify "Retake Quiz" button appears
- [ ] Verify NO "Download Certificate" button
- [ ] Click "Retake Quiz" and verify quiz loads again

### Test Case 3: Security - Direct URL Access
- [ ] Student fails quiz (score <70%)
- [ ] Try to access certificate download URL directly
- [ ] Verify access is denied
- [ ] Verify error message appears
- [ ] Verify redirect to dashboard

### Test Case 4: Multiple Attempts
- [ ] Fail quiz first time (score <60%)
- [ ] Retake quiz and pass (score ≥70%)
- [ ] Verify "Download Certificate" button now appears
- [ ] Verify certificate can be downloaded

### Test Case 5: Edge Cases
- [ ] Test with exactly 70% score (should pass)
- [ ] Test with 69% score (should fail)
- [ ] Test with 100% score (should pass)
- [ ] Test with 0% score (should fail)

## Database Models

### QuizAttempt Model
```python
class QuizAttempt(models.Model):
    student = ForeignKey(User)
    quiz = ForeignKey(Quiz)
    score = PositiveIntegerField()  # 0-100
    is_passed = BooleanField()      # True if score >= passing_score
    attempted_at = DateTimeField()
```

### Quiz Model
```python
class Quiz(models.Model):
    lesson = OneToOneField(Lesson)
    passing_score = PositiveIntegerField(default=70)  # 70% default
    shuffle_questions = BooleanField(default=True)
    is_active = BooleanField(default=True)
```

### Certificate Model
```python
class Certificate(models.Model):
    student = ForeignKey(User)
    course = ForeignKey(Course)
    enrollment = ForeignKey(Enrollment)
    certificate_number = CharField(unique=True)
    issued_at = DateTimeField(auto_now_add=True)
```

## URL Patterns

```python
# Quiz URLs
path('lesson/<int:lesson_id>/quiz/', take_quiz, name='take_quiz'),
path('quiz/results/<int:attempt_id>/', quiz_results, name='quiz_results'),

# Certificate URLs
path('certificate/<int:certificate_id>/view/', view_certificate, name='view_certificate'),
path('certificate/<int:certificate_id>/download/', download_certificate, name='download_certificate'),
```

## User Flow Diagram

```
Student Takes Quiz
       ↓
Calculate Score (correct/total × 100)
       ↓
    Score ≥ 70%?
    ↙         ↘
  YES          NO
   ↓            ↓
Set            Set
is_passed=True is_passed=False
   ↓            ↓
Show           Show
"Download      "Retake
Certificate"   Quiz"
Button         Button
   ↓            ↓
Student        Student
Downloads      Retakes
Certificate    Quiz
```

## Security Features

1. **Authentication Required**: Only logged-in students can access quizzes
2. **Enrollment Verification**: Student must be enrolled in the course
3. **Certificate Ownership**: Certificate must belong to requesting student
4. **Passing Grade Verification**: All quizzes must be passed with ≥70%
5. **Database Integrity**: `is_passed` field prevents tampering
6. **URL Protection**: Direct URL access is blocked for failed students

## Troubleshooting

### Issue: Certificate button not appearing after passing
**Solution**: Check that:
- `attempt.is_passed` is True in database
- Certificate record exists for the student
- Course status is 'completed'

### Issue: Student can access certificate despite failing
**Solution**: Check that:
- Security checks in `download_certificate()` are working
- All quiz attempts are being checked
- `passing_score` field is set correctly (default 70)

### Issue: Wrong passing percentage
**Solution**: Check that:
- `quiz.passing_score` is set to 70 in database
- Calculation uses `quiz.passing_score` not hardcoded value
- `is_passed` logic: `score >= passing_score`

## Maintenance Notes

- Default passing score is 70% (configurable per quiz)
- Instructors can change passing score in quiz settings
- System supports multiple quiz attempts
- Best score is used for certificate eligibility
- Certificates are generated only after course completion

## Support

For issues or questions, contact the development team or refer to:
- Django Documentation: https://docs.djangoproject.com/
- Project README.md
- Code comments in quiz_views.py
