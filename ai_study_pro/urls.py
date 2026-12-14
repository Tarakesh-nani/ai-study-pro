from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('dashboard.urls')),
    path('accounts/', include('accounts.urls')),
    path('assistant/', include('ai_assistant.urls')),
    path('notes/', include('notes.urls')),
    path('quizzes/', include('quizzes.urls')),
    path('flashcards/', include('flashcards.urls')),
    path('planner/', include('planner.urls')),
]
