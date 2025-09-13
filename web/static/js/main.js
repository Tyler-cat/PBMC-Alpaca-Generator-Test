// Main JavaScript file for PBMC Medical Paper Training Data Generator Web App

/**
 * Global utility functions and shared functionality
 */

// Toast notification system
class ToastManager {
    constructor() {
        this.toastContainer = document.querySelector('.toast-container');
        if (!this.toastContainer) {
            this.createToastContainer();
        }
    }
    
    createToastContainer() {
        this.toastContainer = document.createElement('div');
        this.toastContainer.className = 'toast-container position-fixed top-0 end-0 p-3';
        document.body.appendChild(this.toastContainer);
    }
    
    show(message, type = 'info', duration = 5000) {
        const toastId = 'toast-' + Date.now();
        const iconMap = {
            'success': 'fas fa-check-circle text-success',
            'error': 'fas fa-exclamation-circle text-danger',
            'warning': 'fas fa-exclamation-triangle text-warning',
            'info': 'fas fa-info-circle text-primary'
        };
        
        const toastHTML = `
            <div id="${toastId}" class="toast" role="alert" aria-live="assertive" aria-atomic="true">
                <div class="toast-header">
                    <i class="${iconMap[type]} me-2"></i>
                    <strong class="me-auto">通知</strong>
                    <small class="text-muted">刚刚</small>
                    <button type="button" class="btn-close" data-bs-dismiss="toast"></button>
                </div>
                <div class="toast-body">
                    ${message}
                </div>
            </div>
        `;
        
        this.toastContainer.insertAdjacentHTML('beforeend', toastHTML);
        
        const toastElement = document.getElementById(toastId);
        const bsToast = new bootstrap.Toast(toastElement, {
            autohide: duration > 0,
            delay: duration
        });
        
        bsToast.show();
        
        // Remove toast element after it's hidden
        toastElement.addEventListener('hidden.bs.toast', () => {
            toastElement.remove();
        });
        
        return bsToast;
    }
    
    success(message, duration) {
        return this.show(message, 'success', duration);
    }
    
    error(message, duration) {
        return this.show(message, 'error', duration);
    }
    
    warning(message, duration) {
        return this.show(message, 'warning', duration);
    }
    
    info(message, duration) {
        return this.show(message, 'info', duration);
    }
}

// Global toast manager instance
const toast = new ToastManager();

// Progress modal manager
class ProgressModal {
    constructor() {
        this.modal = document.getElementById('progressModal');
        this.progressBar = this.modal?.querySelector('.progress-bar');
        this.progressPercent = document.getElementById('progressPercent');
        this.progressStage = document.getElementById('progressStage');
        this.progressMessage = document.getElementById('progressMessage');
        
        if (!this.modal) {
            this.createProgressModal();
        }
        
        this.bsModal = new bootstrap.Modal(this.modal, {
            backdrop: 'static',
            keyboard: false
        });
    }
    
    createProgressModal() {
        const modalHTML = `
            <div class="modal fade" id="progressModal" tabindex="-1" aria-hidden="true">
                <div class="modal-dialog">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">
                                <i class="fas fa-cog fa-spin me-2"></i>处理进度
                            </h5>
                        </div>
                        <div class="modal-body">
                            <div class="progress mb-3" style="height: 8px;">
                                <div class="progress-bar progress-bar-striped progress-bar-animated" 
                                     role="progressbar" style="width: 0%"></div>
                            </div>
                            <div class="d-flex justify-content-between small text-muted">
                                <span id="progressStage">准备中...</span>
                                <span id="progressPercent">0%</span>
                            </div>
                            <div id="progressMessage" class="mt-2 small">正在初始化...</div>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        document.body.insertAdjacentHTML('beforeend', modalHTML);
        this.modal = document.getElementById('progressModal');
        this.progressBar = this.modal.querySelector('.progress-bar');
        this.progressPercent = document.getElementById('progressPercent');
        this.progressStage = document.getElementById('progressStage');
        this.progressMessage = document.getElementById('progressMessage');
        this.bsModal = new bootstrap.Modal(this.modal, {
            backdrop: 'static',
            keyboard: false
        });
    }
    
    show(title = '处理进度') {
        this.modal.querySelector('.modal-title').innerHTML = `
            <i class="fas fa-cog fa-spin me-2"></i>${title}
        `;
        this.bsModal.show();
    }
    
    hide() {
        this.bsModal.hide();
    }
    
    updateProgress(progress, stage, message) {
        if (this.progressBar) {
            this.progressBar.style.width = progress + '%';
        }
        if (this.progressPercent) {
            this.progressPercent.textContent = Math.round(progress) + '%';
        }
        if (this.progressStage && stage) {
            this.progressStage.textContent = stage;
        }
        if (this.progressMessage && message) {
            this.progressMessage.textContent = message;
        }
    }
    
    setError(message) {
        if (this.progressBar) {
            this.progressBar.className = 'progress-bar bg-danger';
        }
        if (this.progressMessage) {
            this.progressMessage.textContent = message;
            this.progressMessage.className = 'mt-2 small text-danger';
        }
        
        // Hide after 3 seconds
        setTimeout(() => this.hide(), 3000);
    }
    
    setSuccess(message) {
        if (this.progressBar) {
            this.progressBar.className = 'progress-bar bg-success';
            this.progressBar.style.width = '100%';
        }
        if (this.progressMessage) {
            this.progressMessage.textContent = message;
            this.progressMessage.className = 'mt-2 small text-success';
        }
        if (this.progressPercent) {
            this.progressPercent.textContent = '100%';
        }
        
        // Hide after 2 seconds
        setTimeout(() => this.hide(), 2000);
    }
}

// Global progress modal instance
const progressModal = new ProgressModal();

// File size formatter
function formatFileSize(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// File type icon mapper
function getFileIcon(filename) {
    const ext = filename.split('.').pop().toLowerCase();
    const icons = {
        'pdf': 'fas fa-file-pdf text-danger',
        'docx': 'fas fa-file-word text-primary',
        'doc': 'fas fa-file-word text-primary',
        'txt': 'fas fa-file-alt text-secondary',
        'rtf': 'fas fa-file-alt text-secondary',
        'md': 'fas fa-file-code text-info',
        'html': 'fas fa-file-code text-warning',
        'htm': 'fas fa-file-code text-warning'
    };
    return icons[ext] || 'fas fa-file text-muted';
}

// Date formatter
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
    });
}

// API helper functions
class APIClient {
    constructor() {
        this.baseURL = window.location.origin;
    }
    
    async request(url, options = {}) {
        const config = {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        };
        
        try {
            const response = await fetch(this.baseURL + url, config);
            const data = await response.json();
            
            if (!response.ok) {
                throw new Error(data.error || `HTTP ${response.status}`);
            }
            
            return data;
        } catch (error) {
            console.error('API request failed:', error);
            throw error;
        }
    }
    
    async get(url, options = {}) {
        return this.request(url, { method: 'GET', ...options });
    }
    
    async post(url, data, options = {}) {
        return this.request(url, {
            method: 'POST',
            body: JSON.stringify(data),
            ...options
        });
    }
    
    async upload(url, formData, options = {}) {
        return this.request(url, {
            method: 'POST',
            headers: {}, // Let browser set content-type for FormData
            body: formData,
            ...options
        });
    }
    
    async delete(url, options = {}) {
        return this.request(url, { method: 'DELETE', ...options });
    }
}

// Global API client instance
const api = new APIClient();

// Socket.IO connection manager
class SocketManager {
    constructor() {
        this.socket = null;
        this.callbacks = new Map();
        this.connect();
    }
    
    connect() {
        if (typeof io !== 'undefined') {
            this.socket = io();
            this.setupEventHandlers();
        } else {
            console.warn('Socket.IO not available');
        }
    }
    
    setupEventHandlers() {
        if (!this.socket) return;
        
        this.socket.on('connect', () => {
            console.log('Socket connected');
        });
        
        this.socket.on('disconnect', () => {
            console.log('Socket disconnected');
        });
        
        this.socket.on('progress', (data) => {
            this.handleProgress(data);
        });
        
        this.socket.on('error', (error) => {
            console.error('Socket error:', error);
            toast.error('连接错误: ' + error);
        });
    }
    
    handleProgress(data) {
        // Notify registered callbacks
        const callbacks = this.callbacks.get('progress') || [];
        callbacks.forEach(callback => {
            try {
                callback(data);
            } catch (error) {
                console.error('Progress callback error:', error);
            }
        });
        
        // Update global progress modal
        if (data.progress !== undefined) {
            progressModal.updateProgress(data.progress, data.stage, data.message);
        }
        
        if (data.stage === 'completed') {
            progressModal.setSuccess(data.message || '处理完成！');
            toast.success('任务处理完成！');
        } else if (data.stage === 'failed') {
            progressModal.setError(data.message || '处理失败');
            toast.error('任务处理失败: ' + (data.error || '未知错误'));
        }
    }
    
    on(event, callback) {
        if (!this.callbacks.has(event)) {
            this.callbacks.set(event, []);
        }
        this.callbacks.get(event).push(callback);
    }
    
    off(event, callback) {
        const callbacks = this.callbacks.get(event);
        if (callbacks) {
            const index = callbacks.indexOf(callback);
            if (index > -1) {
                callbacks.splice(index, 1);
            }
        }
    }
    
    emit(event, data) {
        if (this.socket) {
            this.socket.emit(event, data);
        }
    }
}

// Global socket manager instance
const socketManager = new SocketManager();

// DOM utilities
const DOM = {
    ready(callback) {
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', callback);
        } else {
            callback();
        }
    },
    
    createElement(tag, className = '', innerHTML = '') {
        const element = document.createElement(tag);
        if (className) element.className = className;
        if (innerHTML) element.innerHTML = innerHTML;
        return element;
    },
    
    show(element) {
        if (typeof element === 'string') {
            element = document.getElementById(element);
        }
        if (element) element.style.display = 'block';
    },
    
    hide(element) {
        if (typeof element === 'string') {
            element = document.getElementById(element);
        }
        if (element) element.style.display = 'none';
    },
    
    toggle(element) {
        if (typeof element === 'string') {
            element = document.getElementById(element);
        }
        if (element) {
            element.style.display = element.style.display === 'none' ? 'block' : 'none';
        }
    }
};

// Animation utilities
const Animation = {
    fadeIn(element, duration = 300) {
        element.style.opacity = '0';
        element.style.display = 'block';
        
        const start = performance.now();
        
        function animate(currentTime) {
            const elapsed = currentTime - start;
            const progress = elapsed / duration;
            
            if (progress < 1) {
                element.style.opacity = progress;
                requestAnimationFrame(animate);
            } else {
                element.style.opacity = '1';
            }
        }
        
        requestAnimationFrame(animate);
    },
    
    fadeOut(element, duration = 300) {
        const start = performance.now();
        const startOpacity = parseFloat(element.style.opacity) || 1;
        
        function animate(currentTime) {
            const elapsed = currentTime - start;
            const progress = elapsed / duration;
            
            if (progress < 1) {
                element.style.opacity = startOpacity * (1 - progress);
                requestAnimationFrame(animate);
            } else {
                element.style.opacity = '0';
                element.style.display = 'none';
            }
        }
        
        requestAnimationFrame(animate);
    },
    
    slideDown(element, duration = 300) {
        element.style.height = '0';
        element.style.overflow = 'hidden';
        element.style.display = 'block';
        
        const targetHeight = element.scrollHeight + 'px';
        
        const start = performance.now();
        
        function animate(currentTime) {
            const elapsed = currentTime - start;
            const progress = elapsed / duration;
            
            if (progress < 1) {
                const currentHeight = parseInt(targetHeight) * progress;
                element.style.height = currentHeight + 'px';
                requestAnimationFrame(animate);
            } else {
                element.style.height = targetHeight;
                element.style.overflow = '';
            }
        }
        
        requestAnimationFrame(animate);
    }
};

// Local storage utilities
const Storage = {
    set(key, value) {
        try {
            localStorage.setItem(key, JSON.stringify(value));
            return true;
        } catch (error) {
            console.error('Storage set error:', error);
            return false;
        }
    },
    
    get(key, defaultValue = null) {
        try {
            const value = localStorage.getItem(key);
            return value ? JSON.parse(value) : defaultValue;
        } catch (error) {
            console.error('Storage get error:', error);
            return defaultValue;
        }
    },
    
    remove(key) {
        try {
            localStorage.removeItem(key);
            return true;
        } catch (error) {
            console.error('Storage remove error:', error);
            return false;
        }
    },
    
    clear() {
        try {
            localStorage.clear();
            return true;
        } catch (error) {
            console.error('Storage clear error:', error);
            return false;
        }
    }
};

// Initialize common functionality when DOM is ready
DOM.ready(() => {
    // Add smooth scrolling to all anchor links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
    
    // Add loading states to all buttons with data-loading attribute
    document.querySelectorAll('[data-loading]').forEach(button => {
        button.addEventListener('click', function() {
            const originalText = this.innerHTML;
            const loadingText = this.dataset.loading || 'Loading...';
            
            this.disabled = true;
            this.innerHTML = `<i class="fas fa-spinner fa-spin me-2"></i>${loadingText}`;
            
            // Reset after 5 seconds (fallback)
            setTimeout(() => {
                this.disabled = false;
                this.innerHTML = originalText;
            }, 5000);
        });
    });
    
    // Add auto-refresh for elements with data-refresh attribute
    document.querySelectorAll('[data-refresh]').forEach(element => {
        const interval = parseInt(element.dataset.refresh) * 1000 || 30000;
        setInterval(() => {
            if (typeof window.location !== 'undefined') {
                window.location.reload();
            }
        }, interval);
    });
    
    // Initialize tooltips
    if (typeof bootstrap !== 'undefined' && bootstrap.Tooltip) {
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        const tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        });
    }
});

// Export global objects for use in other scripts
window.pbmcApp = {
    toast,
    progressModal,
    api,
    socketManager,
    DOM,
    Animation,
    Storage,
    formatFileSize,
    getFileIcon,
    formatDate
};