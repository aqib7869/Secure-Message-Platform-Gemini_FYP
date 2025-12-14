// Master Responsive JavaScript - Complete Layout Solution
document.addEventListener('DOMContentLoaded', function() {
    // Initialize responsive functionality
    initResponsiveLayout();
    initSidebarToggle();
    initResponsiveNavbar();
    initResponsiveTables();
    initResponsiveCards();
    initFlashMessages();
});

// Initialize responsive layout
function initResponsiveLayout() {
    // Add responsive classes to body
    document.body.classList.add('responsive-layout');
    
    // Handle window resize
    window.addEventListener('resize', function() {
        handleWindowResize();
    });
    
    // Initial resize handling
    handleWindowResize();
}

// Handle window resize events
function handleWindowResize() {
    const windowWidth = window.innerWidth;
    const sidebar = document.querySelector('.sidebar');
    const mainContent = document.querySelector('.main-content');
    const sidebarOverlay = document.querySelector('.sidebar-overlay');
    
    if (windowWidth >= 768) {
        // Desktop view
        if (sidebar) {
            sidebar.classList.remove('show');
        }
        if (sidebarOverlay) {
            sidebarOverlay.classList.remove('show');
        }
        if (mainContent) {
            mainContent.style.marginLeft = sidebar ? '280px' : '0';
        }
    } else {
        // Mobile view
        if (mainContent) {
            mainContent.style.marginLeft = '0';
        }
    }
}

// Initialize sidebar toggle functionality
function initSidebarToggle() {
    const navbarToggler = document.querySelector('.navbar-toggler');
    const sidebar = document.querySelector('.sidebar');
    const sidebarOverlay = document.querySelector('.sidebar-overlay');
    
    // Create sidebar overlay if it doesn't exist
    if (!sidebarOverlay && sidebar) {
        const overlay = document.createElement('div');
        overlay.className = 'sidebar-overlay';
        overlay.id = 'sidebarOverlay';
        document.body.appendChild(overlay);
    }
    
    // Toggle sidebar on navbar toggler click
    if (navbarToggler && sidebar) {
        navbarToggler.addEventListener('click', function(e) {
            e.preventDefault();
            toggleSidebar();
        });
    }
    
    // Close sidebar when clicking overlay
    const overlay = document.getElementById('sidebarOverlay');
    if (overlay) {
        overlay.addEventListener('click', function() {
            closeSidebar();
        });
    }
    
    // Close sidebar on escape key
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') {
            closeSidebar();
        }
    });
}

// Toggle sidebar visibility
function toggleSidebar() {
    const sidebar = document.querySelector('.sidebar');
    const overlay = document.getElementById('sidebarOverlay');
    
    if (sidebar) {
        sidebar.classList.toggle('show');
    }
    if (overlay) {
        overlay.classList.toggle('show');
    }
}

// Close sidebar
function closeSidebar() {
    const sidebar = document.querySelector('.sidebar');
    const overlay = document.getElementById('sidebarOverlay');
    
    if (sidebar) {
        sidebar.classList.remove('show');
    }
    if (overlay) {
        overlay.classList.remove('show');
    }
}

// Initialize responsive navbar
function initResponsiveNavbar() {
    const navbar = document.querySelector('.navbar');
    const navbarCollapse = document.querySelector('.navbar-collapse');
    
    // Handle navbar collapse on mobile
    if (navbar && navbarCollapse) {
        const navLinks = navbarCollapse.querySelectorAll('.nav-link');
        
        navLinks.forEach(link => {
            link.addEventListener('click', function() {
                if (window.innerWidth < 768) {
                    const bsCollapse = bootstrap.Collapse.getInstance(navbarCollapse);
                    if (bsCollapse) {
                        bsCollapse.hide();
                    }
                }
            });
        });
    }
}

// Initialize responsive tables
function initResponsiveTables() {
    const tables = document.querySelectorAll('table:not(.table-responsive table)');
    
    tables.forEach(table => {
        if (!table.closest('.table-responsive')) {
            const wrapper = document.createElement('div');
            wrapper.className = 'table-responsive';
            table.parentNode.insertBefore(wrapper, table);
            wrapper.appendChild(table);
        }
    });
}

// Initialize responsive cards
function initResponsiveCards() {
    const cards = document.querySelectorAll('.card');
    
    cards.forEach(card => {
        // Ensure cards don't overflow
        card.style.maxWidth = '100%';
        card.style.overflow = 'hidden';
        
        // Handle card images
        const cardImages = card.querySelectorAll('img');
        cardImages.forEach(img => {
            img.style.maxWidth = '100%';
            img.style.height = 'auto';
        });
    });
}

// Initialize flash messages
function initFlashMessages() {
    const flashMessages = document.querySelectorAll('.alert');
    
    flashMessages.forEach(alert => {
        // Auto-hide flash messages after 5 seconds
        setTimeout(() => {
            if (alert.parentNode) {
                alert.style.opacity = '0';
                alert.style.transform = 'translateY(-20px)';
                setTimeout(() => {
                    if (alert.parentNode) {
                        alert.parentNode.removeChild(alert);
                    }
                }, 500);
            }
        }, 5000);
    });
}

// Utility functions for responsive behavior
const ResponsiveUtils = {
    // Check if device is mobile
    isMobile: function() {
        return window.innerWidth < 768;
    },
    
    // Check if device is tablet
    isTablet: function() {
        return window.innerWidth >= 768 && window.innerWidth < 992;
    },
    
    // Check if device is desktop
    isDesktop: function() {
        return window.innerWidth >= 992;
    },
    
    // Get current breakpoint
    getCurrentBreakpoint: function() {
        const width = window.innerWidth;
        if (width < 576) return 'xs';
        if (width < 768) return 'sm';
        if (width < 992) return 'md';
        if (width < 1200) return 'lg';
        if (width < 1400) return 'xl';
        return 'xxl';
    },
    
    // Debounce function for resize events
    debounce: function(func, wait) {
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
};

// Export for global use
window.ResponsiveUtils = ResponsiveUtils;

// Handle orientation change
window.addEventListener('orientationchange', function() {
    setTimeout(handleWindowResize, 100);
});

// Handle touch events for better mobile experience
if ('ontouchstart' in window) {
    document.body.classList.add('touch-device');
    
    // Improve touch scrolling
    document.addEventListener('touchstart', function() {}, { passive: true });
    document.addEventListener('touchmove', function() {}, { passive: true });
}

// Optimize for high DPI displays
if (window.devicePixelRatio > 1) {
    document.body.classList.add('high-dpi');
}

// Handle reduced motion preference
if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    document.body.classList.add('reduced-motion');
}

// Handle dark mode preference
if (window.matchMedia('(prefers-color-scheme: dark)').matches) {
    document.body.classList.add('dark-mode-preferred');
}

// Performance optimization: Use requestAnimationFrame for smooth animations
function smoothResize() {
    let resizeTimer;
    window.addEventListener('resize', function() {
        clearTimeout(resizeTimer);
        resizeTimer = setTimeout(function() {
            requestAnimationFrame(handleWindowResize);
        }, 100);
    });
}

// Initialize smooth resize handling
smoothResize();