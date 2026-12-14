from django.urls import path

from . import views

app_name = 'planner'

urlpatterns = [
    path('', views.planner_home_view, name='planner_home'),
    path('<int:task_id>/toggle/', views.toggle_task_view, name='toggle_task'),
    path('<int:task_id>/delete/', views.delete_task_view, name='delete_task'),
    path('log-hours/', views.log_study_hours_view, name='log_hours'),
]
