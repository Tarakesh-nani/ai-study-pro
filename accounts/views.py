from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import ProfileUpdateForm, StudentLoginForm, StudentRegistrationForm, StudyCourseForm


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:student_dashboard')

    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            profile = user.profile
            profile.grade_or_course = form.cleaned_data['grade_or_course']
            profile.study_goal = form.cleaned_data.get('study_goal') or profile.study_goal
            profile.save()
            login(request, user)
            messages.success(request, f'Welcome to AI STUDY PRO, {user.first_name or user.username}!')
            return redirect('dashboard:student_dashboard')
    else:
        form = StudentRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form, 'is_public_page': True})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:student_dashboard')

    if request.method == 'POST':
        form = StudentLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            if user.is_staff:
                return redirect('dashboard:admin_dashboard')
            return redirect('dashboard:student_dashboard')
    else:
        form = StudentLoginForm()

    return render(request, 'accounts/login.html', {'form': form, 'is_public_page': True})


def logout_view(request):
    if request.method == 'POST':
        logout(request)
        messages.info(request, 'You have been logged out securely.')
    return redirect('dashboard:home')


@login_required
def update_study_course_view(request):
    if request.method != 'POST':
        return redirect('dashboard:student_dashboard')

    form = StudyCourseForm(request.POST, current_course=request.user.profile.grade_or_course)
    if form.is_valid():
        profile = request.user.profile
        profile.grade_or_course = form.cleaned_data['selected_course']
        profile.save(update_fields=['grade_or_course'])
        messages.success(request, 'Your study course has been updated.')
    else:
        messages.error(request, 'Choose a course and enter a name when selecting Other.')
    return redirect('dashboard:student_dashboard')


@login_required
def profile_view(request):
    profile = request.user.profile
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, instance=profile)
        if form.is_valid():
            request.user.first_name = form.cleaned_data['first_name']
            request.user.last_name = form.cleaned_data['last_name']
            request.user.email = form.cleaned_data['email']
            request.user.save()
            form.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('accounts:profile')
    else:
        form = ProfileUpdateForm(
            instance=profile,
            initial={
                'first_name': request.user.first_name,
                'last_name': request.user.last_name,
                'email': request.user.email,
            },
        )
    return render(request, 'accounts/profile.html', {'form': form})
