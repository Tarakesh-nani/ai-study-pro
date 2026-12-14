from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class AccountInterfaceTests(TestCase):
    def test_login_and_registration_passwords_have_visibility_controls(self):
        login_page = self.client.get(reverse('accounts:login'))
        register_page = self.client.get(reverse('accounts:register'))

        self.assertContains(login_page, 'data-password-toggle')
        self.assertContains(register_page, 'data-password-toggle', count=2)

    def test_student_can_save_standard_study_course(self):
        user = User.objects.create_user(username='course-student', password='StrongPassword123')
        self.client.force_login(user)

        response = self.client.post(
            reverse('accounts:update_study_course'),
            {'course': 'JEE', 'custom_course': ''},
        )

        self.assertRedirects(response, reverse('dashboard:student_dashboard'))
        user.profile.refresh_from_db()
        self.assertEqual(user.profile.grade_or_course, 'JEE')

    def test_student_can_save_custom_study_course(self):
        user = User.objects.create_user(username='custom-course-student', password='StrongPassword123')
        self.client.force_login(user)

        self.client.post(
            reverse('accounts:update_study_course'),
            {'course': '__other__', 'custom_course': 'Data Science'},
        )

        user.profile.refresh_from_db()
        self.assertEqual(user.profile.grade_or_course, 'Data Science')
