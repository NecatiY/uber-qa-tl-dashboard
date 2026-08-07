// ============================================
// QUALITY AUDIT TRACKER - JavaScript
// ============================================

document.addEventListener('DOMContentLoaded', () => {
    initTheme();
    initSidebar();
    initTabs();
    initMultiStepForm();
    initToasts();
    initFormValidation();
});

// ============================================
// Theme Toggle
// ============================================

function initTheme() {
    const themeToggle = document.getElementById('themeToggle');
    const html = document.documentElement;
    const sunIcon = document.querySelector('.sun-icon');
    const moonIcon = document.querySelector('.moon-icon');

    // Load saved theme or detect system preference
    const savedTheme = localStorage.getItem('theme');
    const systemPrefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    const theme = savedTheme || (systemPrefersDark ? 'dark' : 'light');

    setTheme(theme);

    if (themeToggle) {
        themeToggle.addEventListener('click', () => {
            const currentTheme = html.getAttribute('data-theme');
            const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
            setTheme(newTheme);
            localStorage.setItem('theme', newTheme);
        });
    }

    function setTheme(theme) {
        html.setAttribute('data-theme', theme);
        if (sunIcon && moonIcon) {
            sunIcon.style.display = theme === 'dark' ? 'none' : 'block';
            moonIcon.style.display = theme === 'dark' ? 'block' : 'none';
        }
    }
}

// ============================================
// Sidebar Toggle (Mobile)
// ============================================

function initSidebar() {
    const menuToggle = document.getElementById('menuToggle');
    const sidebar = document.getElementById('sidebar');
    const overlay = document.getElementById('sidebarOverlay');

    if (menuToggle && sidebar) {
        menuToggle.addEventListener('click', () => {
            sidebar.classList.toggle('open');
            overlay.classList.toggle('show');
        });
    }

    if (overlay) {
        overlay.addEventListener('click', () => {
            sidebar.classList.remove('open');
            overlay.classList.remove('show');
        });
    }
}

// ============================================
// Tabs
// ============================================

function initTabs() {
    const tabContainers = document.querySelectorAll('.tabs');

    tabContainers.forEach(container => {
        const tabs = container.querySelectorAll('.tab');
        const contentContainer = container.nextElementSibling;

        tabs.forEach(tab => {
            tab.addEventListener('click', () => {
                const targetId = tab.getAttribute('data-tab');

                // Update active tab
                tabs.forEach(t => t.classList.remove('active'));
                tab.classList.add('active');

                // Update active content
                if (contentContainer) {
                    const contents = contentContainer.querySelectorAll('.tab-content');
                    contents.forEach(content => {
                        content.classList.remove('active');
                        if (content.id === targetId) {
                            content.classList.add('active');
                        }
                    });
                }
            });
        });
    });
}

// ============================================
// Multi-Step Form
// ============================================

function initMultiStepForm() {
    const multiStepForms = document.querySelectorAll('[data-multi-step]');

    multiStepForms.forEach(form => {
        const steps = form.querySelectorAll('.step');
        const panels = form.querySelectorAll('.step-panel');
        const nextBtns = form.querySelectorAll('[data-next]');
        const prevBtns = form.querySelectorAll('[data-prev]');
        let currentStep = 0;

        function updateSteps() {
            steps.forEach((step, index) => {
                step.classList.remove('active', 'completed');
                if (index === currentStep) {
                    step.classList.add('active');
                } else if (index < currentStep) {
                    step.classList.add('completed');
                }
            });

            panels.forEach((panel, index) => {
                panel.classList.remove('active');
                if (index === currentStep) {
                    panel.classList.add('active');
                }
            });

            // Update connector lines
            const connectors = form.querySelectorAll('.step-connector');
            connectors.forEach((connector, index) => {
                connector.classList.toggle('completed', index < currentStep);
            });
        }

        nextBtns.forEach(btn => {
            btn.addEventListener('click', () => {
                if (validateStep(currentStep, form)) {
                    if (currentStep < steps.length - 1) {
                        currentStep++;
                        updateSteps();
                    }
                }
            });
        });

        prevBtns.forEach(btn => {
            btn.addEventListener('click', () => {
                if (currentStep > 0) {
                    currentStep--;
                    updateSteps();
                }
            });
        });

        // Initialize
        updateSteps();
    });
}

function validateStep(stepIndex, form) {
    const currentPanel = form.querySelectorAll('.step-panel')[stepIndex];
    if (!currentPanel) return true;

    const requiredFields = currentPanel.querySelectorAll('[required]');
    let isValid = true;

    requiredFields.forEach(field => {
        if (!field.value.trim()) {
            isValid = false;
            field.classList.add('error');
            showFieldError(field, 'This field is required');
        } else {
            field.classList.remove('error');
            clearFieldError(field);
        }
    });

    return isValid;
}

function showFieldError(field, message) {
    clearFieldError(field);
    const error = document.createElement('div');
    error.className = 'form-error';
    error.textContent = message;
    field.parentNode.appendChild(error);
}

function clearFieldError(field) {
    const existingError = field.parentNode.querySelector('.form-error');
    if (existingError) {
        existingError.remove();
    }
}

// ============================================
// Toast Notifications
// ============================================

function initToasts() {
    // Show success toast if URL has success param
    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.get('success')) {
        showToast('Success!', 'Operation completed successfully.', 'success');
        removeQueryParam('success');
    }
    if (urlParams.get('uploaded')) {
        showToast('Upload Complete', `${urlParams.get('uploaded')} records uploaded.`, 'success');
        removeQueryParam('uploaded');
    }
    if (urlParams.get('exported')) {
        showToast('Export Complete', `${urlParams.get('exported')} records exported.`, 'success');
        removeQueryParam('exported');
    }
    if (urlParams.get('error')) {
        showToast('Error', urlParams.get('error'), 'error');
        removeQueryParam('error');
    }
}

function showToast(title, message, type = 'info') {
    const container = document.getElementById('toastContainer');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <div class="toast-content">
            <div class="toast-title">${title}</div>
            <div class="toast-message">${message}</div>
        </div>
    `;

    container.appendChild(toast);

    // Auto remove after 5 seconds
    setTimeout(() => {
        toast.style.animation = 'slideIn 0.3s ease reverse';
        setTimeout(() => toast.remove(), 300);
    }, 5000);
}

function removeQueryParam(param) {
    const url = new URL(window.location);
    url.searchParams.delete(param);
    window.history.replaceState({}, '', url);
}

// ============================================
// Form Validation
// ============================================

function initFormValidation() {
    const forms = document.querySelectorAll('form');

    forms.forEach(form => {
        form.addEventListener('submit', (e) => {
            const requiredFields = form.querySelectorAll('[required]');
            let isValid = true;

            requiredFields.forEach(field => {
                if (!field.value.trim()) {
                    isValid = false;
                    field.classList.add('error');
                    showFieldError(field, 'This field is required');
                } else {
                    field.classList.remove('error');
                    clearFieldError(field);
                }
            });

            if (!isValid) {
                e.preventDefault();
                // Scroll to first error
                const firstError = form.querySelector('.error');
                if (firstError) {
                    firstError.scrollIntoView({ behavior: 'smooth', block: 'center' });
                    firstError.focus();
                }
            }
        });

        // Clear error on input
        form.querySelectorAll('[required]').forEach(field => {
            field.addEventListener('input', () => {
                if (field.value.trim()) {
                    field.classList.remove('error');
                    clearFieldError(field);
                }
            });
        });
    });
}

// ============================================
// Agent Management
// ============================================

function toggleNewAgent() {
    const form = document.getElementById('new-agent-form');
    if (form) {
        form.style.display = form.style.display === 'none' ? 'flex' : 'none';
    }
}

async function addAgent() {
    const nameInput = document.getElementById('new_agent_name');
    const teamInput = document.querySelector('input[name="new_agent_team"]');

    if (!nameInput || !nameInput.value.trim()) {
        showToast('Error', 'Please enter an agent name', 'error');
        return;
    }

    const formData = new FormData();
    formData.append('name', nameInput.value.trim());
    formData.append('team', teamInput ? teamInput.value.trim() : '');

    try {
        const response = await fetch('/agent', {
            method: 'POST',
            body: formData
        });

        if (response.ok) {
            // Add to select dropdown
            const select = document.getElementById('agent_name');
            if (select) {
                const option = document.createElement('option');
                option.value = nameInput.value.trim();
                option.textContent = nameInput.value.trim();
                option.selected = true;
                select.appendChild(option);
            }

            // Clear and hide form
            nameInput.value = '';
            if (teamInput) teamInput.value = '';
            toggleNewAgent();

            showToast('Agent Added', `${nameInput.value || 'Agent'} has been added.`, 'success');
        }
    } catch (error) {
        showToast('Error', 'Failed to add agent', 'error');
    }
}

// ============================================
// Dropdown
// ============================================

function toggleDropdown(id) {
    const menu = document.getElementById(id);
    if (menu) {
        menu.classList.toggle('show');
    }
}

// Close dropdowns when clicking outside
document.addEventListener('click', (e) => {
    if (!e.target.closest('.dropdown')) {
        document.querySelectorAll('.dropdown-menu.show').forEach(menu => {
            menu.classList.remove('show');
        });
    }
});

// ============================================
// Utility Functions
// ============================================

function formatDate(dateString) {
    const options = { year: 'numeric', month: 'short', day: 'numeric' };
    return new Date(dateString).toLocaleDateString('en-US', options);
}

function formatNumber(num, decimals = 0) {
    return num.toFixed(decimals);
}

// Enter key moves to next field
document.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && e.target.tagName !== 'TEXTAREA' && e.target.tagName !== 'BUTTON') {
        e.preventDefault();
        const form = e.target.form;
        if (form) {
            const inputs = Array.from(form.querySelectorAll('input, select, textarea'));
            const index = inputs.indexOf(e.target);
            if (index < inputs.length - 1) {
                inputs[index + 1].focus();
            }
        }
    }
});
