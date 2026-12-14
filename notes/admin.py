from django.contrib import admin

from .models import StudyNote


@admin.register(StudyNote)
class StudyNoteAdmin(admin.ModelAdmin):
    list_display = ('title', 'subject', 'user', 'note_type', 'is_completed', 'created_at')
    list_filter = ('note_type', 'is_completed', 'subject')
    search_fields = ('title', 'subject', 'user__username')
