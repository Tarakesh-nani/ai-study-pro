from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ai_assistant.services import AIServiceError, generate_study_notes, is_ai_configured

from .models import StudyNote


@login_required
def notes_list_view(request):
    if request.method == 'POST':
        subject = (request.POST.get('subject') or '').strip()
        topic = (request.POST.get('topic') or '').strip()
        source_content = (request.POST.get('source_content') or '').strip()
        note_type = request.POST.get('note_type', 'short_notes')
        if note_type not in ('short_notes', 'summary'):
            note_type = 'short_notes'

        if not subject or not topic:
            messages.error(request, 'Please provide both Subject and Topic/Title.')
            return redirect('notes:notes_list')

        try:
            generated_text, is_demo = generate_study_notes(
                subject=subject,
                topic=topic,
                source_text=source_content,
                mode=note_type,
            )
            note = StudyNote.objects.create(
                user=request.user,
                subject=subject[:100],
                title=topic[:180],
                source_content=source_content,
                generated_content=generated_text,
                note_type=note_type,
            )
            if is_demo:
                messages.info(request, 'Notes generated in Demo Mode. Add AI_API_KEY in .env for live AI.')
            else:
                messages.success(request, f'AI notes for "{note.title}" saved!')
            return redirect('notes:note_detail', note_id=note.id)
        except AIServiceError as exc:
            messages.error(request, str(exc))
            return redirect('notes:notes_list')

    notes_qs = StudyNote.objects.filter(user=request.user)
    selected_subject = (request.GET.get('subject') or '').strip()
    search_query = (request.GET.get('q') or '').strip()

    if selected_subject:
        notes_qs = notes_qs.filter(subject__iexact=selected_subject)
    if search_query:
        notes_qs = notes_qs.filter(
            Q(title__icontains=search_query)
            | Q(subject__icontains=search_query)
            | Q(generated_content__icontains=search_query)
        )

    subjects = (
        StudyNote.objects.filter(user=request.user)
        .values_list('subject', flat=True)
        .distinct()
        .order_by('subject')
    )

    return render(
        request,
        'notes/notes_list.html',
        {
            'notes': notes_qs,
            'subjects': subjects,
            'selected_subject': selected_subject,
            'search_query': search_query,
            'ai_configured': is_ai_configured(),
        },
    )


@login_required
def note_detail_view(request, note_id):
    note = get_object_or_404(StudyNote, id=note_id, user=request.user)
    return render(request, 'notes/note_detail.html', {'note': note})


@login_required
@require_POST
def toggle_note_completed_view(request, note_id):
    note = get_object_or_404(StudyNote, id=note_id, user=request.user)
    note.is_completed = not note.is_completed
    note.save(update_fields=['is_completed', 'updated_at'])
    status_label = 'completed' if note.is_completed else 'in progress'
    messages.success(request, f'Marked "{note.title}" as {status_label}.')
    return redirect('notes:note_detail', note_id=note.id)


@login_required
@require_POST
def delete_note_view(request, note_id):
    note = get_object_or_404(StudyNote, id=note_id, user=request.user)
    note.delete()
    messages.info(request, 'Study note deleted.')
    return redirect('notes:notes_list')
