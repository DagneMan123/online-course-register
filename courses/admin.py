from django.contrib import admin
from .models import (
    Category, Course, Lesson, Enrollment, LessonProgress, Quiz, Question, 
    QuestionOption, QuizAttempt, StudentAnswer, Certificate, ModerationFlag
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at')
    search_fields = ('name',)
    ordering = ('name',)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'instructor', 'category', 'status', 'price_type', 'student_count', 'created_at')
    list_filter = ('status', 'price_type', 'category', 'created_at')
    search_fields = ('title', 'description', 'instructor__username')
    readonly_fields = ('slug', 'created_at', 'updated_at')
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'slug', 'description', 'instructor', 'category')
        }),
        ('Media', {
            'fields': ('thumbnail',)
        }),
        ('Pricing', {
            'fields': ('price_type', 'price')
        }),
        ('Status', {
            'fields': ('status',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    ordering = ('-created_at',)


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'content_type', 'order', 'duration_minutes', 'created_at')
    list_filter = ('content_type', 'course', 'created_at')
    search_fields = ('title', 'course__title')
    ordering = ('course', 'order')


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('student', 'course', 'status', 'progress_percentage', 'enrolled_at')
    list_filter = ('status', 'enrolled_at')
    search_fields = ('student__username', 'course__title')
    readonly_fields = ('enrolled_at', 'completed_at')
    ordering = ('-enrolled_at',)


@admin.register(LessonProgress)
class LessonProgressAdmin(admin.ModelAdmin):
    list_display = ('student', 'lesson', 'is_completed', 'time_spent_minutes', 'updated_at')
    list_filter = ('is_completed', 'updated_at')
    search_fields = ('student__username', 'lesson__title')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-updated_at',)


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ('lesson', 'passing_score', 'shuffle_questions', 'is_active', 'question_count', 'created_at')
    list_filter = ('is_active', 'shuffle_questions', 'created_at')
    search_fields = ('lesson__title', 'lesson__course__title')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Quiz Information', {
            'fields': ('lesson', 'passing_score', 'shuffle_questions', 'is_active')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    ordering = ('-created_at',)


class QuestionOptionInline(admin.TabularInline):
    """Inline admin for question options"""
    model = QuestionOption
    extra = 1
    fields = ('text', 'is_correct', 'explanation', 'order')


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('text_preview', 'quiz', 'order', 'is_ai_generated', 'created_at')
    list_filter = ('is_ai_generated', 'quiz', 'created_at')
    search_fields = ('text', 'quiz__lesson__title')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [QuestionOptionInline]
    fieldsets = (
        ('Question Information', {
            'fields': ('quiz', 'text', 'order', 'is_ai_generated')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    ordering = ('quiz', 'order')
    
    def text_preview(self, obj):
        """Show preview of question text"""
        return obj.text[:50] + '...' if len(obj.text) > 50 else obj.text
    text_preview.short_description = 'Question'


@admin.register(QuestionOption)
class QuestionOptionAdmin(admin.ModelAdmin):
    list_display = ('text_preview', 'question', 'is_correct', 'order', 'created_at')
    list_filter = ('is_correct', 'created_at')
    search_fields = ('text', 'question__text')
    readonly_fields = ('created_at',)
    fieldsets = (
        ('Option Information', {
            'fields': ('question', 'text', 'is_correct', 'explanation', 'order')
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    ordering = ('question', 'order')
    
    def text_preview(self, obj):
        """Show preview of option text"""
        return obj.text[:50] + '...' if len(obj.text) > 50 else obj.text
    text_preview.short_description = 'Option'


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ('student', 'quiz', 'score', 'is_passed', 'attempted_at')
    list_filter = ('is_passed', 'attempted_at')
    search_fields = ('student__username', 'quiz__lesson__title')
    readonly_fields = ('attempted_at',)
    fieldsets = (
        ('Attempt Information', {
            'fields': ('student', 'quiz', 'score', 'is_passed')
        }),
        ('Timestamps', {
            'fields': ('attempted_at',),
            'classes': ('collapse',)
        }),
    )
    ordering = ('-attempted_at',)


@admin.register(StudentAnswer)
class StudentAnswerAdmin(admin.ModelAdmin):
    list_display = ('attempt', 'question', 'selected_option', 'is_correct')
    list_filter = ('is_correct',)
    search_fields = ('attempt__student__username', 'question__text')
    readonly_fields = ()
    fieldsets = (
        ('Answer Information', {
            'fields': ('attempt', 'question', 'selected_option', 'is_correct')
        }),
    )
    ordering = ('-attempt__attempted_at',)



@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ('student', 'course', 'certificate_number', 'issued_at')
    list_filter = ('issued_at', 'course')
    search_fields = ('student__username', 'course__title', 'certificate_number')
    readonly_fields = ('certificate_number', 'issued_at')
    fieldsets = (
        ('Certificate Information', {
            'fields': ('student', 'course', 'enrollment', 'certificate_number')
        }),
        ('Timestamps', {
            'fields': ('issued_at',),
            'classes': ('collapse',)
        }),
    )
    ordering = ('-issued_at',)


@admin.register(ModerationFlag)
class ModerationFlagAdmin(admin.ModelAdmin):
    list_display = ('course', 'moderator', 'reason', 'action_type', 'is_resolved', 'created_at')
    list_filter = ('reason', 'action_type', 'is_resolved', 'created_at')
    search_fields = ('course__title', 'moderator__username', 'notes')
    readonly_fields = ('created_at', 'resolved_at')
    fieldsets = (
        ('Flag Information', {
            'fields': ('course', 'moderator', 'reason', 'action_type')
        }),
        ('Details', {
            'fields': ('notes', 'is_resolved')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'resolved_at'),
            'classes': ('collapse',)
        }),
    )
    ordering = ('-created_at',)
    
    def get_readonly_fields(self, request, obj=None):
        """Make certain fields readonly after creation"""
        readonly_fields = list(super().get_readonly_fields(request, obj))
        
        if obj:  # Editing existing flag
            readonly_fields.extend(['course', 'moderator', 'reason'])
        
        return readonly_fields
