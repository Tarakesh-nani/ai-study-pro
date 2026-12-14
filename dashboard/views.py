import json
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.db.models import Avg
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from ai_assistant.models import ChatMessage, ChatSession
from flashcards.models import Flashcard, FlashcardDeck
from notes.models import StudyNote
from planner.models import StudyLog, StudyTask
from quizzes.models import Quiz, QuizAttempt


def home_view(request):
    return render(request, 'dashboard/home.html', {'is_public_page': True})


def _compute_student_metrics(user):
    notes = StudyNote.objects.filter(user=user)
    tasks = StudyTask.objects.filter(user=user)
    logs = StudyLog.objects.filter(user=user)
    attempts = QuizAttempt.objects.filter(user=user).select_related('quiz')
    cards = Flashcard.objects.filter(deck__user=user)

    completed_task_minutes = sum(t.duration_minutes for t in tasks.filter(is_completed=True))
    logged_hours = sum((float(l.hours) for l in logs), 0.0)
    total_study_hours = round((completed_task_minutes / 60.0) + logged_hours, 1)

    completed_lessons = notes.filter(is_completed=True).count() + tasks.filter(is_completed=True).count()
    avg_quiz = round(attempts.aggregate(avg=Avg('percentage'))['avg'] or 0.0, 1)

    total_cards = cards.count()
    mastered_cards = cards.filter(is_mastered=True).count()
    flashcard_mastery = round((mastered_cards / total_cards) * 100, 1) if total_cards > 0 else 0.0

    return {
        'total_study_hours': total_study_hours,
        'completed_lessons': completed_lessons,
        'avg_quiz': avg_quiz,
        'quiz_attempts_count': attempts.count(),
        'notes_count': notes.count(),
        'decks_count': FlashcardDeck.objects.filter(user=user).count(),
        'total_cards': total_cards,
        'mastered_cards': mastered_cards,
        'flashcard_mastery': flashcard_mastery,
        'pending_tasks_count': tasks.filter(is_completed=False).count(),
        'completed_tasks_count': tasks.filter(is_completed=True).count(),
        'total_tasks_count': tasks.count(),
    }


@login_required
def student_dashboard_view(request):
    metrics = _compute_student_metrics(request.user)
    today = timezone.localdate()

    # Build 7-day study hours chart
    day_labels = []
    day_hours = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        day_labels.append(day.strftime('%a'))
        task_mins = sum(
            t.duration_minutes
            for t in StudyTask.objects.filter(user=request.user, is_completed=True, scheduled_date=day)
        )
        log_hrs = sum(
            float(l.hours)
            for l in StudyLog.objects.filter(user=request.user, date=day)
        )
        day_hours.append(round((task_mins / 60.0) + log_hrs, 2))

    # Build Quiz performance trend (last 7 attempts)
    recent_attempts = list(
        QuizAttempt.objects.filter(user=request.user).select_related('quiz').order_by('-completed_at')[:7]
    )
    recent_attempts.reverse()
    quiz_labels = [a.quiz.title[:16] for a in recent_attempts] or ['No Quizzes']
    quiz_scores = [a.percentage for a in recent_attempts] or [0]

    # Recent Activities Feed
    activities = []
    for note in StudyNote.objects.filter(user=request.user)[:3]:
        activities.append({
            'type': 'Notes',
            'title': f'Generated notes: {note.title}',
            'subject': note.subject,
            'timestamp': note.created_at,
        })
    for att in QuizAttempt.objects.filter(user=request.user).select_related('quiz')[:3]:
        activities.append({
            'type': 'Quiz',
            'title': f'Scored {att.percentage}% on {att.quiz.title}',
            'subject': att.quiz.subject,
            'timestamp': att.completed_at,
        })
    for task in StudyTask.objects.filter(user=request.user)[:3]:
        activities.append({
            'type': 'Planner',
            'title': f'{"Completed" if task.is_completed else "Scheduled"}: {task.task_title}',
            'subject': task.subject,
            'timestamp': task.created_at,
        })
    for session in ChatSession.objects.filter(user=request.user)[:2]:
        activities.append({
            'type': 'AI Chat',
            'title': f'Studied with AI: {session.title}',
            'subject': session.subject,
            'timestamp': session.updated_at,
        })

    activities.sort(key=lambda item: item['timestamp'], reverse=True)
    activities = activities[:7]

    upcoming_tasks = StudyTask.objects.filter(user=request.user, is_completed=False)[:4]

    return render(
        request,
        'dashboard/student_dashboard.html',
        {
            'metrics': metrics,
            'activities': activities,
            'upcoming_tasks': upcoming_tasks,
            'day_labels_json': json.dumps(day_labels),
            'day_hours_json': json.dumps(day_hours),
            'quiz_labels_json': json.dumps(quiz_labels),
            'quiz_scores_json': json.dumps(quiz_scores),
        },
    )


@login_required
def progress_report_view(request):
    metrics = _compute_student_metrics(request.user)
    subjects_map = {}

    def ensure_subject(name):
        key = (name or 'General').strip() or 'General'
        if key not in subjects_map:
            subjects_map[key] = {
                'subject': key,
                'notes': 0,
                'completed_notes': 0,
                'quiz_scores': [],
                'cards_total': 0,
                'cards_mastered': 0,
                'tasks_done': 0,
                'study_hours': 0.0,
            }
        return subjects_map[key]

    for n in StudyNote.objects.filter(user=request.user):
        row = ensure_subject(n.subject)
        row['notes'] += 1
        if n.is_completed:
            row['completed_notes'] += 1

    for att in QuizAttempt.objects.filter(user=request.user).select_related('quiz'):
        row = ensure_subject(att.quiz.subject)
        row['quiz_scores'].append(att.percentage)

    for deck in FlashcardDeck.objects.filter(user=request.user).prefetch_related('cards'):
        row = ensure_subject(deck.subject)
        row['cards_total'] += deck.total_cards
        row['cards_mastered'] += deck.mastered_cards

    for task in StudyTask.objects.filter(user=request.user, is_completed=True):
        row = ensure_subject(task.subject)
        row['tasks_done'] += 1
        row['study_hours'] += task.duration_minutes / 60.0

    for log in StudyLog.objects.filter(user=request.user):
        row = ensure_subject(log.subject)
        row['study_hours'] += float(log.hours)

    subject_rows = []
    for row in subjects_map.values():
        avg_q = round(sum(row['quiz_scores']) / len(row['quiz_scores']), 1) if row['quiz_scores'] else 0.0
        mastery_pct = round((row['cards_mastered'] / row['cards_total']) * 100, 1) if row['cards_total'] else 0.0
        subject_rows.append({
            'subject': row['subject'],
            'notes': row['notes'],
            'completed_notes': row['completed_notes'],
            'avg_quiz': avg_q,
            'cards_mastered': row['cards_mastered'],
            'cards_total': row['cards_total'],
            'flashcard_mastery': mastery_pct,
            'tasks_done': row['tasks_done'],
            'study_hours': round(row['study_hours'], 1),
        })

    subject_rows.sort(key=lambda r: r['study_hours'], reverse=True)
    planner_rate = (
        round((metrics['completed_tasks_count'] / metrics['total_tasks_count']) * 100, 1)
        if metrics['total_tasks_count'] > 0
        else 0.0
    )
    readiness_score = round((metrics['avg_quiz'] * 0.45) + (metrics['flashcard_mastery'] * 0.3) + (planner_rate * 0.25), 1)

    chart_subjects = [r['subject'] for r in subject_rows[:6]] or ['General']
    chart_hours = [r['study_hours'] for r in subject_rows[:6]] or [0]

    return render(
        request,
        'dashboard/progress_report.html',
        {
            'metrics': metrics,
            'subject_rows': subject_rows,
            'planner_rate': planner_rate,
            'readiness_score': readiness_score,
            'chart_subjects_json': json.dumps(chart_subjects),
            'chart_hours_json': json.dumps(chart_hours),
        },
    )


def _is_staff(user):
    return user.is_authenticated and user.is_staff


@user_passes_test(_is_staff)
def admin_dashboard_view(request):
    students = User.objects.all().order_by('-date_joined')
    student_rows = []
    for u in students[:25]:
        attempts = QuizAttempt.objects.filter(user=u)
        avg_score = round(attempts.aggregate(avg=Avg('percentage'))['avg'] or 0.0, 1)
        student_rows.append({
            'user': u,
            'notes_count': StudyNote.objects.filter(user=u).count(),
            'attempts_count': attempts.count(),
            'avg_score': avg_score,
            'tasks_count': StudyTask.objects.filter(user=u).count(),
        })

    stats = {
        'total_users': User.objects.count(),
        'active_users': User.objects.filter(is_active=True).count(),
        'total_chats': ChatSession.objects.count(),
        'total_messages': ChatMessage.objects.count(),
        'total_notes': StudyNote.objects.count(),
        'total_quizzes': Quiz.objects.count(),
        'total_attempts': QuizAttempt.objects.count(),
        'total_decks': FlashcardDeck.objects.count(),
        'total_tasks': StudyTask.objects.count(),
        'platform_avg_quiz': round(QuizAttempt.objects.aggregate(avg=Avg('percentage'))['avg'] or 0.0, 1),
    }

    return render(
        request,
        'dashboard/admin_dashboard.html',
        {'stats': stats, 'student_rows': student_rows},
    )


@user_passes_test(_is_staff)
@require_POST
def toggle_user_status_view(request, user_id):
    target_user = get_object_or_404(User, id=user_id)
    if target_user == request.user:
        messages.error(request, 'You cannot deactivate your own admin account.')
        return redirect('dashboard:admin_dashboard')

    target_user.is_active = not target_user.is_active
    target_user.save(update_fields=['is_active'])
    messages.success(
        request,
        f'User "{target_user.username}" is now {"active" if target_user.is_active else "inactive"}.',
    )
    return redirect('dashboard:admin_dashboard')
