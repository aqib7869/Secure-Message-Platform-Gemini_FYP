// app/static/js/profile.js
document.addEventListener('DOMContentLoaded', function() {
    // Profile picture preview
    const profilePictureInput = document.getElementById('profile_picture');
    const profilePicturePreview = document.getElementById('profile_picture_preview');
    
    if (profilePictureInput && profilePicturePreview) {
        profilePictureInput.addEventListener('change', function(e) {
            const file = e.target.files[0];
            if (file) {
                if (!file.type.startsWith('image/')) {
                    showAlert('Please select an image file.', 'error');
                    this.value = '';
                    return;
                }
                
                if (file.size > 5 * 1024 * 1024) { // 5MB limit
                    showAlert('Image size must be less than 5MB.', 'error');
                    this.value = '';
                    return;
                }
                
                const reader = new FileReader();
                reader.onload = function(e) {
                    profilePicturePreview.src = e.target.result;
                    profilePicturePreview.style.display = 'block';
                };
                reader.readAsDataURL(file);
            }
        });
    }
    
    // Bio character counter
    const bioTextarea = document.getElementById('bio');
    const bioCounter = document.getElementById('bio_counter');
    
    if (bioTextarea && bioCounter) {
        bioTextarea.addEventListener('input', function() {
            const currentLength = this.value.length;
            const maxLength = this.getAttribute('maxlength') || 500;
            bioCounter.textContent = `${currentLength}/${maxLength}`;
            
            if (currentLength > maxLength * 0.8) {
                bioCounter.style.color = '#e74c3c';
            } else if (currentLength > maxLength * 0.6) {
                bioCounter.style.color = '#f39c12';
            } else {
                bioCounter.style.color = '#27ae60';
            }
        });
        
        // Initialize counter
        bioTextarea.dispatchEvent(new Event('input'));
    }
    
    // Password change form validation
    const changePasswordForm = document.getElementById('changePasswordForm');
    if (changePasswordForm) {
        changePasswordForm.addEventListener('submit', function(e) {
            const currentPassword = document.getElementById('current_password');
            const newPassword = document.getElementById('new_password');
            const confirmPassword = document.getElementById('confirm_password');
            
            let isValid = true;
            
            // Validate current password
            if (!currentPassword.value.trim()) {
                showFieldError(currentPassword, 'Current password is required.');
                isValid = false;
            } else {
                clearFieldError(currentPassword);
            }
            
            // Validate new password
            if (!newPassword.value.trim()) {
                showFieldError(newPassword, 'New password is required.');
                isValid = false;
            } else if (newPassword.value.length < 8) {
                showFieldError(newPassword, 'Password must be at least 8 characters long.');
                isValid = false;
            } else {
                clearFieldError(newPassword);
            }
            
            // Validate password match
            if (newPassword.value !== confirmPassword.value) {
                showFieldError(confirmPassword, 'Passwords do not match.');
                isValid = false;
            } else {
                clearFieldError(confirmPassword);
            }
            
            if (!isValid) {
                e.preventDefault();
                showAlert('Please fix the errors below.', 'error');
            }
        });
    }
    
    // Delete account confirmation
    const deleteAccountBtn = document.getElementById('deleteAccountBtn');
    if (deleteAccountBtn) {
        deleteAccountBtn.addEventListener('click', function(e) {
            e.preventDefault();
            
            const password = prompt('Please enter your password to confirm account deletion:');
            if (!password) {
                return;
            }
            
            // Create a hidden form and submit it
            const form = document.createElement('form');
            form.method = 'POST';
            form.action = this.href;
            
            const passwordInput = document.createElement('input');
            passwordInput.type = 'hidden';
            passwordInput.name = 'password';
            passwordInput.value = password;
            
            form.appendChild(passwordInput);
            document.body.appendChild(form);
            form.submit();
        });
    }
    
    // Load user statistics with delay to ensure DOM is ready
    setTimeout(loadUserStats, 100);
    
    // Tab functionality for profile sections
    const profileTabs = document.querySelectorAll('.profile-tab');
    profileTabs.forEach(tab => {
        tab.addEventListener('click', function(e) {
            e.preventDefault();
            
            const targetId = this.getAttribute('data-target');
            showProfileSection(targetId);
            
            // Update active tab
            profileTabs.forEach(t => t.classList.remove('active'));
            this.classList.add('active');
        });
    });
    
    function showProfileSection(sectionId) {
        const sections = document.querySelectorAll('.profile-section');
        sections.forEach(section => {
            section.classList.remove('active');
        });
        
        const targetSection = document.getElementById(sectionId);
        if (targetSection) {
            targetSection.classList.add('active');
        }
    }
    
    async function loadUserStats() {
        const statsContainer = document.getElementById('userStats');
        if (!statsContainer) return;
        
        try {
            const response = await fetch('/api/profile/stats');
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            
            const data = await response.json();
            statsContainer.innerHTML = `
                <div class="row text-center">
                    <div class="col-6 col-md-3 mb-3">
                        <div class="stat-card">
                            <div class="stat-number text-primary">${data.sent_messages}</div>
                            <div class="stat-label">Messages Sent</div>
                        </div>
                    </div>
                    <div class="col-6 col-md-3 mb-3">
                        <div class="stat-card">
                            <div class="stat-number text-success">${data.received_messages}</div>
                            <div class="stat-label">Messages Received</div>
                        </div>
                    </div>
                    <div class="col-6 col-md-3 mb-3">
                        <div class="stat-card">
                            <div class="stat-number text-info">${data.communities}</div>
                            <div class="stat-label">Communities</div>
                        </div>
                    </div>
                    <div class="col-6 col-md-3 mb-3">
                        <div class="stat-card">
                            <div class="stat-number text-warning">${data.groups}</div>
                            <div class="stat-label">Groups</div>
                        </div>
                    </div>
                </div>
            `;
        } catch (error) {
            console.error('Error loading user stats:', error);
            statsContainer.innerHTML = `
                <div class="text-center py-3">
                    <i class="fas fa-exclamation-triangle text-warning mb-2"></i>
                    <p class="text-muted mb-0">Failed to load statistics</p>
                    <button class="btn btn-sm btn-outline-primary mt-2" onclick="loadUserStats()">Retry</button>
                </div>
            `;
        }
    }
    
    function showFieldError(field, message) {
        field.classList.add('is-invalid');
        
        let feedback = field.parentNode.querySelector('.invalid-feedback');
        if (!feedback) {
            feedback = document.createElement('div');
            feedback.className = 'invalid-feedback';
            field.parentNode.appendChild(feedback);
        }
        
        feedback.textContent = message;
    }
    
    function clearFieldError(field) {
        field.classList.remove('is-invalid');
        
        const feedback = field.parentNode.querySelector('.invalid-feedback');
        if (feedback) {
            feedback.remove();
        }
    }
    
    function showAlert(message, type = 'info') {
        // Remove existing alerts
        const existingAlerts = document.querySelectorAll('.alert-profile');
        existingAlerts.forEach(alert => alert.remove());
        
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-profile fade-in`;
        alertDiv.innerHTML = `
            <div class="d-flex align-items-center justify-content-between">
                <div>
                    <i class="fas fa-${getAlertIcon(type)} me-2"></i>
                    <span>${message}</span>
                </div>
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            </div>
        `;
        
        const container = document.querySelector('.container') || document.body;
        container.insertBefore(alertDiv, container.firstChild);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (alertDiv.parentNode) {
                alertDiv.style.opacity = '0';
                setTimeout(() => {
                    if (alertDiv.parentNode) {
                        alertDiv.parentNode.removeChild(alertDiv);
                    }
                }, 500);
            }
        }, 5000);
    }
    
    function getAlertIcon(type) {
        const icons = {
            'success': 'check-circle',
            'error': 'exclamation-circle',
            'warning': 'exclamation-triangle',
            'info': 'info-circle'
        };
        return icons[type] || 'info-circle';
    }
    
    // Export user data functionality
    const exportDataBtn = document.getElementById('exportDataBtn');
    if (exportDataBtn) {
        exportDataBtn.addEventListener('click', function() {
            if (confirm('This will export all your personal data. Continue?')) {
                this.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Exporting...';
                this.disabled = true;
                
                // Simulate export process
                setTimeout(() => {
                    showAlert('Data export feature would be implemented here.', 'info');
                    this.innerHTML = '<i class="fas fa-download"></i> Export My Data';
                    this.disabled = false;
                }, 2000);
            }
        });
    }
    
    // Theme preference
    const themeSelect = document.getElementById('theme_preference');
    if (themeSelect) {
        // Load saved theme
        const savedTheme = localStorage.getItem('theme') || 'light';
        themeSelect.value = savedTheme;
        applyTheme(savedTheme);
        
        themeSelect.addEventListener('change', function() {
            const theme = this.value;
            applyTheme(theme);
            localStorage.setItem('theme', theme);
        });
    }
    
    function applyTheme(theme) {
        document.body.setAttribute('data-theme', theme);
    }
    
    // Email notifications preferences
    const notificationForm = document.getElementById('notificationForm');
    if (notificationForm) {
        notificationForm.addEventListener('submit', function(e) {
            e.preventDefault();
            
            const formData = new FormData(this);
            // Simulate saving preferences
            showAlert('Notification preferences saved successfully!', 'success');
        });
    }
});