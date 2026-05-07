from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _

User = get_user_model()


class Category(models.Model):
    """Course categories for filtering and organization"""
    
    name = models.CharField(
        max_length=100,
        unique=True,
        help_text='Category name (e.g., Programming, Art, Business)'
    )
    description = models.TextField(
        blank=True,
        null=True,
        help_text='Category description'
    )
    icon = models.CharField(
        max_length=50,
        blank=True,
        default='folder',
        help_text='Bootstrap icon name'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Categories'
    
    def __str__(self):
        return self.name


class Course(models.Model):
    """Course model with instructor ownership and enrollment tracking"""
    
    STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('pending', 'Pending Approval'),
        ('published', 'Published'),
        ('rejected', 'Rejected'),
        ('archived', 'Archived'),
    )
    
    PRICE_TYPE_CHOICES = (
        ('free', 'Free'),
        ('paid', 'Paid'),
    )
    
    title = models.CharField(
        max_length=200,
        help_text='Course title'
    )
    slug = models.SlugField(
        unique=True,
        blank=True,
        help_text='URL-friendly course identifier'
    )
    description = models.TextField(
        help_text='Detailed course description'
    )
    instructor = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='courses',
        limit_choices_to={'role': 'instructor'},
        help_text='Course instructor'
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        related_name='courses',
        help_text='Course category'
    )
    thumbnail = models.ImageField(
        upload_to='course_thumbnails/',
        blank=True,
        null=True,
        help_text='Course thumbnail image'
    )
    price_type = models.CharField(
        max_length=10,
        choices=PRICE_TYPE_CHOICES,
        default='free',
        help_text='Free or paid course'
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0)],
        help_text='Course price (if paid)'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft',
        help_text='Course publication status'
    )
    rejection_reason = models.TextField(
        blank=True,
        null=True,
        help_text='Reason for rejection (visible to instructor)'
    )
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_courses',
        help_text='Admin who reviewed this course'
    )
    reviewed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When the course was last reviewed'
    )
    students = models.ManyToManyField(
        User,
        through='Enrollment',
        related_name='enrolled_courses',
        help_text='Students enrolled in this course'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['instructor', 'status']),
            models.Index(fields=['category']),
            models.Index(fields=['slug']),
        ]
    
    def __str__(self):
        return self.title
    
    def save(self, *args, **kwargs):
        """Auto-generate slug from title and ensure uniqueness"""
        if not self.slug:
            # Generate base slug from title
            base_slug = slugify(self.title)
            slug = base_slug
            counter = 1
            
            # Ensure slug is unique by appending number if needed
            while Course.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            
            self.slug = slug
        super().save(*args, **kwargs)
    
    @property
    def total_revenue(self):
        """Calculate total revenue from this course (instructor's share based on commission)"""
        if self.price_type == 'free':
            return 0
        
        # Get platform settings for commission percentage
        from accounts.models import PlatformSettings
        platform_settings = PlatformSettings.get_settings()
        commission_percentage = float(platform_settings.instructor_commission_percentage)
        
        # Calculate total sales
        total_sales = self.enrollment_set.filter(status='completed').count() * self.price
        
        # Calculate instructor's share
        instructor_revenue = total_sales * (commission_percentage / 100)
        
        return instructor_revenue
    
    @property
    def student_count(self):
        """Get total enrolled students for this course (all statuses)"""
        return self.enrollment_set.count()  # Count all enrollments regardless of status
    
    @property
    def lesson_count(self):
        """Get total lessons in course"""
        return self.lessons.count()
    
    @property
    def content_breakdown(self):
        """Get breakdown of content types in the course"""
        from django.db.models import Count
        breakdown = self.lessons.values('content_type').annotate(count=Count('content_type'))
        
        result = {'video': 0, 'pdf': 0, 'text': 0}
        for item in breakdown:
            result[item['content_type']] = item['count']
        
        return result
    
    @property
    def content_breakdown_display(self):
        """Get formatted content breakdown for display"""
        breakdown = self.content_breakdown
        parts = []
        
        if breakdown['video'] > 0:
            parts.append(f"{breakdown['video']} Video{'s' if breakdown['video'] != 1 else ''}")
        if breakdown['pdf'] > 0:
            parts.append(f"{breakdown['pdf']} PDF{'s' if breakdown['pdf'] != 1 else ''}")
        if breakdown['text'] > 0:
            parts.append(f"{breakdown['text']} Text{'s' if breakdown['text'] != 1 else ''}")
        
        return ' • '.join(parts) if parts else 'No content'
    
    @property
    def average_rating(self):
        """Calculate average rating from reviews"""
        try:
            from django.db.models import Avg
            avg_rating = self.reviews.aggregate(Avg('rating'))['rating__avg']
            return round(avg_rating, 1) if avg_rating else None
        except Exception:
            # Return None if Review table doesn't exist yet (before migration)
            return None
    
    @property
    def review_count(self):
        """Get total number of reviews"""
        try:
            return self.reviews.count()
        except Exception:
            # Return 0 if Review table doesn't exist yet (before migration)
            return 0
    
    def get_star_display(self):
        """Get star representation for average rating"""
        try:
            if self.average_rating:
                full_stars = int(self.average_rating)
                half_star = 1 if (self.average_rating - full_stars) >= 0.5 else 0
                empty_stars = 5 - full_stars - half_star
                return '★' * full_stars + ('☆' if half_star else '') + '☆' * empty_stars
            return 'No ratings yet'
        except Exception:
            # Return default message if Review table doesn't exist yet
            return 'No ratings yet'
    
    @property
    def is_flagged(self):
        """Check if course is currently flagged"""
        return self.status == 'flagged'
    
    @property
    def is_hidden(self):
        """Check if course is hidden from students"""
        return self.status == 'hidden'
    
    @property
    def is_visible_to_students(self):
        """Check if course is visible to students in catalog"""
        return self.status == 'published'
    
    @property
    def can_enroll(self):
        """Check if new students can enroll in this course"""
        return self.status == 'published'
    
    def get_active_flags(self):
        """Get unresolved moderation flags for this course"""
        try:
            return self.moderation_flags.filter(is_resolved=False)
        except Exception:
            # Return empty queryset if ModerationFlag table doesn't exist
            from django.db.models import QuerySet
            return QuerySet().none()
    
    def get_latest_flag(self):
        """Get the most recent unresolved flag"""
        try:
            return self.moderation_flags.filter(is_resolved=False).first()
        except Exception:
            return None
    
    def flag_for_review(self, moderator, reason, notes=None):
        """Flag this course for review"""
        self.status = 'flagged'
        self.save(update_fields=['status'])
        
        # Create moderation flag record
        try:
            flag = self.moderation_flags.create(
                moderator=moderator,
                reason=reason,
                action_type='flagged',
                notes=notes or ''
            )
            return flag
        except Exception:
            return None
    
    def hide_from_students(self, moderator, reason, notes=None):
        """Hide this course from students"""
        self.status = 'hidden'
        self.save(update_fields=['status'])
        
        # Create moderation flag record
        try:
            flag = self.moderation_flags.create(
                moderator=moderator,
                reason=reason,
                action_type='hidden',
                notes=notes or ''
            )
            return flag
        except Exception:
            return None
    
    def resolve_flags(self, moderator=None):
        """Resolve all flags by deleting ALL flag records and setting status to published"""
        try:
            # 1. Get ALL flags for this course (resolved and unresolved)
            all_flags = self.moderation_flags.all()
            total_count = all_flags.count()
            
            if total_count == 0:
                return 0
            
            # 2. DELETE ALL flag records for this course
            deleted_count = all_flags.delete()[0]
            
            # 3. EXPLICITLY set status to published
            self.status = 'published'
            
            # 4. FORCE save
            self.save()
            
            return deleted_count
        except Exception:
            return 0
    
    def resubmit_for_review(self):
        """Instructor resubmits flagged course for review"""
        if self.status == 'flagged':
            self.status = 'pending_review'
            self.save(update_fields=['status'])
            return True
        return False


class Lesson(models.Model):
    """Lesson model with multiple content types"""
    
    CONTENT_TYPE_CHOICES = (
        ('video', 'Video'),
        ('pdf', 'PDF'),
        ('text', 'Text/Markdown'),
    )
    
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='lessons',
        help_text='Parent course'
    )
    title = models.CharField(
        max_length=200,
        help_text='Lesson title'
    )
    description = models.TextField(
        blank=True,
        null=True,
        help_text='Lesson description'
    )
    order = models.PositiveIntegerField(
        default=0,
        help_text='Lesson order in course'
    )
    content_type = models.CharField(
        max_length=20,
        choices=CONTENT_TYPE_CHOICES,
        default='text',
        help_text='Type of lesson content'
    )
    video_url = models.URLField(
        blank=True,
        null=True,
        help_text='YouTube or Vimeo URL (automatically converted to embed format)'
    )
    video_file = models.FileField(
        upload_to='videos/',
        blank=True,
        null=True,
        help_text='Direct video file upload (MP4, WebM, OGG)'
    )
    pdf_file = models.FileField(
        upload_to='lesson_materials/',
        blank=True,
        null=True,
        help_text='PDF attachment'
    )
    text_content = models.TextField(
        blank=True,
        null=True,
        help_text='Markdown or HTML text content'
    )
    duration_minutes = models.PositiveIntegerField(
        default=0,
        help_text='Lesson duration in minutes'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['course', 'order']
        indexes = [
            models.Index(fields=['course', 'order']),
        ]
    
    def __str__(self):
        return f"{self.course.title} - {self.title}"
    
    def get_youtube_embed_url(self):
        """
        Extract YouTube video ID and return embed URL.
        Handles various YouTube URL formats:
        - https://www.youtube.com/watch?v=VIDEO_ID
        - https://youtu.be/VIDEO_ID
        - https://www.youtube.com/embed/VIDEO_ID
        - https://www.youtube-nocookie.com/embed/VIDEO_ID
        """
        import re
        
        if not self.video_url:
            return None
        
        # YouTube URL patterns
        youtube_patterns = [
            r'(?:https?:\/\/)?(?:www\.)?youtube\.com\/watch\?v=([a-zA-Z0-9_-]{11})',
            r'(?:https?:\/\/)?(?:www\.)?youtube\.com\/embed\/([a-zA-Z0-9_-]{11})',
            r'(?:https?:\/\/)?youtu\.be\/([a-zA-Z0-9_-]{11})',
            r'(?:https?:\/\/)?(?:www\.)?youtube-nocookie\.com\/embed\/([a-zA-Z0-9_-]{11})',
        ]
        
        # Try each pattern
        for pattern in youtube_patterns:
            match = re.search(pattern, self.video_url)
            if match:
                video_id = match.group(1)
                # Return privacy-enhanced embed URL
                return f"https://www.youtube-nocookie.com/embed/{video_id}"
        
        # If no YouTube pattern matches, check for Vimeo
        vimeo_pattern = r'(?:https?:\/\/)?(?:www\.)?vimeo\.com\/(\d+)'
        vimeo_match = re.search(vimeo_pattern, self.video_url)
        if vimeo_match:
            video_id = vimeo_match.group(1)
            return f"https://player.vimeo.com/video/{video_id}"
        
        # If already an embed URL, return as is
        if '/embed/' in self.video_url or 'player.vimeo.com' in self.video_url:
            return self.video_url
        
        # Return None if no valid video URL found
        return None
    
    def get_video_platform(self):
        """Detect video platform (YouTube or Vimeo)"""
        if not self.video_url:
            return None
        
        if 'youtube.com' in self.video_url or 'youtu.be' in self.video_url or 'youtube-nocookie.com' in self.video_url:
            return 'youtube'
        elif 'vimeo.com' in self.video_url:
            return 'vimeo'
        
        return 'unknown'
    
    def save(self, *args, **kwargs):
        """
        Save lesson with automatic URL conversion to embed format.
        Converts YouTube and Vimeo URLs to embed format before saving to database.
        """
        import re
        
        # Only convert if video_url is provided and not empty
        if self.video_url and self.video_url.strip():
            # YouTube URL patterns
            youtube_patterns = [
                r'(?:https?:\/\/)?(?:www\.)?youtube\.com\/watch\?v=([a-zA-Z0-9_-]{11})',
                r'(?:https?:\/\/)?youtu\.be\/([a-zA-Z0-9_-]{11})',
            ]
            
            # Try to match YouTube patterns
            converted = False
            for pattern in youtube_patterns:
                match = re.search(pattern, self.video_url)
                if match:
                    video_id = match.group(1)
                    # Convert to privacy-enhanced embed URL
                    self.video_url = f"https://www.youtube-nocookie.com/embed/{video_id}"
                    converted = True
                    break
            
            # If not YouTube, check for Vimeo
            if not converted:
                vimeo_pattern = r'(?:https?:\/\/)?(?:www\.)?vimeo\.com\/(\d+)'
                vimeo_match = re.search(vimeo_pattern, self.video_url)
                if vimeo_match:
                    video_id = vimeo_match.group(1)
                    # Convert to Vimeo embed URL
                    self.video_url = f"https://player.vimeo.com/video/{video_id}"
                    converted = True
            
            # If already an embed URL, leave it as is
            # (youtube-nocookie.com/embed/ or player.vimeo.com/video/)
        
        super().save(*args, **kwargs)


class Enrollment(models.Model):
    """Track student enrollment in courses"""
    
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('dropped', 'Dropped'),
    )
    
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='enrollments',
        limit_choices_to={'role': 'student'},
        help_text='Enrolled student'
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='enrollment_set',
        help_text='Enrolled course'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='active',
        help_text='Enrollment status'
    )
    progress_percentage = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text='Course completion percentage'
    )
    enrolled_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(
        blank=True,
        null=True,
        help_text='Course completion date'
    )
    
    @property
    def accuracy_score(self):
        """
        Calculate average accuracy score from all quiz attempts.
        Returns 0 if no attempts exist.
        """
        from .models import QuizAttempt
        attempts = QuizAttempt.objects.filter(
            student=self.student,
            quiz__lesson__course=self.course
        )
        
        if not attempts.exists():
            return 0
        
        total_score = sum(attempt.score for attempt in attempts)
        average = total_score / attempts.count()
        return int(average)
    
    @property
    def engagement_score(self):
        """
        Calculate engagement score based on:
        - Lesson completion rate
        - Quiz attempts
        - Time spent
        Returns 0-100
        """
        total_lessons = self.course.lessons.count()
        if total_lessons == 0:
            return 0
        
        # Lesson completion rate (0-100)
        completed_lessons = LessonProgress.objects.filter(
            student=self.student,
            lesson__course=self.course,
            is_completed=True
        ).count()
        lesson_completion_rate = int((completed_lessons / total_lessons) * 100)
        
        # Quiz attempt count (max 100 for 5+ attempts)
        from .models import QuizAttempt
        quiz_attempts = QuizAttempt.objects.filter(
            student=self.student,
            quiz__lesson__course=self.course
        ).count()
        quiz_engagement = min(quiz_attempts * 20, 100)
        
        # Average of both factors
        engagement = (lesson_completion_rate + quiz_engagement) / 2
        return int(engagement)
    
    @property
    def final_score(self):
        """
        Calculate final score with weighted formula:
        - 90% Accuracy Score
        - 10% Engagement Score
        
        CRITICAL: If accuracy is 0, final score MUST be 0
        """
        accuracy = self.accuracy_score
        
        # If accuracy is 0, final score is 0 (no certificate possible)
        if accuracy == 0:
            return 0
        
        engagement = self.engagement_score
        
        # Weighted calculation: 90% accuracy + 10% engagement
        final = (accuracy * 0.9) + (engagement * 0.1)
        return int(final)
    
    @property
    def is_eligible_for_certificate(self):
        """
        Check if student is eligible for certificate.
        Requirements:
        1. Course must be completed (all lessons done)
        2. Accuracy score must be >= 70%
        3. Final score must be >= 70%
        """
        # Must have completed all lessons
        if self.status != 'completed':
            return False
        
        # Accuracy must be at least 70%
        if self.accuracy_score < 70:
            return False
        
        # Final score must be at least 70%
        if self.final_score < 70:
            return False
        
        return True
    
    class Meta:
        unique_together = ('student', 'course')
        ordering = ['-enrolled_at']
        indexes = [
            models.Index(fields=['student', 'status']),
            models.Index(fields=['course', 'status']),
        ]
    
    def __str__(self):
        return f"{self.student.username} - {self.course.title}"


class LessonProgress(models.Model):
    """Track individual lesson completion by students"""
    
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='lesson_progress',
        help_text='Student'
    )
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name='progress_set',
        help_text='Lesson'
    )
    is_completed = models.BooleanField(
        default=False,
        help_text='Lesson completion status'
    )
    time_spent_minutes = models.PositiveIntegerField(
        default=0,
        help_text='Time spent on lesson'
    )
    completed_at = models.DateTimeField(
        blank=True,
        null=True,
        help_text='Completion timestamp'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('student', 'lesson')
        ordering = ['-updated_at']
    
    def __str__(self):
        return f"{self.student.username} - {self.lesson.title}"


class Quiz(models.Model):
    """Quiz model for lesson assessments and final exams"""
    
    QUIZ_TYPE_CHOICES = (
        ('lesson', 'Single Lesson'),
        ('final', 'Final Exam (All Lessons)'),
    )
    
    # Make lesson optional to support final exams
    lesson = models.OneToOneField(
        Lesson,
        on_delete=models.CASCADE,
        related_name='quiz',
        help_text='Associated lesson (null for final exams)',
        null=True,
        blank=True
    )
    
    # New field to link to course for final exams
    course = models.ForeignKey(
        'Course',
        on_delete=models.CASCADE,
        related_name='quizzes',
        help_text='Associated course',
        null=True,
        blank=True
    )
    
    # New field to track quiz type
    quiz_type = models.CharField(
        max_length=20,
        choices=QUIZ_TYPE_CHOICES,
        default='lesson',
        help_text='Type of quiz (single lesson or final exam)'
    )
    
    # New field to store multiple lessons for mixed quizzes
    lessons = models.ManyToManyField(
        Lesson,
        related_name='mixed_quizzes',
        blank=True,
        help_text='Lessons included in this quiz (for mixed quizzes)'
    )
    
    passing_score = models.PositiveIntegerField(
        default=70,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text='Minimum percentage required to pass'
    )
    max_attempts = models.PositiveIntegerField(
        default=3,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text='Maximum number of attempts allowed per student'
    )
    shuffle_questions = models.BooleanField(
        default=True,
        help_text='Randomize question order for each student'
    )
    is_active = models.BooleanField(
        default=True,
        help_text='Quiz is available for students'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        constraints = [
            # Ensure either lesson or course is set, but not both
            models.CheckConstraint(
                check=(
                    (models.Q(lesson__isnull=False) & models.Q(course__isnull=True)) |
                    (models.Q(lesson__isnull=True) & models.Q(course__isnull=False))
                ),
                name='quiz_lesson_or_course'
            )
        ]
    
    def __str__(self):
        if self.quiz_type == 'final':
            return f"Final Exam - {self.course.title}"
        else:
            return f"Quiz for {self.lesson.title}"
    
    @property
    def question_count(self):
        """Get total questions in quiz"""
        return self.questions.count()
    
    @property
    def average_score(self):
        """Calculate average score across all attempts"""
        attempts = self.attempts.filter(is_passed=True)
        if not attempts.exists():
            return 0
        return sum(a.score for a in attempts) / attempts.count()
    
    @property
    def get_title(self):
        """Get appropriate title based on quiz type"""
        if self.quiz_type == 'final':
            return f"Final Exam - {self.course.title}"
        elif self.lessons.count() > 1:
            return f"Mixed Quiz - {self.lessons.count()} Lessons"
        else:
            return f"Quiz - {self.lesson.title}"


class Question(models.Model):
    """Question model for quizzes"""
    
    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name='questions',
        help_text='Parent quiz'
    )
    text = models.TextField(
        help_text='Question text'
    )
    order = models.PositiveIntegerField(
        default=0,
        help_text='Question order in quiz'
    )
    is_ai_generated = models.BooleanField(
        default=False,
        help_text='Generated by AI'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['quiz', 'order']
        indexes = [
            models.Index(fields=['quiz', 'order']),
        ]
    
    def __str__(self):
        return f"Q{self.order}: {self.text[:50]}"


class QuestionOption(models.Model):
    """Answer options for questions"""
    
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='options',
        help_text='Parent question'
    )
    text = models.TextField(
        help_text='Option text'
    )
    is_correct = models.BooleanField(
        default=False,
        help_text='This is the correct answer'
    )
    explanation = models.TextField(
        blank=True,
        null=True,
        help_text='Explanation for why this is correct'
    )
    order = models.PositiveIntegerField(
        default=0,
        help_text='Option order'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['question', 'order']
        indexes = [
            models.Index(fields=['question', 'order']),
        ]
    
    def __str__(self):
        return f"{self.question.text[:30]} - {self.text[:30]}"
    
    def get_letter_display(self):
        """Get letter representation (A, B, C, D) based on order"""
        letters = ['A', 'B', 'C', 'D', 'E', 'F']
        return letters[self.order - 1] if self.order <= len(letters) else str(self.order)


class QuizAttempt(models.Model):
    """Track student quiz attempts"""
    
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='quiz_attempts',
        help_text='Student'
    )
    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name='attempts',
        help_text='Quiz'
    )
    score = models.PositiveIntegerField(
        help_text='Score percentage (0-100)'
    )
    is_passed = models.BooleanField(
        help_text='Whether student passed the quiz'
    )
    attempted_at = models.DateTimeField(auto_now_add=True)
    teacher_feedback = models.TextField(
        blank=True,
        null=True,
        help_text='Instructor feedback on this quiz attempt'
    )
    
    class Meta:
        ordering = ['-attempted_at']
        indexes = [
            models.Index(fields=['student', 'quiz']),
        ]
    
    def __str__(self):
        return f"{self.student.username} - {self.quiz.lesson.title} ({self.score}%)"


class StudentAnswer(models.Model):
    """Track individual student answers"""
    
    attempt = models.ForeignKey(
        QuizAttempt,
        on_delete=models.CASCADE,
        related_name='answers',
        help_text='Quiz attempt'
    )
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        help_text='Question'
    )
    selected_option = models.ForeignKey(
        QuestionOption,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text='Selected answer'
    )
    is_correct = models.BooleanField(
        help_text='Whether answer is correct'
    )
    time_spent = models.PositiveIntegerField(
        default=0,
        help_text='Time spent on this question in seconds'
    )
    
    class Meta:
        unique_together = ('attempt', 'question')
    
    def __str__(self):
        return f"{self.attempt.student.username} - Q{self.question.order}"


class Certificate(models.Model):
    """Student certificate for course completion"""
    
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='certificates',
        help_text='Student who earned certificate'
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='certificates',
        help_text='Course completed'
    )
    enrollment = models.OneToOneField(
        Enrollment,
        on_delete=models.CASCADE,
        related_name='certificate',
        help_text='Associated enrollment'
    )
    certificate_number = models.CharField(
        max_length=50,
        unique=True,
        help_text='Unique certificate number'
    )
    issued_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('student', 'course')
        ordering = ['-issued_at']
        indexes = [
            models.Index(fields=['student', 'course']),
            models.Index(fields=['issued_at']),
        ]
    
    def __str__(self):
        return f"Certificate - {self.student.username} - {self.course.title}"
    
    def save(self, *args, **kwargs):
        """Generate unique certificate number if not exists"""
        if not self.certificate_number:
            import uuid
            self.certificate_number = f"CERT-{uuid.uuid4().hex[:12].upper()}"
        super().save(*args, **kwargs)


class Wishlist(models.Model):
    """Student wishlist for saving courses"""
    
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='wishlist_items',
        limit_choices_to={'role': 'student'},
        help_text='Student who saved the course'
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='wishlisted_by',
        help_text='Course saved to wishlist'
    )
    added_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('student', 'course')
        ordering = ['-added_at']
        indexes = [
            models.Index(fields=['student', '-added_at']),
        ]
        verbose_name = 'Wishlist Item'
        verbose_name_plural = 'Wishlist Items'
    
    def __str__(self):
        return f"{self.student.username} - {self.course.title}"


class Review(models.Model):
    """Student reviews and ratings for courses"""
    
    RATING_CHOICES = (
        (1, '1 Star - Poor'),
        (2, '2 Stars - Fair'),
        (3, '3 Stars - Good'),
        (4, '4 Stars - Very Good'),
        (5, '5 Stars - Excellent'),
    )
    
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='reviews',
        limit_choices_to={'role': 'student'},
        help_text='Student who wrote the review'
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='reviews',
        help_text='Course being reviewed'
    )
    enrollment = models.OneToOneField(
        'Enrollment',
        on_delete=models.CASCADE,
        related_name='review',
        help_text='Associated enrollment (ensures student completed course)'
    )
    rating = models.PositiveIntegerField(
        choices=RATING_CHOICES,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text='Rating from 1 to 5 stars'
    )
    comment = models.TextField(
        blank=True,
        null=True,
        help_text='Optional review comment'
    )
    is_verified = models.BooleanField(
        default=True,
        help_text='Whether this review is verified (student completed course)'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('student', 'course')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['course', '-created_at']),
            models.Index(fields=['rating']),
        ]
        verbose_name = 'Course Review'
        verbose_name_plural = 'Course Reviews'
    
    def __str__(self):
        return f"{self.student.username} - {self.course.title} ({self.rating} stars)"
    
    def get_star_display(self):
        """Get star representation for rating"""
        return '★' * self.rating + '☆' * (5 - self.rating)
    
    def save(self, *args, **kwargs):
        """Ensure review is only for completed courses"""
        if self.enrollment.status != 'completed':
            raise ValueError("Reviews can only be submitted for completed courses")
        super().save(*args, **kwargs)


class ModerationFlag(models.Model):
    """Track moderation flags and actions on courses"""
    
    FLAG_REASONS = (
        ('low_quality', 'Low Quality Content'),
        ('inappropriate', 'Inappropriate Content'),
        ('spam', 'Spam or Misleading'),
        ('copyright', 'Copyright Violation'),
        ('offensive', 'Offensive Language'),
        ('other', 'Other'),
    )
    
    ACTION_TYPES = (
        ('flagged', 'Flagged for Review'),
        ('hidden', 'Hidden from Students'),
        ('resolved', 'Issue Resolved'),
        ('dismissed', 'Flag Dismissed'),
    )
    
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='moderation_flags',
        help_text='Course being moderated'
    )
    moderator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text='Admin who performed the moderation action'
    )
    reason = models.CharField(
        max_length=20,
        choices=FLAG_REASONS,
        help_text='Reason for flagging'
    )
    action_type = models.CharField(
        max_length=20,
        choices=ACTION_TYPES,
        default='flagged',
        help_text='Type of moderation action taken'
    )
    notes = models.TextField(
        blank=True,
        null=True,
        help_text='Additional notes from moderator'
    )
    is_resolved = models.BooleanField(
        default=False,
        help_text='Whether the issue has been resolved'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text='When the flag was created'
    )
    resolved_at = models.DateTimeField(
        blank=True,
        null=True,
        help_text='When the issue was resolved'
    )
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Moderation Flag')
        verbose_name_plural = _('Moderation Flags')
        indexes = [
            models.Index(fields=['course', 'is_resolved']),
            models.Index(fields=['moderator', 'created_at']),
            models.Index(fields=['action_type', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.course.title} - {self.get_reason_display()} ({self.get_action_type_display()})"
    
    @property
    def status_color_class(self):
        """Return CSS class for status color coding"""
        color_map = {
            'flagged': 'warning',
            'hidden': 'danger',
            'resolved': 'success',
            'dismissed': 'secondary',
        }
        return color_map.get(self.action_type, 'secondary')
    
    @property
    def status_icon(self):
        """Return Bootstrap icon for status"""
        icon_map = {
            'flagged': 'flag',
            'hidden': 'eye-slash',
            'resolved': 'check-circle',
            'dismissed': 'x-circle',
        }
        return icon_map.get(self.action_type, 'flag')
