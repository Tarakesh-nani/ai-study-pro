from .forms import StudyCourseForm


def study_course_form(request):
    if request.user.is_authenticated:
        return {
            'study_course_form': StudyCourseForm(
                current_course=request.user.profile.grade_or_course,
            ),
        }
    return {}
