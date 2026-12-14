from django.urls import path

from . import views

app_name = 'ai_assistant'

urlpatterns = [
    path('', views.chat_view, name='chat'),
    path('session/new/', views.create_session_view, name='create_session'),
    path('session/<int:session_id>/delete/', views.delete_session_view, name='delete_session'),
    path('api/send/', views.send_message_api, name='send_message_api'),
]
