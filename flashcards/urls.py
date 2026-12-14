from django.urls import path

from . import views

app_name = 'flashcards'

urlpatterns = [
    path('', views.deck_list_view, name='deck_list'),
    path('<int:deck_id>/study/', views.study_deck_view, name='study_deck'),
    path('card/<int:card_id>/toggle/', views.toggle_mastered_api, name='toggle_mastered'),
    path('<int:deck_id>/delete/', views.delete_deck_view, name='delete_deck'),
]
