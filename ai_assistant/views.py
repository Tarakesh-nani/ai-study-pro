import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import ChatMessage, ChatSession
from .services import AIServiceError, generate_chat_reply, is_ai_configured


@login_required
def chat_view(request):
    sessions = ChatSession.objects.filter(user=request.user)
    session_id = request.GET.get('session')

    active_session = None
    if session_id:
        active_session = sessions.filter(id=session_id).first()
    if not active_session:
        active_session = sessions.first()
    if not active_session:
        active_session = ChatSession.objects.create(
            user=request.user,
            title='General Study Assistant',
            subject='General',
        )
        sessions = ChatSession.objects.filter(user=request.user)

    chat_messages = active_session.messages.all()
    return render(
        request,
        'ai_assistant/chat.html',
        {
            'sessions': sessions,
            'active_session': active_session,
            'chat_messages': chat_messages,
            'ai_configured': is_ai_configured(),
        },
    )


@login_required
@require_POST
def create_session_view(request):
    title = request.POST.get('title', '').strip() or 'New Study Chat'
    subject = request.POST.get('subject', '').strip() or 'General'
    session = ChatSession.objects.create(
        user=request.user,
        title=title[:160],
        subject=subject[:80],
    )
    return redirect(f"/assistant/?session={session.id}")


@login_required
@require_POST
def delete_session_view(request, session_id):
    session = get_object_or_404(ChatSession, id=session_id, user=request.user)
    session.delete()
    messages.info(request, 'Chat session deleted.')
    return redirect('ai_assistant:chat')


@login_required
@require_POST
def send_message_api(request):
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({'error': 'Invalid JSON payload.'}, status=400)

    session_id = payload.get('session_id')
    user_message = (payload.get('message') or '').strip()
    if not user_message:
        return JsonResponse({'error': 'Please enter a question before sending.'}, status=400)
    if len(user_message) > 4000:
        return JsonResponse({'error': 'Question is too long (max 4000 characters).'}, status=400)

    session = get_object_or_404(ChatSession, id=session_id, user=request.user)

    # Include recent conversation history for follow-up questions
    recent = list(session.messages.order_by('-created_at')[:10])
    recent.reverse()
    history = [{'role': m.role, 'content': m.content} for m in recent]

    ChatMessage.objects.create(session=session, role='user', content=user_message)

    if session.title in ('New Study Chat', 'General Study Assistant') and session.messages.count() <= 1:
        session.title = user_message[:60]

    try:
        reply_text, is_demo = generate_chat_reply(history, user_message, subject=session.subject)
    except AIServiceError as exc:
        return JsonResponse({'error': str(exc)}, status=502)

    assistant_msg = ChatMessage.objects.create(session=session, role='assistant', content=reply_text)
    session.save()

    return JsonResponse({
        'reply': assistant_msg.content,
        'created_at': assistant_msg.created_at.strftime('%I:%M %p'),
        'session_title': session.title,
        'is_demo': is_demo,
    })
