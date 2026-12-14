from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import StudentProfile


STUDY_COURSE_CHOICES = (
    ('B.Tech / Computer Science', 'B.Tech / Computer Science'),
    ('Class 10', 'Class 10'),
    ('Class 12', 'Class 12'),
    ('JEE', 'JEE'),
    ('NEET', 'NEET'),
    ('UPSC / Civil Services', 'UPSC / Civil Services'),
    ('__other__', 'Other'),
)


class StudentRegistrationForm(UserCreationForm):
    first_name = forms.CharField(
        max_length=60,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter your first name'}),
    )
    last_name = forms.CharField(
        max_length=60,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter your last name'}),
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'student@example.com'}),
    )
    grade_or_course = forms.CharField(
        max_length=120,
        required=True,
        initial='B.Tech / Computer Science',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., B.Tech CSE, Class 12, UPSC'}),
    )
    study_goal = forms.CharField(
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Crack semester exams with 90%+'}),
    )

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Choose a unique username',
        })
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Create a strong password',
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Confirm your password',
        })

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email


class StudentLoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your username',
            'autofocus': True,
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your password',
        })
    )


class StudyCourseForm(forms.Form):
    course = forms.ChoiceField(
        choices=STUDY_COURSE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'study-course-select'}),
    )
    custom_course = forms.CharField(
        max_length=120,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'id': 'custom-study-course',
            'placeholder': 'Enter your course or exam',
        }),
    )

    def __init__(self, *args, current_course='', **kwargs):
        super().__init__(*args, **kwargs)
        course_values = {value for value, _ in STUDY_COURSE_CHOICES}
        if current_course in course_values:
            self.initial.setdefault('course', current_course)
        elif current_course:
            self.initial.setdefault('course', '__other__')
            self.initial.setdefault('custom_course', current_course)
        else:
            self.initial.setdefault('course', 'B.Tech / Computer Science')

    def clean(self):
        cleaned_data = super().clean()
        course = cleaned_data.get('course')
        if course == '__other__':
            custom_course = (cleaned_data.get('custom_course') or '').strip()
            if not custom_course:
                self.add_error('custom_course', 'Enter your course or exam.')
            else:
                cleaned_data['selected_course'] = custom_course
        elif course:
            cleaned_data['selected_course'] = course
        return cleaned_data


class ProfileUpdateForm(forms.ModelForm):
    first_name = forms.CharField(
        max_length=60,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    last_name = forms.CharField(
        max_length=60,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-control'}),
    )

    class Meta:
        model = StudentProfile
        fields = ('grade_or_course', 'study_goal', 'daily_target_hours', 'bio')
        widgets = {
            'grade_or_course': forms.TextInput(attrs={'class': 'form-control'}),
            'study_goal': forms.TextInput(attrs={'class': 'form-control'}),
            'daily_target_hours': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.5', 'min': '0.5', 'max': '16'}),
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
