// app/static/js/main.js
class AppManager {
    constructor() {
        this.currentPage = null;
        this.isNavigating = false;
        this.init();
    }

    init() {
        this.bindEvents();
        this.setupErrorHandling();
        this.initializeComponents();
        console.log('🚀 Secure Messenger initialized');
    }

    bindEvents() {
        // Navigation prevention for duplicate renders
        document.addEventListener('click', (e) => {
            const link = e.target.closest('a');
            if (link && link.href && !link.target && !link.hasAttribute('download')) {
                this.handleNavigation(link, e);
            }
        });

        // Form submission handling
        document.addEventListener('submit', (e) => {
            this.handleFormSubmit(e);
        });

        // Window popstate for browser navigation
        window.addEventListener('popstate', (e) => {
            this.handlePopState(e);
        });

        // Error handling
        window.addEventListener('error', (e) => {
            this.handleGlobalError(e);
        });

        // Unhandled promise rejections
        window.addEventListener('unhandledrejection', (e) => {
            this.handlePromiseRejection(e);
        });
    }

    handleNavigation(link, event) {
        const href = link.getAttribute('href');
        
        // Skip external links, mailto, tel, etc.
        if (!href || href.startsWith('http') || href.startsWith('mailto:') || href.startsWith('tel:')) {
            return;
        }

        // Prevent duplicate navigation
        if (this.isNavigating || this.currentPage === href) {
            event.preventDefault();
            event.stopPropagation();
            return;
        }

        this.isNavigating = true;
        this.currentPage = href;

        // Show loading state
        this.showLoading();

        // Reset navigation flag after a timeout
        setTimeout(() => {
            this.isNavigating = false;
            this.hideLoading();
        }, 1000);
    }

    handleFormSubmit(event) {
        const form = event.target;
        const submitBtn = form.querySelector('button[type="submit"]');
        
        if (submitBtn) {
            submitBtn.classList.add('loading');
            submitBtn.disabled = true;
            
            // Re-enable button after 5 seconds if still disabled
            setTimeout(() => {
                if (submitBtn.disabled) {
                    submitBtn.classList.remove('loading');
                    submitBtn.disabled = false;
                }
            }, 5000);
        }
    }

    handlePopState(event) {
        this.showLoading();
        setTimeout(() => {
            this.hideLoading();
        }, 500);
    }

    setupErrorHandling() {
        // Override console.error to capture errors
        const originalError = console.error;
        console.error = (...args) => {
            originalError.apply(console, args);
            this.logError('Console Error', args.join(' '));
        };

        // AJAX error handling
        if (window.jQuery) {
            $(document).ajaxError((event, jqXHR, ajaxSettings, thrownError) => {
                this.logError('AJAX Error', `${ajaxSettings.url}: ${thrownError}`);
            });
        }
    }

    handleGlobalError(event) {
        const error = {
            message: event.message,
            filename: event.filename,
            lineno: event.lineno,
            colno: event.colno,
            error: event.error
        };
        this.logError('Global Error', JSON.stringify(error));
        this.showErrorToast('An unexpected error occurred');
    }

    handlePromiseRejection(event) {
        this.logError('Promise Rejection', event.reason?.message || event.reason);
        this.showErrorToast('An asynchronous operation failed');
    }

    logError(type, message) {
        const timestamp = new Date().toISOString();
        console.group(`🔴 ${type} at ${timestamp}`);
        console.error(message);
        console.groupEnd();

        // In production, send to error tracking service
        if (window.ENV === 'production') {
            this.reportError(type, message);
        }
    }

    reportError(type, message) {
        // Integrate with error reporting service (e.g., Sentry)
        try {
            fetch('/api/error-log', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ type, message, url: window.location.href })
            }).catch(() => {}); // Silent fail for error reporting errors
        } catch (e) {
            // Ignore errors in error reporting
        }
    }

    initializeComponents() {
        // Initialize tooltips
        if (typeof bootstrap !== 'undefined') {
            const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
            tooltipTriggerList.map(tooltipTriggerEl => new bootstrap.Tooltip(tooltipTriggerEl));
        }

        // Initialize popovers
        const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
        popoverTriggerList.map(popoverTriggerEl => new bootstrap.Popover(popoverTriggerEl));

        // Auto-dismiss alerts
        this.setupAutoDismissAlerts();
    }

    setupAutoDismissAlerts() {
        const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
        alerts.forEach(alert => {
            setTimeout(() => {
                if (alert.parentNode) {
                    const bsAlert = new bootstrap.Alert(alert);
                    bsAlert.close();
                }
            }, 5000);
        });
    }

    showLoading() {
        const spinner = document.getElementById('loadingSpinner');
        if (spinner) {
            spinner.classList.remove('d-none');
        }
    }

    hideLoading() {
        const spinner = document.getElementById('loadingSpinner');
        if (spinner) {
            spinner.classList.add('d-none');
        }
        // Also hide any page-specific loading indicators
        document.querySelectorAll('.loading-indicator').forEach(indicator => {
            indicator.style.display = 'none';
        });
    }

    showErrorToast(message) {
        this.showToast(message, 'danger');
    }

    showSuccessToast(message) {
        this.showToast(message, 'success');
    }

    showToast(message, type = 'info') {
        const toastContainer = document.getElementById('toastContainer') || this.createToastContainer();
        
        const toastId = 'toast-' + Date.now();
        const toast = document.createElement('div');
        toast.className = `toast align-items-center text-bg-${type} border-0 fade`;
        toast.setAttribute('role', 'alert');
        toast.setAttribute('aria-live', 'assertive');
        toast.setAttribute('aria-atomic', 'true');
        toast.id = toastId;
        
        toast.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">
                    <i class="fas fa-${this.getToastIcon(type)} me-2"></i>
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        `;
        
        toastContainer.appendChild(toast);
        
        const bsToast = new bootstrap.Toast(toast, { autohide: true, delay: 5000 });
        bsToast.show();
        
        toast.addEventListener('hidden.bs.toast', () => {
            toast.remove();
        });
    }

    createToastContainer() {
        const container = document.createElement('div');
        container.id = 'toastContainer';
        container.className = 'toast-container position-fixed top-0 end-0 p-3';
        container.style.zIndex = '9999';
        document.body.appendChild(container);
        return container;
    }

    getToastIcon(type) {
        const icons = {
            success: 'check-circle',
            danger: 'exclamation-circle',
            warning: 'exclamation-triangle',
            info: 'info-circle'
        };
        return icons[type] || 'info-circle';
    }

    // Utility method for safe DOM manipulation
    safeDOMUpdate(callback) {
        try {
            callback();
        } catch (error) {
            this.logError('DOM Update Error', error.message);
        }
    }

    // Method to prevent multiple event bindings
    safeEventBinding(element, event, handler) {
        if (!element._eventHandlers) {
            element._eventHandlers = {};
        }
        
        if (element._eventHandlers[event]) {
            element.removeEventListener(event, element._eventHandlers[event]);
        }
        
        element._eventHandlers[event] = handler;
        element.addEventListener(event, handler);
    }
}

// Initialize the application
document.addEventListener('DOMContentLoaded', () => {
    window.appManager = new AppManager();
    
    // Auto-hide notifications after 5 seconds
    setTimeout(() => {
        document.querySelectorAll('.alert:not(.alert-permanent)').forEach(alert => {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        });
    }, 5000);
});

// Utility functions
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

function throttle(func, limit) {
    let inThrottle;
    return function(...args) {
        if (!inThrottle) {
            func.apply(this, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { AppManager, debounce, throttle };
}