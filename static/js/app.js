// Personal Finance Advisor - Main JavaScript

// Global variables
let chatVisible = false;
let chartInstances = {};

// Initialize application
document.addEventListener('DOMContentLoaded', function() {
    initializeChat();
    initializeTooltips();
    initializeCharts();
    
    // Add loading states to forms
    initializeFormLoading();
    
    // Initialize real-time updates for professional users
    if (window.userRole === 'professional') {
        initializeRealTimeUpdates();
    }
});

// Chat functionality
function initializeChat() {
    const chatToggle = document.getElementById('chat-toggle');
    const chatContainer = document.getElementById('chat-container');
    const chatInput = document.getElementById('chat-input');
    const chatSend = document.getElementById('chat-send');
    const chatMessages = document.getElementById('chat-messages');

    if (!chatToggle) return;

    // Toggle chat visibility
    chatToggle.addEventListener('click', function() {
        chatVisible = !chatVisible;
        if (chatVisible) {
            chatContainer.classList.remove('d-none');
            chatInput.focus();
            loadChatHistory();
        } else {
            chatContainer.classList.add('d-none');
        }
    });

    // Send message on Enter key
    chatInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendChatMessage();
        }
    });

    // Send button click
    chatSend.addEventListener('click', sendChatMessage);

    function sendChatMessage() {
        const message = chatInput.value.trim();
        if (!message) return;

        // Add user message to chat
        addChatMessage(message, 'user');
        chatInput.value = '';

        // Show typing indicator
        const typingIndicator = addChatMessage('AI is typing...', 'bot', true);

        // Send to API
        fetch('/api/chat/query', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ message: message })
        })
        .then(response => response.json())
        .then(data => {
            // Remove typing indicator
            typingIndicator.remove();
            
            if (data.response) {
                addChatMessage(data.response, 'bot');
            } else {
                addChatMessage('Sorry, I encountered an error. Please try again.', 'bot');
            }
        })
        .catch(error => {
            typingIndicator.remove();
            addChatMessage('Connection error. Please check your internet connection.', 'bot');
        });
    }

    function addChatMessage(message, sender, isTemporary = false) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `chat-message ${sender}`;
        if (isTemporary) messageDiv.classList.add('temporary');
        
        messageDiv.innerHTML = `
            <div class="message-content">${message}</div>
            <div class="message-time">${new Date().toLocaleTimeString()}</div>
        `;
        
        chatMessages.appendChild(messageDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
        
        return messageDiv;
    }

    function loadChatHistory() {
        fetch('/api/chat/history?limit=5')
        .then(response => response.json())
        .then(data => {
            if (data.history) {
                chatMessages.innerHTML = '';
                data.history.reverse().forEach(chat => {
                    addChatMessage(chat.message, 'user');
                    addChatMessage(chat.response, 'bot');
                });
            }
        })
        .catch(error => {
            console.log('Could not load chat history');
        });
    }
}

// Initialize Bootstrap tooltips
function initializeTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

// Chart initialization and management
function initializeCharts() {
    // Portfolio chart
    const portfolioChart = document.getElementById('portfolio-chart');
    if (portfolioChart) {
        initializePortfolioChart();
    }

    // Budget chart
    const budgetChart = document.getElementById('budget-chart');
    if (budgetChart) {
        initializeBudgetChart();
    }

    // Investment performance chart
    const performanceChart = document.getElementById('performance-chart');
    if (performanceChart) {
        initializePerformanceChart();
    }
}

function initializePortfolioChart() {
    const ctx = document.getElementById('portfolio-chart').getContext('2d');
    
    fetch('/api/investment/portfolio')
    .then(response => response.json())
    .then(data => {
        if (data.portfolio) {
            const labels = data.portfolio.map(item => item.symbol);
            const values = data.portfolio.map(item => item.current_value);
            const colors = generateColors(labels.length);

            chartInstances.portfolio = new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: labels,
                    datasets: [{
                        data: values,
                        backgroundColor: colors,
                        borderWidth: 2,
                        borderColor: '#fff'
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            position: 'bottom'
                        },
                        tooltip: {
                            callbacks: {
                                label: function(context) {
                                    const total = context.dataset.data.reduce((sum, value) => sum + value, 0);
                                    const percentage = ((context.raw / total) * 100).toFixed(1);
                                    return `${context.label}: ₹${context.raw.toLocaleString()} (${percentage}%)`;
                                }
                            }
                        }
                    }
                }
            });
        }
    })
    .catch(error => {
        console.error('Error loading portfolio data:', error);
    });
}

function initializeBudgetChart() {
    // Budget chart is initialized in budget.html
}

function initializePerformanceChart() {
    const ctx = document.getElementById('performance-chart').getContext('2d');
    
    // This would typically load historical performance data
    const mockData = {
        labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
        datasets: [{
            label: 'Portfolio Value',
            data: [10000, 12000, 11500, 13000, 14500, 15200],
            borderColor: '#007bff',
            backgroundColor: 'rgba(0, 123, 255, 0.1)',
            tension: 0.4
        }]
    };

    chartInstances.performance = new Chart(ctx, {
        type: 'line',
        data: mockData,
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: false,
                    ticks: {
                        callback: function(value) {
                            return '₹' + value.toLocaleString();
                        }
                    }
                }
            }
        }
    });
}

// Form loading states
function initializeFormLoading() {
    const forms = document.querySelectorAll('form');
    
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const submitBtn = form.querySelector('button[type="submit"]');
            if (submitBtn) {
                const originalText = submitBtn.innerHTML;
                submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';
                submitBtn.disabled = true;
                
                // Re-enable after 3 seconds (fallback)
                setTimeout(() => {
                    submitBtn.innerHTML = originalText;
                    submitBtn.disabled = false;
                }, 3000);
            }
        });
    });
}

// Real-time updates for professional users
function initializeRealTimeUpdates() {
    // Update market data every 30 seconds
    setInterval(updateMarketData, 30000);
    
    // Update portfolio values every minute
    setInterval(updatePortfolioValues, 60000);
}

function updateMarketData() {
    const marketElements = document.querySelectorAll('[data-symbol]');
    
    marketElements.forEach(element => {
        const symbol = element.getAttribute('data-symbol');
        
        fetch(`/api/market/data?symbol=${symbol}`)
        .then(response => response.json())
        .then(data => {
            if (data.current_price) {
                const priceElement = element.querySelector('.price');
                const changeElement = element.querySelector('.change');
                
                if (priceElement) {
                    priceElement.textContent = `₹${data.current_price.toFixed(2)}`;
                }
                
                if (changeElement) {
                    const changeClass = data.change >= 0 ? 'text-success' : 'text-danger';
                    const changeSymbol = data.change >= 0 ? '+' : '';
                    changeElement.className = `change ${changeClass}`;
                    changeElement.textContent = `${changeSymbol}${data.change.toFixed(2)} (${data.change_percent.toFixed(2)}%)`;
                }
            }
        })
        .catch(error => {
            console.log('Market data update failed for', symbol);
        });
    });
}

function updatePortfolioValues() {
    fetch('/api/investment/portfolio')
    .then(response => response.json())
    .then(data => {
        if (data.portfolio) {
            // Update portfolio table if it exists
            const portfolioTable = document.getElementById('portfolio-table');
            if (portfolioTable) {
                updatePortfolioTable(data.portfolio);
            }
            
            // Update total portfolio value
            const totalValueElement = document.getElementById('total-portfolio-value');
            if (totalValueElement) {
                totalValueElement.textContent = `₹${data.total_value.toLocaleString()}`;
            }
        }
    })
    .catch(error => {
        console.log('Portfolio update failed');
    });
}

function updatePortfolioTable(portfolio) {
    const tbody = document.querySelector('#portfolio-table tbody');
    if (!tbody) return;
    
    tbody.innerHTML = '';
    
    portfolio.forEach(investment => {
        const row = document.createElement('tr');
        const gainLossClass = investment.gain_loss >= 0 ? 'text-success' : 'text-danger';
        const gainLossSymbol = investment.gain_loss >= 0 ? '+' : '';
        
        row.innerHTML = `
            <td><strong>${investment.symbol}</strong><br><small>${investment.name}</small></td>
            <td>${investment.quantity}</td>
            <td>₹${investment.purchase_price.toFixed(2)}</td>
            <td>₹${investment.current_price.toFixed(2)}</td>
            <td>₹${investment.current_value.toLocaleString()}</td>
            <td class="${gainLossClass}">
                ${gainLossSymbol}₹${Math.abs(investment.gain_loss).toFixed(2)}<br>
                <small>(${gainLossSymbol}${investment.gain_loss_percent.toFixed(2)}%)</small>
            </td>
            <td>
                <button class="btn btn-sm btn-outline-primary" onclick="viewDetails('${investment.symbol}')">
                    <i class="fas fa-eye"></i>
                </button>
            </td>
        `;
        
        tbody.appendChild(row);
    });
}

// Utility functions
function generateColors(count) {
    const colors = [
        '#007bff', '#28a745', '#ffc107', '#dc3545', '#6610f2',
        '#fd7e14', '#20c997', '#6f42c1', '#e83e8c', '#17a2b8'
    ];
    
    const result = [];
    for (let i = 0; i < count; i++) {
        result.push(colors[i % colors.length]);
    }
    
    return result;
}

function formatCurrency(amount) {
    return new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR'
    }).format(amount);
}

function formatPercentage(value, decimals = 2) {
    return `${value.toFixed(decimals)}%`;
}

function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    notification.style.cssText = 'top: 20px; right: 20px; z-index: 1060; min-width: 300px;';
    
    notification.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.remove();
    }, 5000);
}

// Investment functions
function viewDetails(symbol) {
    // This would open a modal or navigate to detailed view
    console.log('View details for', symbol);
}

function addInvestment() {
    // This would open add investment modal
    console.log('Add investment modal');
}

// Tax calculation functions
function calculateTax() {
    const income = parseFloat(document.getElementById('annual-income').value) || 0;
    const deductions = parseFloat(document.getElementById('deductions').value) || 0;
    const regime = document.getElementById('tax-regime').value;
    
    if (income <= 0) {
        showNotification('Please enter a valid income amount', 'warning');
        return;
    }
    
    fetch('/api/tax/calculate', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            income: income,
            deductions: deductions,
            regime: regime
        })
    })
    .then(response => response.json())
    .then(data => {
        displayTaxResults(data);
    })
    .catch(error => {
        showNotification('Error calculating tax', 'danger');
    });
}

function displayTaxResults(data) {
    const resultsDiv = document.getElementById('tax-results');
    if (!resultsDiv) return;
    
    const html = `
        <div class="row">
            <div class="col-md-6">
                <h5>Old Tax Regime</h5>
                <p><strong>Tax Liability:</strong> ₹${data.old_regime.total_tax.toLocaleString()}</p>
                <p><strong>Net Income:</strong> ₹${data.old_regime.net_income.toLocaleString()}</p>
                <p><strong>Effective Rate:</strong> ${data.old_regime.effective_rate.toFixed(2)}%</p>
            </div>
            <div class="col-md-6">
                <h5>New Tax Regime</h5>
                <p><strong>Tax Liability:</strong> ₹${data.new_regime.total_tax.toLocaleString()}</p>
                <p><strong>Net Income:</strong> ₹${data.new_regime.net_income.toLocaleString()}</p>
                <p><strong>Effective Rate:</strong> ${data.new_regime.effective_rate.toFixed(2)}%</p>
            </div>
        </div>
        <div class="alert alert-${data.better_regime === 'old' ? 'success' : 'info'} mt-3">
            <strong>Recommendation:</strong> ${data.better_regime === 'old' ? 'Old' : 'New'} tax regime is better for you.
            Potential savings: ₹${data.potential_savings.toLocaleString()}
        </div>
        ${data.advice ? `<div class="mt-3"><h6>AI Advice:</h6><p>${data.advice}</p></div>` : ''}
    `;
    
    resultsDiv.innerHTML = html;
    resultsDiv.classList.remove('d-none');
}

// Emergency fund functions
function calculateEmergencyFund() {
    const monthlyExpenses = parseFloat(document.getElementById('monthly-expenses').value) || 0;
    const targetMonths = parseInt(document.getElementById('target-months').value) || 6;
    const currentAmount = parseFloat(document.getElementById('current-amount').value) || 0;
    const monthlyContribution = parseFloat(document.getElementById('monthly-contribution').value) || 0;
    
    if (monthlyExpenses <= 0) {
        showNotification('Please enter valid monthly expenses', 'warning');
        return;
    }
    
    const targetAmount = monthlyExpenses * targetMonths;
    const remainingAmount = targetAmount - currentAmount;
    const monthsToReach = remainingAmount > 0 && monthlyContribution > 0 ? 
        Math.ceil(remainingAmount / monthlyContribution) : 0;
    const completionPercentage = (currentAmount / targetAmount) * 100;
    
    displayEmergencyResults({
        targetAmount,
        currentAmount,
        remainingAmount,
        monthsToReach,
        completionPercentage,
        monthlyContribution
    });
}

function displayEmergencyResults(data) {
    const resultsDiv = document.getElementById('emergency-results');
    if (!resultsDiv) return;
    
    const progressBarClass = data.completionPercentage >= 100 ? 'bg-success' : 
        data.completionPercentage >= 50 ? 'bg-warning' : 'bg-danger';
    
    const html = `
        <div class="emergency-fund-summary">
            <h5>Emergency Fund Analysis</h5>
            <div class="row mb-3">
                <div class="col-md-4">
                    <div class="text-center">
                        <h3 class="text-primary">₹${data.targetAmount.toLocaleString()}</h3>
                        <p class="mb-0">Target Amount</p>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="text-center">
                        <h3 class="text-success">₹${data.currentAmount.toLocaleString()}</h3>
                        <p class="mb-0">Current Amount</p>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="text-center">
                        <h3 class="text-warning">₹${Math.max(0, data.remainingAmount).toLocaleString()}</h3>
                        <p class="mb-0">Remaining</p>
                    </div>
                </div>
            </div>
            
            <div class="progress emergency-progress mb-3">
                <div class="progress-bar ${progressBarClass}" style="width: ${Math.min(100, data.completionPercentage)}%">
                    ${data.completionPercentage.toFixed(1)}% Complete
                </div>
            </div>
            
            ${data.remainingAmount > 0 && data.monthlyContribution > 0 ? 
                `<p class="text-info"><i class="fas fa-clock"></i> 
                 At ₹${data.monthlyContribution.toLocaleString()}/month, you'll reach your goal in ${data.monthsToReach} months</p>` : 
                data.completionPercentage >= 100 ? 
                    '<p class="text-success"><i class="fas fa-check-circle"></i> Congratulations! You\'ve reached your emergency fund goal!</p>' : ''}
        </div>
    `;
    
    resultsDiv.innerHTML = html;
    resultsDiv.classList.remove('d-none');
}

// Learning hub functions
function loadLearningContent(category) {
    const contentDiv = document.getElementById('learning-content');
    if (!contentDiv) return;
    
    const userRole = window.userRole || 'student';
    
    const learningContent = {
        student: {
            basics: {
                title: "Financial Basics",
                content: `
                    <h5>Understanding Money Management</h5>
                    <ul>
                        <li><strong>Budgeting:</strong> Track income and expenses to control spending</li>
                        <li><strong>Saving:</strong> Put aside money for future needs and goals</li>
                        <li><strong>Emergency Fund:</strong> 3-6 months of expenses for unexpected situations</li>
                        <li><strong>Debt Management:</strong> Pay off high-interest debt first</li>
                    </ul>
                    
                    <h6>The 50/30/20 Rule</h6>
                    <p>Allocate your after-tax income as follows:</p>
                    <ul>
                        <li>50% for needs (rent, food, utilities)</li>
                        <li>30% for wants (entertainment, dining out)</li>
                        <li>20% for savings and debt repayment</li>
                    </ul>
                `
            },
            investing: {
                title: "Investment Fundamentals",
                content: `
                    <h5>Getting Started with Investing</h5>
                    <ul>
                        <li><strong>SIP (Systematic Investment Plan):</strong> Invest fixed amounts regularly</li>
                        <li><strong>Mutual Funds:</strong> Diversified investment managed by professionals</li>
                        <li><strong>Index Funds:</strong> Low-cost funds that track market indices</li>
                        <li><strong>Risk vs Return:</strong> Higher returns usually come with higher risk</li>
                    </ul>
                    
                    <h6>Investment Options for Beginners</h6>
                    <ul>
                        <li><strong>PPF:</strong> 15-year lock-in, tax-free returns</li>
                        <li><strong>ELSS:</strong> Equity funds with 3-year lock-in and tax benefits</li>
                        <li><strong>NSC:</strong> Fixed-income investment with tax benefits</li>
                    </ul>
                `
            }
        },
        professional: {
            advanced: {
                title: "Advanced Investment Strategies",
                content: `
                    <h5>Professional Investment Techniques</h5>
                    <ul>
                        <li><strong>Asset Allocation:</strong> Balance between equity, debt, and alternatives</li>
                        <li><strong>Portfolio Rebalancing:</strong> Maintain target allocation ratios</li>
                        <li><strong>Tax Harvesting:</strong> Optimize capital gains and losses</li>
                        <li><strong>Options Trading:</strong> Hedging and income generation strategies</li>
                    </ul>
                    
                    <h6>Advanced Tax Planning</h6>
                    <ul>
                        <li><strong>Section 54EC:</strong> Capital gains exemption bonds</li>
                        <li><strong>Salary Structuring:</strong> Optimize HRA, LTA, and allowances</li>
                        <li><strong>Corporate Fixed Deposits:</strong> Higher returns than bank FDs</li>
                    </ul>
                `
            },
            taxation: {
                title: "Comprehensive Tax Planning",
                content: `
                    <h5>Professional Tax Strategies</h5>
                    <ul>
                        <li><strong>Income Shifting:</strong> Distribute income across family members</li>
                        <li><strong>Business Structure:</strong> Optimize between salary and dividends</li>
                        <li><strong>International Taxation:</strong> DTAA benefits and FEMA compliance</li>
                        <li><strong>Estate Planning:</strong> Succession and wealth transfer strategies</li>
                    </ul>
                `
            }
        }
    };
    
    const categoryContent = learningContent[userRole][category];
    if (categoryContent) {
        contentDiv.innerHTML = `
            <h4>${categoryContent.title}</h4>
            ${categoryContent.content}
            <div class="mt-4">
                <button class="btn btn-primary" onclick="startQuiz('${category}')">
                    <i class="fas fa-question-circle"></i> Take Quiz
                </button>
            </div>
        `;
    }
}

function startQuiz(category) {
    showNotification('Quiz feature coming soon!', 'info');
}

// Investment analysis functions
function analyzeInvestment() {
    const formData = {
        income: parseFloat(document.getElementById('monthly-income').value) || 0,
        expenses: parseFloat(document.getElementById('monthly-expenses').value) || 0,
        savings: parseFloat(document.getElementById('monthly-savings').value) || 0,
        risk_tolerance: document.getElementById('risk-tolerance').value,
        goals: document.getElementById('investment-goals').value,
        symbols: ['SPY', 'QQQ', 'VTI'] // Default symbols for analysis
    };
    
    if (formData.income <= 0) {
        showNotification('Please enter valid income information', 'warning');
        return;
    }
    
    const analysisDiv = document.getElementById('investment-analysis');
    if (analysisDiv) {
        analysisDiv.innerHTML = '<p class="text-muted"><i class="fas fa-spinner fa-spin"></i> Analyzing your profile...</p>';
    }
    
    fetch('/api/investment/analyze', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(formData)
    })
    .then(response => response.json())
    .then(data => {
        displayInvestmentAnalysis(data);
    })
    .catch(error => {
        if (analysisDiv) {
            analysisDiv.innerHTML = '<p class="text-danger">Error generating analysis</p>';
        }
    });
}

function displayInvestmentAnalysis(data) {
    const analysisDiv = document.getElementById('investment-analysis');
    if (!analysisDiv) return;
    
    let html = `<div class="investment-analysis-results">`;
    
    // Market data section
    if (data.market_data) {
        html += `
            <h5>Current Market Conditions</h5>
            <div class="row mb-4">
        `;
        
        Object.entries(data.market_data).forEach(([symbol, info]) => {
            const changeClass = info.change_percent >= 0 ? 'text-success' : 'text-danger';
            const changeSymbol = info.change_percent >= 0 ? '+' : '';
            
            html += `
                <div class="col-md-4 mb-2">
                    <div class="card">
                        <div class="card-body p-3">
                            <h6 class="card-title">${symbol}</h6>
                            <p class="h5">₹${info.current_price.toFixed(2)}</p>
                            <p class="${changeClass} mb-0">
                                ${changeSymbol}${info.change_percent.toFixed(2)}%
                            </p>
                        </div>
                    </div>
                </div>
            `;
        });
        
        html += `</div>`;
    }
    
    // AI recommendation section
    if (data.recommendation) {
        html += `
            <h5>AI Investment Recommendation</h5>
            <div class="alert alert-info">
                ${data.recommendation}
            </div>
        `;
    }
    
    html += `</div>`;
    analysisDiv.innerHTML = html;
}
