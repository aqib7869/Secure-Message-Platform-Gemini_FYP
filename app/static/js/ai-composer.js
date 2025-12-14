// app/static/js/ai-composer.js
document.addEventListener('DOMContentLoaded', function() {
    const aiComposer = {
        init() {
            this.bindEvents();
            this.loadTemplates();
        },
        
        bindEvents() {
            // Generate button
            const generateBtn = document.getElementById('generateContent');
            if (generateBtn) {
                generateBtn.addEventListener('click', () => this.generateContent());
            }
            
            // Quick prompts
            const quickPrompts = document.querySelectorAll('.quick-prompt');
            quickPrompts.forEach(prompt => {
                prompt.addEventListener('click', (e) => {
                    e.preventDefault();
                    const text = prompt.getAttribute('data-prompt');
                    document.getElementById('prompt').value = text;
                });
            });
            
            // Tone select
            const toneSelect = document.getElementById('tone');
            if (toneSelect) {
                toneSelect.addEventListener('change', () => this.updatePreview());
            }
            
            // Writing style select
            const styleSelect = document.getElementById('writing_style');
            if (styleSelect) {
                styleSelect.addEventListener('change', () => this.updatePreview());
            }
            
            // Length select
            const lengthSelect = document.getElementById('length');
            if (lengthSelect) {
                lengthSelect.addEventListener('change', () => this.updatePreview());
            }
            
            // Copy to clipboard
            const copyBtn = document.getElementById('copyResult');
            if (copyBtn) {
                copyBtn.addEventListener('click', () => this.copyToClipboard());
            }
            
            // Use in message
            const useInMessageBtn = document.getElementById('useInMessage');
            if (useInMessageBtn) {
                useInMessageBtn.addEventListener('click', () => this.useInMessage());
            }
            
            // Real-time prompt validation
            const promptInput = document.getElementById('prompt');
            if (promptInput) {
                promptInput.addEventListener('input', () => this.validatePrompt());
            }
        },
        
        validatePrompt() {
            const prompt = document.getElementById('prompt').value;
            const generateBtn = document.getElementById('generateContent');
            const counter = document.getElementById('promptCounter');
            
            if (counter) {
                counter.textContent = `${prompt.length}/500`;
                
                if (prompt.length > 450) {
                    counter.style.color = '#e74c3c';
                } else if (prompt.length > 300) {
                    counter.style.color = '#f39c12';
                } else {
                    counter.style.color = '#27ae60';
                }
            }
            
            if (generateBtn) {
                generateBtn.disabled = prompt.length < 10 || prompt.length > 500;
            }
        },
        
        async generateContent() {
            const prompt = document.getElementById('prompt').value;
            const writingStyle = document.getElementById('writing_style').value;
            const tone = document.getElementById('tone').value;
            const length = document.getElementById('length').value;
            
            if (!prompt || prompt.length < 10) {
                this.showAlert('Please enter a more detailed prompt (at least 10 characters).', 'error');
                return;
            }
            
            const generateBtn = document.getElementById('generateContent');
            const resultArea = document.getElementById('result');
            const loadingIndicator = document.getElementById('loadingIndicator');
            
            // Show loading state
            generateBtn.disabled = true;
            generateBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Generating...';
            loadingIndicator.classList.remove('d-none');
            resultArea.classList.add('d-none');
            
            try {
                const response = await fetch('/ai/write', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/x-www-form-urlencoded',
                    },
                    body: new URLSearchParams({
                        'prompt': prompt,
                        'writing_style': writingStyle,
                        'tone': tone,
                        'length': length
                    })
                });
                
                if (response.ok) {
                    const html = await response.text();
                    const parser = new DOMParser();
                    const doc = parser.parseFromString(html, 'text/html');
                    const resultElement = doc.getElementById('result');
                    
                    if (resultElement) {
                        resultArea.value = resultElement.textContent || resultElement.innerText;
                        this.showResult();
                        this.showAlert('Content generated successfully!', 'success');
                    } else {
                        throw new Error('No result found in response');
                    }
                } else {
                    throw new Error('Network response was not ok');
                }
            } catch (error) {
                console.error('Error generating content:', error);
                this.showAlert('Failed to generate content. Please try again.', 'error');
            } finally {
                // Reset loading state
                generateBtn.disabled = false;
                generateBtn.innerHTML = '<i class="fas fa-magic"></i> Generate Content';
                loadingIndicator.classList.add('d-none');
            }
        },
        
        showResult() {
            const resultArea = document.getElementById('result');
            const resultSection = document.getElementById('resultSection');
            
            if (resultArea.value.trim()) {
                resultSection.classList.remove('d-none');
                resultArea.classList.remove('d-none');
                
                // Smooth scroll to result
                resultSection.scrollIntoView({ behavior: 'smooth' });
            }
        },
        
        updatePreview() {
            const preview = document.getElementById('settingsPreview');
            if (!preview) return;
            
            const writingStyle = document.getElementById('writing_style').value;
            const tone = document.getElementById('tone').value;
            const length = document.getElementById('length').value;
            
            preview.textContent = `Style: ${writingStyle}, Tone: ${tone}, Length: ${length}`;
        },
        
        async copyToClipboard() {
            const resultArea = document.getElementById('result');
            
            try {
                await navigator.clipboard.writeText(resultArea.value);
                this.showAlert('Content copied to clipboard!', 'success');
                
                // Visual feedback
                const copyBtn = document.getElementById('copyResult');
                const originalText = copyBtn.innerHTML;
                copyBtn.innerHTML = '<i class="fas fa-check"></i> Copied!';
                
                setTimeout(() => {
                    copyBtn.innerHTML = originalText;
                }, 2000);
            } catch (err) {
                console.error('Failed to copy text: ', err);
                this.showAlert('Failed to copy to clipboard.', 'error');
            }
        },
        
        useInMessage() {
            const result = document.getElementById('result').value;
            
            // Store in session storage for use in message composer
            sessionStorage.setItem('aiGeneratedContent', result);
            
            this.showAlert('Content saved. You can now paste it in your message composer.', 'success');
            
            // Offer to redirect to message composer
            if (confirm('Would you like to go to the message composer now?')) {
                window.location.href = '/compose';
            }
        },
        
        loadTemplates() {
            const templates = {
                'professional-email': 'Write a professional email to a colleague about project updates...',
                'casual-message': 'Compose a friendly message to check in with a team member...',
                'meeting-invite': 'Draft a meeting invitation with clear agenda items...',
                'thank-you-note': 'Write a sincere thank you note for collaboration...',
                'announcement': 'Create an announcement for important news or updates...'
            };
            
            const templateContainer = document.getElementById('templateButtons');
            if (templateContainer) {
                for (const [key, template] of Object.entries(templates)) {
                    const button = document.createElement('button');
                    button.type = 'button';
                    button.className = 'btn btn-outline-primary btn-sm me-2 mb-2';
                    button.textContent = this.formatTemplateName(key);
                    button.addEventListener('click', () => {
                        document.getElementById('prompt').value = template;
                        this.validatePrompt();
                    });
                    templateContainer.appendChild(button);
                }
            }
        },
        
        formatTemplateName(name) {
            return name.split('-')
                .map(word => word.charAt(0).toUpperCase() + word.slice(1))
                .join(' ');
        },
        
        showAlert(message, type = 'info') {
            // Remove existing alerts
            const existingAlerts = document.querySelectorAll('.alert-ai');
            existingAlerts.forEach(alert => alert.remove());
            
            const alertDiv = document.createElement('div');
            alertDiv.className = `alert alert-${type} alert-ai fade-in`;
            alertDiv.innerHTML = `
                <div class="d-flex align-items-center justify-content-between">
                    <div>
                        <i class="fas fa-${this.getAlertIcon(type)} me-2"></i>
                        <span>${message}</span>
                    </div>
                    <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
                </div>
            `;
            
            const container = document.querySelector('.ai-composer') || document.body;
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
        },
        
        getAlertIcon(type) {
            const icons = {
                'success': 'check-circle',
                'error': 'exclamation-circle',
                'warning': 'exclamation-triangle',
                'info': 'info-circle'
            };
            return icons[type] || 'info-circle';
        },
        
        // Advanced features
        suggestImprovements() {
            const text = document.getElementById('result').value;
            if (!text.trim()) {
                this.showAlert('Please generate some content first.', 'warning');
                return;
            }
            
            // This would call an AI endpoint for improvements
            this.showAlert('Improvement suggestions feature would be implemented here.', 'info');
        },
        
        analyzeTone() {
            const text = document.getElementById('result').value;
            if (!text.trim()) {
                this.showAlert('Please generate some content first.', 'warning');
                return;
            }
            
            // This would analyze the tone of the generated content
            this.showAlert('Tone analysis feature would be implemented here.', 'info');
        }
    };
    
    // Initialize the AI composer
    aiComposer.init();
    
    // Keyboard shortcuts
    document.addEventListener('keydown', function(e) {
        // Ctrl+Enter to generate (Windows/Linux)
        // Cmd+Enter to generate (Mac)
        if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
            e.preventDefault();
            aiComposer.generateContent();
        }
        
        // Escape to clear
        if (e.key === 'Escape') {
            const promptInput = document.getElementById('prompt');
            if (promptInput && document.activeElement === promptInput) {
                promptInput.value = '';
                aiComposer.validatePrompt();
            }
        }
    });
    
    // Auto-save draft
    let saveTimeout;
    const promptInput = document.getElementById('prompt');
    if (promptInput) {
        promptInput.addEventListener('input', () => {
            clearTimeout(saveTimeout);
            saveTimeout = setTimeout(() => {
                const draft = promptInput.value;
                if (draft) {
                    localStorage.setItem('aiComposerDraft', draft);
                }
            }, 1000);
        });
        
        // Load draft on page load
        const savedDraft = localStorage.getItem('aiComposerDraft');
        if (savedDraft) {
            promptInput.value = savedDraft;
            aiComposer.validatePrompt();
        }
    }
});