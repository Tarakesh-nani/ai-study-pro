import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from ai_assistant.services import AIServiceError, generate_flashcards_data, is_ai_configured

from .models import Flashcard, FlashcardDeck


@login_required
def deck_list_view(request):
    if request.method == 'POST':
        subject = (request.POST.get('subject') or '').strip()
        topic = (request.POST.get('topic') or '').strip()
        source_content = (request.POST.get('source_content') or '').strip()
        try:
            num_cards = int(request.POST.get('num_cards', 6))
        except ValueError:
            num_cards = 6

        if not subject or not topic:
            messages.error(request, 'Please enter both Subject and Topic.')
            return redirect('flashcards:deck_list')

        try:
            cards_data, is_demo = generate_flashcards_data(
                subject=subject,
                topic=topic,
                source_text=source_content,
                num_cards=num_cards,
            )
            deck = FlashcardDeck.objects.create(
                user=request.user,
                subject=subject[:100],
                title=topic[:180],
            )
            for c in cards_data:
                Flashcard.objects.create(
                    deck=deck,
                    question=c['question'],
                    answer=c['answer'],
                )
            if is_demo:
                messages.info(request, 'Flashcard deck created in Demo Mode. Add AI_API_KEY in .env for live AI.')
            else:
                messages.success(request, f'Generated {len(cards_data)} flashcards for "{deck.title}"!')
            return redirect('flashcards:study_deck', deck_id=deck.id)
        except AIServiceError as exc:
            messages.error(request, str(exc))
            return redirect('flashcards:deck_list')

    decks = FlashcardDeck.objects.filter(user=request.user).prefetch_related('cards')
    return render(
        request,
        'flashcards/deck_list.html',
        {'decks': decks, 'ai_configured': is_ai_configured()},
    )


@login_required
def study_deck_view(request, deck_id):
    deck = get_object_or_404(FlashcardDeck, id=deck_id, user=request.user)
    revision_only = request.GET.get('mode') == 'revision'
    cards_qs = deck.cards.all()
    if revision_only:
        cards_qs = cards_qs.filter(is_mastered=False)

    cards_payload = [
        {
            'id': c.id,
            'question': c.question,
            'answer': c.answer,
            'is_mastered': c.is_mastered,
            'review_count': c.review_count,
        }
        for c in cards_qs
    ]
    return render(
        request,
        'flashcards/study_deck.html',
        {
            'deck': deck,
            'cards_json': json.dumps(cards_payload),
            'revision_only': revision_only,
            'total_in_mode': len(cards_payload),
        },
    )


@login_required
@require_POST
def toggle_mastered_api(request, card_id):
    card = get_object_or_404(Flashcard, id=card_id, deck__user=request.user)
    card.is_mastered = not card.is_mastered
    card.review_count += 1
    card.last_reviewed = timezone.now()
    card.save(update_fields=['is_mastered', 'review_count', 'last_reviewed'])
    return JsonResponse({
        'id': card.id,
        'is_mastered': card.is_mastered,
        'review_count': card.review_count,
        'mastered_total': card.deck.mastered_cards,
        'total_cards': card.deck.total_cards,
    })


@login_required
@require_POST
def delete_deck_view(request, deck_id):
    deck = get_object_or_404(FlashcardDeck, id=deck_id, user=request.user)
    deck.delete()
    messages.info(request, 'Flashcard deck deleted.')
    return redirect('flashcards:deck_list')
