from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class StudyTask(models.Model):
    PRIORITY_CHOICES = (
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='study_tasks')
    subject = models.CharField(max_length=100)
    task_title = models.CharField(max_length=200)
    scheduled_date = models.DateField(default=timezone.localdate)
    duration_minutes = models.PositiveIntegerField(default=45)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    notes = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['is_completed', 'scheduled_date', '-created_at']

    def __str__(self):
        return f"{self.task_title} ({self.subject})"


class StudyLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='study_logs')
    subject = models.CharField(max_length=100)
    hours = models.DecimalField(max_digits=4, decimal_places=1)
    date = models.DateField(default=timezone.localdate)
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.subject} ({self.hours}h)"
