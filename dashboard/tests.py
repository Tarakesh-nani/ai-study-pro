import json

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from ai_assistant.models import ChatMessage, ChatSession
from flashcards.models import Flashcard, FlashcardDeck
from notes.models import StudyNote
from planner.models import StudyTask
from quizzes.models import Quiz, QuizAttempt


class AIStudyProEndToEndTests(TestCase):
    def setUp(self):
        self.student_password = 'StrongPass!2026'
        self.student = User.objects.create_user(
            username='student1',
            email='student1@example.com',
            password=self.student_password,
            first_name='Ravi',
            last_name='Kumar',
        )
        self.admin_user = User.objects.create_superuser(
            username='admin1',
            email='admin1@example.com',
            password=self.student_password,
        )

    def test_public_pages_render(self):
        for url_name in ('dashboard:home', 'accounts:login', 'accounts:register'):
            res = self.client.get(reverse(url_name))
            self.assertEqual(res.status_code, 200)

    def test_registration_and_profile_creation(self):
        res = self.client.post(reverse('accounts:register'), {
            'username': 'newstudent',
            'first_name': 'Sita',
            'last_name': 'Devi',
            'email': 'sita@example.com',
            'grade_or_course': 'B.Tech CSE',
            'study_goal': 'Master AI and Django',
            'password1': 'ComplexPass#99',
            'password2': 'ComplexPass#99',
        })
        self.assertRedirects(res, reverse('dashboard:student_dashboard'))
        user = User.objects.get(username='newstudent')
        self.assertEqual(user.profile.grade_or_course, 'B.Tech CSE')

    def test_ai_chat_assistant_followup_flow(self):
        self.client.login(username='student1', password=self.student_password)
        res = self.client.get(reverse('ai_assistant:chat'))
        self.assertEqual(res.status_code, 200)
        session = ChatSession.objects.get(user=self.student)

        api_res = self.client.post(
            reverse('ai_assistant:send_message_api'),
            data=json.dumps({'session_id': session.id, 'message': 'Explain Python decorators'}),
            content_type='application/json',
        )
        self.assertEqual(api_res.status_code, 200)
        data = api_res.json()
        self.assertIn('reply', data)
        self.assertEqual(ChatMessage.objects.filter(session=session).count(), 2)

        # Follow-up question
        followup_res = self.client.post(
            reverse('ai_assistant:send_message_api'),
            data=json.dumps({'session_id': session.id, 'message': 'Give an example of decorator'}),
            content_type='application/json',
        )
        self.assertEqual(followup_res.status_code, 200)
        self.assertEqual(ChatMessage.objects.filter(session=session).count(), 4)

    def test_notes_generator_and_completion_flow(self):
        self.client.login(username='student1', password=self.student_password)
        res = self.client.post(reverse('notes:notes_list'), {
            'subject': 'Operating Systems',
            'topic': 'Deadlocks',
            'note_type': 'summary',
            'source_content': 'A deadlock happens when processes wait forever for resources held by each other.',
        })
        note = StudyNote.objects.get(user=self.student, title='Deadlocks')
        self.assertRedirects(res, reverse('notes:note_detail', args=[note.id]))

        self.client.post(reverse('notes:toggle_note', args=[note.id]))
        note.refresh_from_db()
        self.assertTrue(note.is_completed)

    def test_quiz_generator_and_scoring_flow(self):
        self.client.login(username='student1', password=self.student_password)
        res = self.client.post(reverse('quizzes:quiz_list'), {
            'subject': 'DBMS',
            'topic': 'Normalization',
            'difficulty': 'medium',
            'num_questions': '3',
        })
        quiz = Quiz.objects.get(user=self.student, title='Normalization')
        self.assertRedirects(res, reverse('quizzes:take_quiz', args=[quiz.id]))
        self.assertEqual(quiz.questions.count(), 3)

        answers = {f'question_{q.id}': q.correct_option for q in quiz.questions.all()}
        submit_res = self.client.post(reverse('quizzes:submit_quiz', args=[quiz.id]), answers)
        attempt = QuizAttempt.objects.get(quiz=quiz, user=self.student)
        self.assertRedirects(submit_res, reverse('quizzes:quiz_result', args=[attempt.id]))
        self.assertEqual(attempt.score, 3)
        self.assertEqual(attempt.percentage, 100.0)

    def test_flashcards_and_mastery_toggle(self):
        self.client.login(username='student1', password=self.student_password)
        res = self.client.post(reverse('flashcards:deck_list'), {
            'subject': 'Computer Networks',
            'topic': 'TCP vs UDP',
            'num_cards': '4',
        })
        deck = FlashcardDeck.objects.get(user=self.student, title='TCP vs UDP')
        self.assertRedirects(res, reverse('flashcards:study_deck', args=[deck.id]))
        card = deck.cards.first()
        toggle_res = self.client.post(reverse('flashcards:toggle_mastered', args=[card.id]))
        self.assertEqual(toggle_res.status_code, 200)
        card.refresh_from_db()
        self.assertTrue(card.is_mastered)

    def test_planner_dashboard_and_progress_report(self):
        self.client.login(username='student1', password=self.student_password)
        self.client.post(reverse('planner:planner_home'), {
            'subject': 'Algorithms',
            'task_title': 'Revise Dijkstra algorithm',
            'duration_minutes': '60',
            'priority': 'high',
        })
        task = StudyTask.objects.get(user=self.student, task_title='Revise Dijkstra algorithm')
        self.client.post(reverse('planner:toggle_task', args=[task.id]))

        dash_res = self.client.get(reverse('dashboard:student_dashboard'))
        self.assertEqual(dash_res.status_code, 200)
        self.assertEqual(dash_res.context['metrics']['total_study_hours'], 1.0)

        rep_res = self.client.get(reverse('dashboard:progress_report'))
        self.assertEqual(rep_res.status_code, 200)

    def test_admin_dashboard_access_control(self):
        # Regular student cannot access admin dashboard
        self.client.login(username='student1', password=self.student_password)
        res_student = self.client.get(reverse('dashboard:admin_dashboard'))
        self.assertEqual(res_student.status_code, 302)

        # Staff admin can access admin dashboard
        self.client.login(username='admin1', password=self.student_password)
        res_admin = self.client.get(reverse('dashboard:admin_dashboard'))
        self.assertEqual(res_admin.status_code, 200)
        self.assertContains(res_admin, 'student1')
