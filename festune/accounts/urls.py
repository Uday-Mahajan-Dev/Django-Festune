# urls.py (replace with this)
from django.urls import path
from . import views

urlpatterns = [
    # User selection page
    path('select/', views.select_user, name='select_user'),

    # Student login and OTP verification
    path('student-login/', views.student_login, name='student_login'),
    path('verify-otp/', views.verify_otp, name='verify_otp'),
    path('resend-otp/', views.resend_otp, name='resend_otp'),
    path('student-logout/', views.student_logout, name='student_logout'),

    # Admin login and dashboard
    path('admin-login/', views.admin_login, name='admin_login'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-logout/', views.admin_logout, name='admin_logout'),

    # Dashboard for students
    path('dashboard/', views.dashboard, name='dashboard'),

    # Event-related paths
    path('create-event/', views.create_event, name='create_event'),
    path('event/<int:event_id>/', views.event_detail, name='event_detail'),
    path('delete-event/<int:event_id>/', views.delete_event, name='delete_event'),
    path('event-registrants/<int:event_id>/', views.event_registrants, name='event_registrants'),

    # Event registration (student)
    path('register-event/<int:event_id>/<str:role>/', views.register_event, name='register_event'),
    path('decline-event-registration/<int:event_id>/', views.decline_event_registration, name='decline_event_registration'),

    # CSV import & student admin pages
    path('import-students/', views.import_students, name='import_students'),
    path('students/', views.students_list, name='students_list'),

    path('admin-dashboard/event/<int:event_id>/', views.admin_event_detail, name='admin_event_detail'),
    path('edit-event/<int:event_id>/', views.edit_event, name='edit_event'),
    path('event-remaining/<int:event_id>/', views.event_remaining, name='event_remaining'),


]
