from django.contrib import admin

from .models import StudentProfile


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'grade_or_course', 'daily_target_hours', 'created_at')
    search_fields = ('user__username', 'user__email', 'grade_or_course')
