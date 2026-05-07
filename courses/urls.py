from django.urls import path
from . import views
from . import quiz_views
from . import review_views
from .submit_for_approval_view import submit_course_for_approval
from .test_ai_view import test_ai_api

urlpatterns = [
    # Diagnostic endpoint
    path('test-ai-api/', test_ai_api, name='test_ai_api'),
    
    # Student views - Support both slug and ID
    path('course/<int:course_id>/', views.course_detail_by_id, name='course_detail_by_id'),
    path('course/<slug:slug>/', views.course_detail, name='course_detail'),
    path('course/<slug:slug>/enroll/', views.enroll_course, name='enroll_course'),
    path('course/<slug:slug>/lesson/<int:lesson_id>/', views.lesson_view, name='lesson_view'),
    path('lesson/<int:lesson_id>/complete/', views.mark_lesson_complete, name='mark_lesson_complete'),
    
    # Review views
    path('course/<int:course_id>/review/', review_views.submit_review, name='submit_review'),
    path('course/<int:course_id>/reviews/', review_views.course_reviews, name='course_reviews'),
    path('review/<int:review_id>/delete/', review_views.delete_review, name='delete_review'),
    path('reviews/my/', review_views.my_reviews, name='my_reviews'),
    path('course/<int:course_id>/quick-review/', review_views.quick_review_ajax, name='quick_review_ajax'),
    
    # Instructor views
    path('create/', views.create_course, name='create_course'),
    path('<int:course_id>/curriculum/', views.manage_curriculum, name='manage_curriculum'),
    path('<int:course_id>/edit/', views.edit_course, name='edit_course'),
    path('<int:course_id>/delete/', views.delete_course, name='delete_course'),
    path('<int:course_id>/publish/', views.publish_course, name='publish_course'),
    path('<int:course_id>/submit-for-approval/', submit_course_for_approval, name='submit_course_for_approval'),
    path('<int:course_id>/lesson/add/', views.add_lesson, name='add_lesson'),
    path('lesson/<int:lesson_id>/edit/', views.edit_lesson, name='edit_lesson'),
    path('lesson/<int:lesson_id>/delete/', views.delete_lesson, name='delete_lesson'),
    
    # Quiz views - Instructor
    path('lesson/<int:lesson_id>/quiz/create/', quiz_views.create_quiz, name='create_quiz'),
    path('quiz/<int:quiz_id>/questions/', quiz_views.manage_quiz_questions, name='manage_quiz_questions'),
    path('quiz/<int:quiz_id>/question/add/', quiz_views.add_question, name='add_question'),
    path('question/<int:question_id>/edit/', quiz_views.edit_question, name='edit_question'),
    path('question/<int:question_id>/delete/', quiz_views.delete_question, name='delete_question'),
    path('quiz/<int:quiz_id>/analytics/', quiz_views.quiz_analytics, name='quiz_analytics'),
    path('lesson/<int:lesson_id>/quiz/generate-ai/', quiz_views.generate_quiz_ai, name='generate_quiz_ai'),
    path('lesson/<int:lesson_id>/quiz/generate-ai-async/', quiz_views.generate_quiz_ai_async, name='generate_quiz_ai_async'),
    path('lesson/<int:lesson_id>/quiz/check-generation-status/', quiz_views.check_quiz_generation_status, name='check_quiz_generation_status'),
    path('quiz/<int:quiz_id>/review-ai/', quiz_views.review_ai_quiz, name='review_ai_quiz'),
    
    # PDF extraction capabilities
    path('pdf/check-capabilities/', quiz_views.check_pdf_capabilities, name='check_pdf_capabilities'),
    path('lesson/<int:lesson_id>/pdf/test-extraction/', quiz_views.test_pdf_extraction, name='test_pdf_extraction'),
    
    # Quiz views - Student
    path('lesson/<int:lesson_id>/quiz/take/', quiz_views.take_quiz, name='take_quiz'),
    path('quiz/attempt/<int:attempt_id>/results/', quiz_views.quiz_results, name='quiz_results'),
    
    # Quiz views - Instructor (View Student Answers)
    path('quiz/attempt/<int:attempt_id>/view-answers/', quiz_views.view_student_answers, name='view_student_answers'),
    
    # Certificate views
    path('certificate/<int:certificate_id>/', views.view_certificate, name='view_certificate'),
    path('certificates/', views.student_certificates, name='student_certificates'),
    
    # Legacy certificate URLs (for compatibility)
    path('certificate/<int:certificate_id>/view/', quiz_views.view_certificate, name='view_certificate_legacy'),
    path('certificate/<int:certificate_id>/download/', quiz_views.download_certificate, name='download_certificate'),
    
    # AI Quiz Generation API
    path('lesson/<int:lesson_id>/quiz/generate-ai-api/', views.generate_ai_quiz_api, name='generate_ai_quiz_api'),
    path('lesson/<int:lesson_id>/quiz/debug/', views.debug_quiz_generation, name='debug_quiz_generation'),
    path('quiz/<int:quiz_id>/view/', views.view_quiz_questions, name='view_quiz_questions'),
    
    # Debug view (remove in production)
    path('debug/', views.debug_courses, name='debug_courses'),
]
