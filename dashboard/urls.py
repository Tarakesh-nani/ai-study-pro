from django.urls import path

from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('dashboard/', views.student_dashboard_view, name='student_dashboard'),
    path('dashboard/progress/', views.progress_report_view, name='progress_report'),
    path('dashboard/admin-panel/', views.admin_dashboard_view, name='admin_dashboard'),
    path('dashboard/admin-panel/user/<int:user_id>/toggle/', views.toggle_user_status_view, name='toggle_user_status'),
]
