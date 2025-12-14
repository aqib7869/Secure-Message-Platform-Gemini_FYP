class CommunitiesManager {
    constructor() {
        this.initEventListeners();
        // Don't auto-load communities on pages that already have them rendered
        if (document.getElementById('communities-container')) {
            this.loadCommunities();
        }
    }

    initEventListeners() {
        // Community creation form
        const createForm = document.getElementById('create-community-form');
        if (createForm) {
            createForm.addEventListener('submit', this.handleCreateCommunity.bind(this));
        }

        // Join community buttons
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('join-community-btn')) {
                this.handleJoinCommunity(e);
            }
            
            if (e.target.classList.contains('leave-community-btn')) {
                this.handleLeaveCommunity(e);
            }
        });

        // Search functionality
        const searchInput = document.getElementById('community-search');
        if (searchInput) {
            searchInput.addEventListener('input', this.debounce(this.searchCommunities.bind(this), 300));
        }
    }

    async handleCreateCommunity(event) {
        event.preventDefault();
        
        const formData = new FormData(event.target);
        const communityData = {
            name: formData.get('name'),
            description: formData.get('description'),
            visibility: formData.get('visibility'),
            tags: formData.get('tags')?.split(',').map(tag => tag.trim()) || []
        };

        try {
            const response = await fetch('/communities/create', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(communityData)
            });

            const result = await response.json();

            if (result.success) {
                this.showNotification('Community created successfully!', 'success');
                this.loadCommunities();
                // Close modal if exists
                const modal = document.getElementById('create-community-modal');
                if (modal) {
                    modal.classList.remove('is-active');
                }
            } else {
                this.showNotification(result.error || 'Failed to create community', 'error');
            }
        } catch (error) {
            console.error('Community creation error:', error);
            this.showNotification('Network error. Please try again.', 'error');
        }
    }

    async handleJoinCommunity(event) {
        const communityId = event.target.dataset.communityId;
        
        try {
            const response = await fetch('/communities/join', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                'X-CSRFToken': this.getCSRFToken()
                },
                body: JSON.stringify({ community_id: communityId })
            });

            const result = await response.json();

            if (result.success) {
                this.showNotification('Successfully joined the community!', 'success');
                this.updateCommunityUI(communityId, true);
            } else {
                this.showNotification(result.error || 'Failed to join community', 'error');
            }
        } catch (error) {
            console.error('Join community error:', error);
            this.showNotification('Network error. Please try again.', 'error');
        }
    }

    async handleLeaveCommunity(event) {
        const communityId = event.target.dataset.communityId;
        
        if (!confirm('Are you sure you want to leave this community?')) {
            return;
        }

        try {
            const response = await fetch('/communities/leave', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCSRFToken()
                },
                body: JSON.stringify({ community_id: communityId })
            });

            const result = await response.json();

            if (result.success) {
                this.showNotification('Successfully left the community', 'info');
                this.updateCommunityUI(communityId, false);
            } else {
                this.showNotification(result.error || 'Failed to leave community', 'error');
            }
        } catch (error) {
            console.error('Leave community error:', error);
            this.showNotification('Network error. Please try again.', 'error');
        }
    }

    updateCommunityUI(communityId, isMember) {
        const joinBtn = document.querySelector(`.join-community-btn[data-community-id="${communityId}"]`);
        const leaveBtn = document.querySelector(`.leave-community-btn[data-community-id="${communityId}"]`);
        const memberBadge = document.querySelector(`.member-badge[data-community-id="${communityId}"]`);

        if (isMember) {
            if (joinBtn) joinBtn.style.display = 'none';
            if (leaveBtn) leaveBtn.style.display = 'inline-block';
            if (memberBadge) memberBadge.style.display = 'inline-block';
        } else {
            if (joinBtn) joinBtn.style.display = 'inline-block';
            if (leaveBtn) leaveBtn.style.display = 'none';
            if (memberBadge) memberBadge.style.display = 'none';
        }
    }

    async searchCommunities(event) {
        const searchTerm = event.target.value.trim();
        
        if (searchTerm.length < 2) {
            this.loadCommunities();
            return;
        }

        try {
            const response = await fetch(`/communities/search?q=${encodeURIComponent(searchTerm)}`);
            const communities = await response.json();
            this.renderCommunities(communities);
        } catch (error) {
            console.error('Search error:', error);
        }
    }

    async loadCommunities() {
        const container = document.getElementById('communities-container');
        if (!container) return;
        
        try {
            // Show loading state
            container.innerHTML = `
                <div class="text-center py-4">
                    <div class="spinner-border text-primary" role="status">
                        <span class="visually-hidden">Loading...</span>
                    </div>
                    <p class="mt-2 text-muted">Loading communities...</p>
                </div>
            `;
            
            const response = await fetch('/communities/list');
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            
            const communities = await response.json();
            this.renderCommunities(communities);
        } catch (error) {
            console.error('Load communities error:', error);
            container.innerHTML = `
                <div class="text-center py-4">
                    <i class="fas fa-exclamation-triangle fa-3x text-warning mb-3"></i>
                    <h5 class="text-muted">Failed to Load Communities</h5>
                    <p class="text-muted">Please refresh the page to try again.</p>
                    <button class="btn btn-primary" onclick="location.reload()">Refresh Page</button>
                </div>
            `;
        }
    }

    renderCommunities(communities) {
        const container = document.getElementById('communities-container');
        if (!container) return;

        if (communities.length === 0) {
            container.innerHTML = `
                <div class="text-center py-5">
                    <i class="fas fa-globe-americas fa-4x text-muted mb-3"></i>
                    <h4 class="text-muted">No communities found</h4>
                    <p class="text-muted">Be the first to create a community!</p>
                </div>
            `;
            return;
        }

        container.innerHTML = communities.map(community => `
            <div class="col-md-6 col-lg-4 mb-4">
                <div class="card community-card h-100">
                    <div class="community-cover">
                        ${community.cover_image && community.cover_image !== 'default_cover.jpg' ? 
                            `<img src="/static/images/covers/${community.cover_image}" alt="${community.name}" class="w-100 h-100" style="object-fit: cover;">` : 
                            ''
                        }
                        <div class="community-avatar">
                            ${community.name.charAt(0).toUpperCase()}
                        </div>
                    </div>
                    <div class="card-body" style="padding-top: 35px;">
                        <div class="d-flex justify-content-between align-items-start mb-2">
                            <h5 class="card-title mb-1">${community.name}</h5>
                            <span class="badge ${community.is_public ? 'bg-success' : 'bg-warning'}">
                                ${community.is_public ? 'Public' : 'Private'}
                            </span>
                        </div>
                        <p class="card-text text-muted small">
                            ${community.description ? 
                                (community.description.length > 100 ? 
                                    community.description.substring(0, 100) + '...' : 
                                    community.description
                                ) : 
                                'No description provided.'
                            }
                        </p>
                        <div class="community-meta">
                            <small class="text-muted">
                                <i class="fas fa-users me-1"></i>
                                ${community.member_count} member${community.member_count !== 1 ? 's' : ''}
                            </small>
                        </div>
                    </div>
                    <div class="card-footer bg-transparent">
                        <div class="d-flex gap-2">
                            ${community.is_member ? 
                                `<button class="btn btn-outline-danger btn-sm flex-fill leave-community-btn" data-community-id="${community.id}">
                                    <i class="fas fa-sign-out-alt me-1"></i> Leave
                                </button>` :
                                (community.is_public ? 
                                    `<button class="btn btn-success btn-sm flex-fill join-community-btn" data-community-id="${community.id}">
                                        <i class="fas fa-sign-in-alt me-1"></i> Join
                                    </button>` :
                                    `<button class="btn btn-secondary btn-sm flex-fill" disabled>
                                        <i class="fas fa-lock me-1"></i> Private
                                    </button>`
                                )
                            }
                            <a href="/communities/${community.id}" class="btn btn-primary btn-sm">
                                <i class="fas fa-eye me-1"></i> View
                            </a>
                        </div>
                    </div>
                </div>
            </div>
        `).join('');
    }

    debounce(func, wait) {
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

    getCSRFToken() {
        return document.querySelector('meta[name="csrf-token"]')?.getAttribute('content') || 
               document.querySelector('input[name="csrf_token"]')?.value;
    }

    showNotification(message, type) {
        // Use the global app manager's toast system if available
        if (window.appManager) {
            if (type === 'error') {
                window.appManager.showErrorToast(message);
            } else {
                window.appManager.showSuccessToast(message);
            }
            return;
        }
        
        // Fallback notification system
        const notification = document.createElement('div');
        notification.className = `alert alert-${type === 'error' ? 'danger' : 'success'} alert-dismissible fade show`;
        notification.style.cssText = 'position: fixed; top: 80px; right: 20px; z-index: 9999; min-width: 300px;';
        notification.innerHTML = `
            <i class="fas fa-${type === 'error' ? 'exclamation-circle' : 'check-circle'} me-2"></i>
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;

        document.body.appendChild(notification);

        setTimeout(() => {
            if (notification.parentNode) {
                notification.remove();
            }
        }, 5000);
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    new CommunitiesManager();
});