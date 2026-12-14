// AI STUDY PRO - Global Interactive Helpers

function getCsrfToken() {
    const cookieValue = document.cookie
        .split('; ')
        .find((row) => row.startsWith('csrftoken='));
    if (cookieValue) {
        return decodeURIComponent(cookieValue.split('=')[1]);
    }
    const input = document.querySelector('input[name="csrfmiddlewaretoken"]');
    return input ? input.value : '';
}

function toggleSidebar() {
    const sidebar = document.getElementById('appSidebar');
    const backdrop = document.getElementById('sidebarBackdrop');
    if (sidebar && backdrop) {
        sidebar.classList.toggle('open');
        backdrop.classList.toggle('open');
    }
}

function showToast(message, type = 'info') {
    let container = document.getElementById('toastContainer');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toastContainer';
        container.style.cssText =
            'position:fixed;bottom:22px;right:22px;z-index:999;display:flex;flex-direction:column;gap:10px;max-width:360px;';
        document.body.appendChild(container);
    }
    const toast = document.createElement('div');
    toast.className = `alert alert-${type} glass-card`;
    toast.style.marginBottom = '0';
    toast.innerHTML = `<span>${escapeHtml(message)}</span>`;
    container.appendChild(toast);
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateY(8px)';
        setTimeout(() => toast.remove(), 260);
    }, 3400);
}

function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

document.addEventListener('DOMContentLoaded', () => {
    const backdrop = document.getElementById('sidebarBackdrop');
    if (backdrop) {
        backdrop.addEventListener('click', toggleSidebar);
    }

    document.querySelectorAll('[data-password-toggle]').forEach((button) => {
        const passwordInput = document.getElementById(button.dataset.target);
        if (!passwordInput) {
            return;
        }

        button.addEventListener('click', () => {
            const showPassword = passwordInput.type === 'password';
            passwordInput.type = showPassword ? 'text' : 'password';
            button.textContent = showPassword ? 'Hide' : 'Show';
            button.setAttribute('aria-label', `${showPassword ? 'Hide' : 'Show'} password`);
            button.setAttribute('aria-pressed', String(showPassword));
        });
    });

    const courseSelect = document.getElementById('study-course-select');
    const customCourseField = document.querySelector('[data-custom-course-field]');
    const customCourseInput = document.getElementById('custom-study-course');
    if (courseSelect && customCourseField && customCourseInput) {
        const updateCustomCourseField = () => {
            const isCustomCourse = courseSelect.value === '__other__';
            customCourseField.hidden = !isCustomCourse;
            customCourseInput.required = isCustomCourse;
        };
        courseSelect.addEventListener('change', updateCustomCourseField);
        updateCustomCourseField();
    }
});
