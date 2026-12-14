from django.contrib import admin

from .models import StudyLog, StudyTask


@admin.register(StudyTask)
class StudyTaskAdmin(admin.ModelAdmin):
    list_display = ('task_title', 'subject', 'user', 'scheduled_date', 'priority', 'is_completed')
    list_filter = ('is_completed', 'priority', 'scheduled_date')
    search_fields = ('task_title', 'subject', 'user__username')


@admin.register(StudyLog)
class StudyLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'subject', 'hours', 'date')
