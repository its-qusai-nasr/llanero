// Llanero Library Management App - JavaScript

// Global application object
const LlaneroApp = {
    // Configuration
    config: {
        searchDelay: 300,
        autoRefreshInterval: 30000
    },
    
    // Initialize the application
    init: function() {
        this.setupSearchFunctionality();
        this.setupFormValidation();
        this.setupAutoRefresh();
        this.setupPOSInterface();
        this.setupCustomerSearch();
        console.log('Llanero App initialized');
    },
    
    // Global search functionality
    setupSearchFunctionality: function() {
        const searchInputs = document.querySelectorAll('[data-search]');
        
        searchInputs.forEach(input => {
            let timeout;
            input.addEventListener('input', function() {
                clearTimeout(timeout);
                timeout = setTimeout(() => {
                    LlaneroApp.performSearch(this);
                }, LlaneroApp.config.searchDelay);
            });
        });
    },
    
    // Perform search based on input
    performSearch: function(input) {
        const query = input.value.trim();
        const searchType = input.dataset.search;
        const resultsContainer = document.querySelector(`[data-search-results="${searchType}"]`);
        
        if (query.length < 2) {
            if (resultsContainer) {
                resultsContainer.innerHTML = '';
                resultsContainer.style.display = 'none';
            }
            return;
        }
        
        // Show loading state
        input.classList.add('loading');
        
        // Fetch search results
        fetch(`/${searchType}/search_ajax?q=${encodeURIComponent(query)}`)
            .then(response => response.json())
            .then(data => {
                input.classList.remove('loading');
                this.displaySearchResults(data, resultsContainer, searchType);
            })
            .catch(error => {
                console.error('Search error:', error);
                input.classList.remove('loading');
            });
    },
    
    // Display search results
    displaySearchResults: function(results, container, type) {
        if (!container) return;
        
        if (results.length === 0) {
            container.innerHTML = '<div class="search-result-item text-muted">No results found</div>';
        } else {
            container.innerHTML = results.map(item => {
                return this.formatSearchResult(item, type);
            }).join('');
        }
        
        container.style.display = 'block';
        
        // Add click handlers
        container.querySelectorAll('.search-result-item').forEach(item => {
            item.addEventListener('click', () => {
                this.selectSearchResult(item, type);
            });
        });
    },
    
    // Format individual search result
    formatSearchResult: function(item, type) {
        switch (type) {
            case 'customers':
                return `
                    <div class="search-result-item" data-id="${item.id}">
                        <strong>${item.name}</strong>
                        <br>
                        <small class="text-muted">${item.mobile}</small>
                        ${item.has_subscription ? '<span class="badge bg-success ms-2">Subscriber</span>' : ''}
                    </div>
                `;
            default:
                return `<div class="search-result-item" data-id="${item.id}">${item.name}</div>`;
        }
    },
    
    // Handle search result selection
    selectSearchResult: function(element, type) {
        const id = element.dataset.id;
        const name = element.querySelector('strong')?.textContent || element.textContent;
        
        // Update input field
        const input = document.querySelector(`[data-search="${type}"]`);
        if (input) {
            input.value = name;
            input.dataset.selectedId = id;
        }
        
        // Hide results
        const container = document.querySelector(`[data-search-results="${type}"]`);
        if (container) {
            container.style.display = 'none';
        }
        
        // Trigger custom event
        document.dispatchEvent(new CustomEvent('searchResultSelected', {
            detail: { type, id, name, element }
        }));
    },
    
    // Form validation
    setupFormValidation: function() {
        const forms = document.querySelectorAll('form[data-validate]');
        
        forms.forEach(form => {
            form.addEventListener('submit', function(e) {
                if (!LlaneroApp.validateForm(this)) {
                    e.preventDefault();
                    e.stopPropagation();
                }
                this.classList.add('was-validated');
            });
        });
    },
    
    // Validate form
    validateForm: function(form) {
        const requiredFields = form.querySelectorAll('[required]');
        let isValid = true;
        
        requiredFields.forEach(field => {
            if (!field.value.trim()) {
                isValid = false;
                this.showFieldError(field, 'This field is required');
            } else {
                this.clearFieldError(field);
            }
        });
        
        // Custom validations
        const phoneFields = form.querySelectorAll('[data-validate="phone"]');
        phoneFields.forEach(field => {
            if (field.value && !this.isValidPhone(field.value)) {
                isValid = false;
                this.showFieldError(field, 'Please enter a valid phone number');
            }
        });
        
        const emailFields = form.querySelectorAll('[data-validate="email"]');
        emailFields.forEach(field => {
            if (field.value && !this.isValidEmail(field.value)) {
                isValid = false;
                this.showFieldError(field, 'Please enter a valid email address');
            }
        });
        
        return isValid;
    },
    
    // Show field error
    showFieldError: function(field, message) {
        field.classList.add('is-invalid');
        
        let feedback = field.parentNode.querySelector('.invalid-feedback');
        if (!feedback) {
            feedback = document.createElement('div');
            feedback.className = 'invalid-feedback';
            field.parentNode.appendChild(feedback);
        }
        feedback.textContent = message;
    },
    
    // Clear field error
    clearFieldError: function(field) {
        field.classList.remove('is-invalid');
        const feedback = field.parentNode.querySelector('.invalid-feedback');
        if (feedback) {
            feedback.remove();
        }
    },
    
    // Validation helpers
    isValidPhone: function(phone) {
        // More flexible phone validation - allows various formats
        // Just checks for reasonable length and that it contains some digits
        const cleanPhone = phone.replace(/[\s\-\(\)\+\.]/g, '');
        return cleanPhone.length >= 3 && cleanPhone.length <= 20 && /\d/.test(cleanPhone);
    },
    
    isValidEmail: function(email) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return emailRegex.test(email);
    },
    
    // Auto refresh for dashboard
    setupAutoRefresh: function() {
        if (document.body.dataset.page === 'dashboard') {
            setInterval(() => {
                if (!document.hidden) {
                    this.refreshDashboardStats();
                }
            }, this.config.autoRefreshInterval);
        }
    },
    
    // Refresh dashboard statistics
    refreshDashboardStats: function() {
        // Use HTMX or fetch to update stats
        console.log('Refreshing dashboard stats...');
    },
    
    // POS Interface
    setupPOSInterface: function() {
        const posContainer = document.querySelector('.pos-interface');
        if (!posContainer) return;
        
        this.cart = [];
        this.setupProductSelection();
        this.setupCartFunctionality();
    },
    
    // Product selection in POS
    setupProductSelection: function() {
        document.querySelectorAll('.pos-item').forEach(item => {
            item.addEventListener('click', () => {
                this.addToCart(item);
            });
        });
    },
    
    // Add item to cart
    addToCart: function(element) {
        const productId = element.dataset.productId;
        const name = element.dataset.name;
        const price = parseFloat(element.dataset.price);
        
        // Check if item already in cart
        const existingItem = this.cart.find(item => item.productId === productId);
        
        if (existingItem) {
            existingItem.quantity += 1;
        } else {
            this.cart.push({
                productId,
                name,
                price,
                quantity: 1
            });
        }
        
        this.updateCartDisplay();
        this.animateAddToCart(element);
    },
    
    // Update cart display
    updateCartDisplay: function() {
        const cartContainer = document.querySelector('.cart-items');
        const totalContainer = document.querySelector('.cart-total');
        
        if (!cartContainer) return;
        
        // Update items
        cartContainer.innerHTML = this.cart.map(item => `
            <div class="cart-item d-flex justify-content-between align-items-center mb-2">
                <div>
                    <strong>${item.name}</strong>
                    <br>
                    <small>$${item.price.toFixed(2)} x ${item.quantity}</small>
                </div>
                <div>
                    <button class="btn btn-sm btn-outline-danger" onclick="LlaneroApp.removeFromCart('${item.productId}')">
                        <i class="bi bi-trash"></i>
                    </button>
                </div>
            </div>
        `).join('');
        
        // Update total
        const total = this.cart.reduce((sum, item) => sum + (item.price * item.quantity), 0);
        if (totalContainer) {
            totalContainer.textContent = `$${total.toFixed(2)}`;
        }
    },
    
    // Remove from cart
    removeFromCart: function(productId) {
        this.cart = this.cart.filter(item => item.productId !== productId);
        this.updateCartDisplay();
    },
    
    // Animate add to cart
    animateAddToCart: function(element) {
        element.classList.add('selected');
        setTimeout(() => {
            element.classList.remove('selected');
        }, 500);
    },
    
    // Customer search setup
    setupCustomerSearch: function() {
        document.addEventListener('searchResultSelected', (e) => {
            if (e.detail.type === 'customers') {
                this.handleCustomerSelection(e.detail);
            }
        });
    },
    
    // Handle customer selection
    handleCustomerSelection: function(customer) {
        // Update hidden field if exists
        const hiddenField = document.querySelector('input[name="customer_id"]');
        if (hiddenField) {
            hiddenField.value = customer.id;
        }
        
        // Show customer info if container exists
        const infoContainer = document.querySelector('.customer-info');
        if (infoContainer) {
            infoContainer.innerHTML = `
                <div class="alert alert-info">
                    <strong>Selected: ${customer.name}</strong>
                </div>
            `;
        }
    },
    
    // Utility functions
    formatCurrency: function(amount) {
        return `$${parseFloat(amount).toFixed(2)}`;
    },
    
    showNotification: function(message, type = 'info') {
        // Create notification element
        const notification = document.createElement('div');
        notification.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
        notification.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
        notification.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        document.body.appendChild(notification);
        
        // Auto remove after 5 seconds
        setTimeout(() => {
            if (notification.parentNode) {
                notification.remove();
            }
        }, 5000);
    }
};

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    LlaneroApp.init();
});

// Global functions for inline onclick handlers
window.LlaneroApp = LlaneroApp;
