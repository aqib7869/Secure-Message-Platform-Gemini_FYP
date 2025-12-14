// app/static/js/theme.js
class ThemeManager {
    constructor() {
        this.currentTheme = this.getStoredTheme() || 'light';
        this.init();
    }

    init() {
        this.applyTheme(this.currentTheme);
        this.bindEvents();
    }

    bindEvents() {
        const themeToggle = document.getElementById('themeToggle');
        if (themeToggle) {
            themeToggle.addEventListener('click', () => this.toggleTheme());
        }

        // Listen for system theme changes
        if (window.matchMedia) {
            window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', e => {
                if (this.getStoredTheme() === 'system') {
                    this.applyTheme(e.matches ? 'dark' : 'light');
                }
            });
        }
    }

    getStoredTheme() {
        return localStorage.getItem('theme');
    }

    setStoredTheme(theme) {
        localStorage.setItem('theme', theme);
    }

    getSystemTheme() {
        if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
            return 'dark';
        }
        return 'light';
    }

    applyTheme(theme) {
        const html = document.documentElement;
        const themeIcon = document.getElementById('themeIcon');
        
        // Remove existing theme classes
        html.removeAttribute('data-theme');
        
        // Apply new theme
        if (theme === 'system') {
            const systemTheme = this.getSystemTheme();
            html.setAttribute('data-theme', systemTheme);
            this.currentTheme = systemTheme;
        } else {
            html.setAttribute('data-theme', theme);
            this.currentTheme = theme;
        }

        // Update theme icon
        if (themeIcon) {
            if (this.currentTheme === 'dark') {
                themeIcon.className = 'fas fa-sun';
                themeIcon.title = 'Switch to light mode';
            } else {
                themeIcon.className = 'fas fa-moon';
                themeIcon.title = 'Switch to dark mode';
            }
        }

        // Update stored preference
        this.setStoredTheme(theme);

        // Dispatch theme change event
        window.dispatchEvent(new CustomEvent('themeChanged', { detail: { theme: this.currentTheme } }));
    }

    toggleTheme() {
        const newTheme = this.currentTheme === 'light' ? 'dark' : 'light';
        this.applyTheme(newTheme);
    }

    // Utility methods
    isDarkMode() {
        return this.currentTheme === 'dark';
    }

    getCurrentTheme() {
        return this.currentTheme;
    }
}

// Initialize theme manager when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.themeManager = new ThemeManager();
});

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = ThemeManager;
}