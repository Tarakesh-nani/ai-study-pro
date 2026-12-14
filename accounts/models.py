from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    grade_or_course = models.CharField(max_length=120, default='Undergraduate / B.Tech')
    study_goal = models.CharField(max_length=200, default='Master core subjects with AI assistance')
    daily_target_hours = models.DecimalField(max_digits=4, decimal_places=1, default=3.0)
    bio = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} Profile"


@receiver(post_save, sender=User)
def create_or_save_student_profile(sender, instance, created, **kwargs):
    if created:
        StudentProfile.objects.create(user=instance)
    else:
        StudentProfile.objects.get_or_create(user=instance)
