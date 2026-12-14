from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from .models import StudyLog, StudyTask


@login_required
def planner_home_view(request):
    today = timezone.localdate()

    if request.method == 'POST':
        subject = (request.POST.get('subject') or '').strip()
        task_title = (request.POST.get('task_title') or '').strip()
        scheduled_str = request.POST.get('scheduled_date') or str(today)
        priority = request.POST.get('priority', 'medium')
        notes = (request.POST.get('notes') or '').strip()

        try:
            duration_minutes = int(request.POST.get('duration_minutes', 45))
        except ValueError:
            duration_minutes = 45

        scheduled_date = parse_date(scheduled_str) or today
        if priority not in ('low', 'medium', 'high'):
            priority = 'medium'

        if not subject or not task_title:
            messages.error(request, 'Please enter both Subject and Task Title.')
            return redirect('planner:planner_home')

        duration_minutes = max(5, min(duration_minutes, 600))
        StudyTask.objects.create(
            user=request.user,
            subject=subject[:100],
            task_title=task_title[:200],
            scheduled_date=scheduled_date,
            duration_minutes=duration_minutes,
            priority=priority,
            notes=notes[:255],
        )
        messages.success(request, f'Added "{task_title}" to your study schedule.')
        return redirect('planner:planner_home')

    filter_mode = request.GET.get('filter', 'all')
    tasks_qs = StudyTask.objects.filter(user=request.user)
    if filter_mode == 'today':
        tasks_qs = tasks_qs.filter(scheduled_date=today)
    elif filter_mode == 'upcoming':
        tasks_qs = tasks_qs.filter(scheduled_date__gte=today, is_completed=False)
    elif filter_mode == 'completed':
        tasks_qs = tasks_qs.filter(is_completed=True)

    all_tasks = StudyTask.objects.filter(user=request.user)
    total_count = all_tasks.count()
    completed_count = all_tasks.filter(is_completed=True).count()
    progress_pct = round((completed_count / total_count) * 100) if total_count > 0 else 0

    completed_minutes = sum(t.duration_minutes for t in all_tasks.filter(is_completed=True))
    logged_hours = sum((float(l.hours) for l in StudyLog.objects.filter(user=request.user)), 0.0)
    total_study_hours = round((completed_minutes / 60.0) + logged_hours, 1)

    return render(
        request,
        'planner/planner_home.html',
        {
            'tasks': tasks_qs,
            'filter_mode': filter_mode,
            'today': today,
            'total_count': total_count,
            'completed_count': completed_count,
            'progress_pct': progress_pct,
            'total_study_hours': total_study_hours,
        },
    )


@login_required
@require_POST
def toggle_task_view(request, task_id):
    task = get_object_or_404(StudyTask, id=task_id, user=request.user)
    task.is_completed = not task.is_completed
    task.completed_at = timezone.now() if task.is_completed else None
    task.save(update_fields=['is_completed', 'completed_at'])
    messages.success(
        request,
        f'Task "{task.task_title}" marked as {"completed" if task.is_completed else "pending"}.',
    )
    return redirect('planner:planner_home')


@login_required
@require_POST
def delete_task_view(request, task_id):
    task = get_object_or_404(StudyTask, id=task_id, user=request.user)
    task.delete()
    messages.info(request, 'Study task removed.')
    return redirect('planner:planner_home')


@login_required
@require_POST
def log_study_hours_view(request):
    subject = (request.POST.get('subject') or '').strip()
    note = (request.POST.get('note') or '').strip()
    try:
        hours = Decimal(request.POST.get('hours', '1.0'))
    except (InvalidOperation, TypeError):
        hours = Decimal('0')

    if not subject or hours <= 0 or hours > 16:
        messages.error(request, 'Enter a valid subject and study duration (0.5 - 16 hours).')
        return redirect('planner:planner_home')

    StudyLog.objects.create(
        user=request.user,
        subject=subject[:100],
        hours=hours,
        date=timezone.localdate(),
        note=note[:200],
    )
    messages.success(request, f'Logged {hours}h of study for {subject}.')
    return redirect('planner:planner_home')
