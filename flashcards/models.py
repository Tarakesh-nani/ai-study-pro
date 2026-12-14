from django.contrib.auth.models import User
from django.db import models


class FlashcardDeck(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='flashcard_decks')
    subject = models.CharField(max_length=100)
    title = models.CharField(max_length=180)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} ({self.subject})"

    @property
    def total_cards(self):
        return self.cards.count()

    @property
    def mastered_cards(self):
        return self.cards.filter(is_mastered=True).count()


class Flashcard(models.Model):
    deck = models.ForeignKey(FlashcardDeck, on_delete=models.CASCADE, related_name='cards')
    question = models.TextField()
    answer = models.TextField()
    is_mastered = models.BooleanField(default=False)
    review_count = models.PositiveIntegerField(default=0)
    last_reviewed = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.question[:60]
