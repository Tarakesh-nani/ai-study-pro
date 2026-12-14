from django.urls import path

from . import views

app_name = 'quizzes'

urlpatterns = [
    path('', views.quiz_list_view, name='quiz_list'),
    path('<int:quiz_id>/take/', views.take_quiz_view, name='take_quiz'),
    path('<int:quiz_id>/submit/', views.submit_quiz_view, name='submit_quiz'),
    path('attempt/<int:attempt_id>/', views.quiz_result_view, name='quiz_result'),
    path('<int:quiz_id>/delete/', views.delete_quiz_view, name='delete_quiz'),
]
