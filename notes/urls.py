from django.urls import path

from . import views

app_name = 'notes'

urlpatterns = [
    path('', views.notes_list_view, name='notes_list'),
    path('<int:note_id>/', views.note_detail_view, name='note_detail'),
    path('<int:note_id>/toggle/', views.toggle_note_completed_view, name='toggle_note'),
    path('<int:note_id>/delete/', views.delete_note_view, name='delete_note'),
]
