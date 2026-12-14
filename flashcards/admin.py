from django.contrib import admin

from .models import Flashcard, FlashcardDeck


class FlashcardInline(admin.TabularInline):
    model = Flashcard
    extra = 0


@admin.register(FlashcardDeck)
class FlashcardDeckAdmin(admin.ModelAdmin):
    list_display = ('title', 'subject', 'user', 'created_at')
    list_filter = ('subject',)
    inlines = [FlashcardInline]
