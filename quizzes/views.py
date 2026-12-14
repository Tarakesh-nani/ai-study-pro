from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ai_assistant.services import AIServiceError, generate_quiz_questions, is_ai_configured

from .models import Question, Quiz, QuizAttempt


@login_required
def quiz_list_view(request):
    if request.method == 'POST':
        subject = (request.POST.get('subject') or '').strip()
        topic = (request.POST.get('topic') or '').strip()
        difficulty = request.POST.get('difficulty', 'medium')
        source_content = (request.POST.get('source_content') or '').strip()
        try:
            num_questions = int(request.POST.get('num_questions', 5))
        except ValueError:
            num_questions = 5

        if difficulty not in ('easy', 'medium', 'hard'):
            difficulty = 'medium'

        if not subject or not topic:
            messages.error(request, 'Please provide both Subject and Quiz Topic.')
            return redirect('quizzes:quiz_list')

        try:
            questions_data, is_demo = generate_quiz_questions(
                subject=subject,
                topic=topic,
                source_text=source_content,
                difficulty=difficulty,
                num_questions=num_questions,
            )
            quiz = Quiz.objects.create(
                user=request.user,
                subject=subject[:100],
                title=topic[:180],
                difficulty=difficulty,
            )
            for item in questions_data:
                Question.objects.create(
                    quiz=quiz,
                    question_text=item['question_text'],
                    option_a=item['option_a'],
                    option_b=item['option_b'],
                    option_c=item['option_c'],
                    option_d=item['option_d'],
                    correct_option=item['correct_option'],
                    explanation=item['explanation'],
                )
            if is_demo:
                messages.info(request, 'Quiz created in Demo Mode. Add AI_API_KEY in .env for live AI questions.')
            else:
                messages.success(request, f'AI Quiz "{quiz.title}" generated!')
            return redirect('quizzes:take_quiz', quiz_id=quiz.id)
        except AIServiceError as exc:
            messages.error(request, str(exc))
            return redirect('quizzes:quiz_list')

    quizzes = Quiz.objects.filter(user=request.user).prefetch_related('questions')
    attempts = QuizAttempt.objects.filter(user=request.user).select_related('quiz')[:15]
    return render(
        request,
        'quizzes/quiz_list.html',
        {
            'quizzes': quizzes,
            'attempts': attempts,
            'ai_configured': is_ai_configured(),
        },
    )


@login_required
def take_quiz_view(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id, user=request.user)
    questions = quiz.questions.all()
    return render(request, 'quizzes/take_quiz.html', {'quiz': quiz, 'questions': questions})


@login_required
@require_POST
def submit_quiz_view(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id, user=request.user)
    questions = list(quiz.questions.all())
    total = len(questions)
    score = 0
    user_answers = {}

    for q in questions:
        chosen = (request.POST.get(f'question_{q.id}') or '').strip().upper()
        user_answers[str(q.id)] = chosen
        if chosen == q.correct_option:
            score += 1

    percentage = round((score / total) * 100, 1) if total > 0 else 0.0
    attempt = QuizAttempt.objects.create(
        quiz=quiz,
        user=request.user,
        score=score,
        total_questions=total,
        percentage=percentage,
        answers_json=user_answers,
    )
    messages.success(request, f'Quiz submitted! You scored {score}/{total} ({percentage}%).')
    return redirect('quizzes:quiz_result', attempt_id=attempt.id)


@login_required
def quiz_result_view(request, attempt_id):
    attempt = get_object_or_404(QuizAttempt, id=attempt_id, user=request.user)
    questions = attempt.quiz.questions.all()
    review_items = []
    for q in questions:
        chosen = attempt.answers_json.get(str(q.id), '')
        review_items.append({
            'question': q,
            'chosen': chosen,
            'chosen_text': q.get_option_text(chosen) if chosen else 'Not answered',
            'correct_text': q.get_option_text(q.correct_option),
            'is_correct': chosen == q.correct_option,
        })
    return render(
        request,
        'quizzes/quiz_result.html',
        {'attempt': attempt, 'review_items': review_items},
    )


@login_required
@require_POST
def delete_quiz_view(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id, user=request.user)
    quiz.delete()
    messages.info(request, 'Quiz deleted.')
    return redirect('quizzes:quiz_list')
