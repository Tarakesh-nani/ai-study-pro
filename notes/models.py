from django.contrib.auth.models import User
from django.db import models


class StudyNote(models.Model):
    NOTE_TYPE_CHOICES = (
        ('short_notes', 'Short Notes'),
        ('summary', 'Content Summary'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='study_notes')
    subject = models.CharField(max_length=100)
    title = models.CharField(max_length=180)
    source_content = models.TextField(blank=True)
    generated_content = models.TextField()
    note_type = models.CharField(max_length=20, choices=NOTE_TYPE_CHOICES, default='short_notes')
    is_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} ({self.subject})"
