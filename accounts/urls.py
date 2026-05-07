from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('', views.home_view, name='home'),
    
    # Student URLs
    path('dashboard/student/', views.student_dashboard, name='student_dashboard'),
    path('student/my-learning/', views.student_my_learning, name='student_my_learning'),
    path('student/course-catalog/', views.student_course_catalog, name='student_course_catalog'),
    path('student/certificates/', views.student_certificates, name='student_certificates'),
    path('student/wishlist/', views.student_wishlist, name='student_wishlist'),
    
    # Wishlist AJAX endpoints
    path('wishlist/toggle/<int:course_id>/', views.toggle_wishlist, name='toggle_wishlist'),
    path('wishlist/add/<int:course_id>/', views.add_to_wishlist, name='add_to_wishlist'),
    path('wishlist/remove/<int:course_id>/', views.remove_from_wishlist, name='remove_from_wishlist'),
    path('wishlist/check/<int:course_id>/', views.check_wishlist_status, name='check_wishlist_status'),
    
    # Instructor URLs
    path('dashboard/instructor/', views.instructor_dashboard, name='instructor_dashboard'),
    path('instructor/waiting-room/', views.instructor_waiting_room, name='instructor_waiting_room'),
    path('instructor/my-courses/', views.instructor_my_courses, name='instructor_my_courses'),
    path('instructor/analytics/', views.instructor_analytics, name='instructor_analytics'),
    path('instructor/analytics/export/', views.export_analytics_csv, name='export_analytics_csv'),
    path('instructor/analytics/export-quiz/', views.export_instructor_analytics, name='export_instructor_analytics'),
    path('instructor/analytics/quiz-drilldown/<int:student_id>/<int:course_id>/', views.quiz_drilldown, name='quiz_drilldown'),
    path('instructor/analytics/quiz-drilldown/<int:student_id>/<int:course_id>/export-pdf/', views.export_quiz_drilldown_pdf, name='export_quiz_drilldown_pdf'),
    path('instructor/quiz-attempt/<int:attempt_id>/save-feedback/', views.save_quiz_feedback, name='save_quiz_feedback'),
    path('instructor/export/performance-pdf/', views.export_quiz_performance_pdf, name='export_performance_pdf'),
    path('instructor/export/performance-excel/', views.export_quiz_performance_excel, name='export_performance_excel'),
    path('instructor/finance/', views.instructor_finance, name='instructor_finance'),
    path('instructor/finance/update-bank-details/', views.update_bank_details, name='update_bank_details'),
    path('instructor/revenue/', views.instructor_revenue, name='instructor_revenue'),  # Redirect to finance
    path('instructor/quiz-results/', views.instructor_quiz_results, name='instructor_quiz_results'),
    path('instructor/reviews/', views.instructor_reviews, name='instructor_reviews'),
    path('instructor/send-message/', views.send_student_message, name='send_student_message'),
    path('instructor/student-report/<int:student_id>/', views.student_detailed_report, name='student_detailed_report'),
    
    # Admin URLs
    path('dashboard/admin/', views.admin_portal, name='admin_portal'),
    path('admin/users/', views.admin_users, name='admin_users'),
    path('admin/verifications/', views.admin_verifications, name='admin_verifications'),
    path('admin/moderation/', views.admin_moderation, name='admin_moderation'),
    path('admin/course-approvals/', views.admin_course_approvals, name='admin_course_approvals'),
    path('admin/audit-logs/', views.admin_audit_logs, name='admin_audit_logs'),
    path('admin/audit-logs/export/', views.export_audit_logs_csv, name='export_audit_logs_csv'),
    path('admin/audit-logs/delete/<int:log_id>/', views.delete_audit_log, name='delete_audit_log'),
    path('admin/audit-logs/clear-all/', views.clear_all_audit_logs, name='clear_all_audit_logs'),
    
    # View As Mode (Admin Testing)
    path('admin/view-as/student/', views.view_as_student, name='view_as_student'),
    path('admin/view-as/instructor/', views.view_as_instructor, name='view_as_instructor'),
    path('admin/view-as/exit/', views.exit_view_as, name='exit_view_as'),
    
    path('admin/performance-report/', views.global_performance_report, name='global_performance_report'),
    path('admin/course/<int:course_id>/students/', views.course_students_detail, name='course_students_detail'),
    
    # User Management Actions
    path('admin/user/<int:user_id>/edit/', views.edit_user, name='edit_user'),
    path('admin/user/<int:user_id>/toggle-status/', views.toggle_user_status, name='toggle_user_status'),
    path('admin/user/<int:user_id>/delete/', views.delete_user, name='delete_user'),
    
    # Profile
    path('profile/', views.profile_view, name='profile'),
    path('profile/settings/', views.profile_settings, name='profile_settings'),
    
    # Admin actions
    path('admin/instructor/<int:instructor_id>/verify/', views.verify_instructor, name='verify_instructor'),
    path('admin/instructor/<int:instructor_id>/reject/', views.reject_instructor, name='reject_instructor'),
    path('admin/instructor/<int:instructor_id>/activate/', views.activate_instructor, name='activate_instructor'),
    path('admin/instructor/<int:instructor_id>/approve/', views.approve_instructor_admin, name='approve_instructor_admin'),
    path('admin/instructor/<int:instructor_id>/deactivate/', views.deactivate_instructor_admin, name='deactivate_instructor_admin'),
    
    # Moderation actions
    path('admin/course/<int:course_id>/flag/', views.flag_course, name='flag_course'),
    path('admin/course/<int:course_id>/hide/', views.hide_course, name='hide_course'),
    path('admin/course/<int:course_id>/unhide/', views.unhide_course, name='unhide_course'),
    path('admin/course/<int:course_id>/resolve/', views.resolve_course_flags, name='resolve_course_flags'),
    path('admin/course/<int:course_id>/delete/', views.delete_course_admin, name='delete_course_admin'),
    path('admin/course/<int:course_id>/approve/', views.approve_course, name='approve_course'),
    path('admin/course/<int:course_id>/reject/', views.reject_course, name='reject_course'),
    path('admin/course/<int:course_id>/flag-history/', views.course_flag_history, name='course_flag_history'),
    
    # Bulk moderation actions
    path('admin/courses/bulk-toggle/', views.bulk_toggle_flags, name='bulk_toggle_flags'),
    path('admin/courses/bulk-resolve/', views.bulk_resolve_courses, name='bulk_resolve_courses'),
    path('admin/courses/bulk-flag/', views.bulk_flag_courses, name='bulk_flag_courses'),
    path('admin/courses/bulk-hide/', views.bulk_hide_courses, name='bulk_hide_courses'),
    path('admin/courses/bulk-delete/', views.bulk_delete_courses, name='bulk_delete_courses'),
    
    # Instructor moderation actions
    path('instructor/course/<int:course_id>/resubmit/', views.resubmit_course, name='resubmit_course'),
    path('instructor/notification/<int:notification_id>/read/', views.mark_instructor_notification_read, name='mark_instructor_notification_read'),
    
    path('admin/categories/', views.manage_categories, name='manage_categories'),
    path('admin/category/<int:category_id>/delete/', views.delete_category, name='delete_category'),
    
    # Payout Management URLs
    path('instructor/payouts/', views.instructor_payout_requests, name='instructor_payout_requests'),
    path('instructor/payouts/request/', views.request_payout, name='request_payout'),
    path('admin/payouts/', views.admin_payout_requests, name='admin_payout_requests'),
    path('admin/payouts/<int:payout_id>/approve/', views.approve_payout, name='approve_payout'),
    path('admin/payouts/<int:payout_id>/reject/', views.reject_payout, name='reject_payout'),
    path('admin/payouts/<int:payout_id>/mark-paid/', views.mark_payout_paid, name='mark_payout_paid'),
    
    # Phase 2: Admin Features URLs
    path('admin/student-performance/', views.student_performance_report, name='student_performance_report'),
    path('admin/sales-transactions/', views.sales_transactions, name='sales_transactions'),
    path('admin/platform-settings/', views.platform_settings, name='platform_settings'),
    path('admin/support-tickets/', views.support_tickets, name='support_tickets'),
    path('admin/support-tickets/<int:ticket_id>/status/', views.update_ticket_status_ajax, name='update_ticket_status'),
    path('admin/support-tickets/<int:ticket_id>/assign/', views.assign_ticket_ajax, name='assign_ticket'),
    path('admin/support-tickets/<int:ticket_id>/detail/', views.ticket_detail_admin, name='ticket_detail_admin'),
    path('admin/announcements/', views.announcements, name='announcements'),
    path('admin/announcements/create/', views.create_announcement, name='create_announcement'),
    path('admin/announcements/<int:announcement_id>/update/', views.update_announcement, name='update_announcement'),
    path('admin/announcements/<int:announcement_id>/toggle/', views.toggle_announcement_status, name='toggle_announcement_status'),
    path('admin/announcements/<int:announcement_id>/delete/', views.delete_announcement, name='delete_announcement'),
    
    # Support Tickets - User URLs
    path('support/submit/', views.submit_support_ticket, name='submit_support_ticket'),
    path('support/tickets/', views.user_tickets, name='user_tickets'),
    path('support/tickets/<int:ticket_id>/', views.ticket_detail, name='ticket_detail'),
]
