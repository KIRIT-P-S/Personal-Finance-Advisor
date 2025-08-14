"""
Personal Finance Advisor API Package
====================================

This package contains all API endpoints for the Personal Finance Advisor application.

Modules:
- investment: Investment analysis, portfolio management, and market data
- tax: Tax calculations, planning, and filing assistance
- budget: Budget optimization and financial planning
- chat: AI-powered financial advisory chatbot
- market: Real-time market data and analysis

Each module provides RESTful API endpoints that integrate with:
- IBM watsonx.ai for AI-powered financial advice
- yfinance for real-time market data
- SQLite database for data persistence
"""

from flask import Blueprint

# Import all API blueprints
from .investment import investment_bp
from .tax import tax_bp
from .budget import budget_bp
from .chat import chat_bp
from .market import market_bp

# List of all available blueprints for easy registration
API_BLUEPRINTS = [
    (investment_bp, '/api/investment'),
    (tax_bp, '/api/tax'),
    (budget_bp, '/api/budget'),
    (chat_bp, '/api/chat'),
    (market_bp, '/api/market')
]

# API version and metadata
API_VERSION = "1.0.0"
API_TITLE = "Personal Finance Advisor API"
API_DESCRIPTION = "Comprehensive financial advisory API with AI integration"

# Common API configurations
API_CONFIG = {
    'version': API_VERSION,
    'title': API_TITLE,
    'description': API_DESCRIPTION,
    'contact': {
        'name': 'Finance Advisor Team',
        'email': 'support@financeadvisor.com'
    },
    'license': {
        'name': 'MIT',
        'url': 'https://opensource.org/licenses/MIT'
    }
}

# API status codes and messages
API_RESPONSES = {
    'SUCCESS': {'code': 200, 'message': 'Success'},
    'CREATED': {'code': 201, 'message': 'Resource created successfully'},
    'BAD_REQUEST': {'code': 400, 'message': 'Bad request'},
    'UNAUTHORIZED': {'code': 401, 'message': 'Authentication required'},
    'FORBIDDEN': {'code': 403, 'message': 'Access forbidden'},
    'NOT_FOUND': {'code': 404, 'message': 'Resource not found'},
    'INTERNAL_ERROR': {'code': 500, 'message': 'Internal server error'}
}

# Common headers for API responses
DEFAULT_HEADERS = {
    'Content-Type': 'application/json',
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type, Authorization'
}

def register_api_blueprints(app):
    """
    Register all API blueprints with the Flask application
    
    Args:
        app: Flask application instance
    """
    for blueprint, url_prefix in API_BLUEPRINTS:
        app.register_blueprint(blueprint, url_prefix=url_prefix)
        
def get_api_info():
    """
    Get API information and available endpoints
    
    Returns:
        dict: API metadata and endpoint information
    """
    return {
        'api': API_CONFIG,
        'endpoints': {
            'investment': {
                'analyze': 'POST /api/investment/analyze',
                'add': 'POST /api/investment/add',
                'portfolio': 'GET /api/investment/portfolio',
                'roi': 'POST /api/investment/roi'
            },
            'tax': {
                'calculate': 'POST /api/tax/calculate',
                'filing_assistance': 'POST /api/tax/filing-assistance',
                'deductions': 'GET /api/tax/deductions'
            },
            'budget': {
                'save': 'POST /api/budget/save',
                'optimize': 'POST /api/budget/optimize',
                'track': 'GET /api/budget/track'
            },
            'chat': {
                'query': 'POST /api/chat/query',
                'history': 'GET /api/chat/history'
            },
            'market': {
                'data': 'GET /api/market/data',
                'indices': 'GET /api/market/indices',
                'search': 'GET /api/market/search',
                'news': 'GET /api/market/news'
            }
        }
    }

# Error handlers for common API errors
def handle_api_error(error, status_code=500):
    """
    Handle API errors and return standardized error response
    
    Args:
        error: Error object or message
        status_code: HTTP status code
        
    Returns:
        tuple: JSON response and status code
    """
    from flask import jsonify
    
    response = {
        'error': True,
        'status_code': status_code,
        'message': str(error),
        'timestamp': datetime.now().isoformat()
    }
    
    return jsonify(response), status_code

# Utility functions for API validation
def validate_required_fields(data, required_fields):
    """
    Validate that all required fields are present in request data
    
    Args:
        data: Request data dictionary
        required_fields: List of required field names
        
    Returns:
        tuple: (is_valid, missing_fields)
    """
    missing_fields = [field for field in required_fields if field not in data or data[field] is None]
    return len(missing_fields) == 0, missing_fields

def validate_user_role(required_role, user_role):
    """
    Validate user role for endpoint access
    
    Args:
        required_role: Required role for access
        user_role: Current user's role
        
    Returns:
        bool: True if access is allowed
    """
    role_hierarchy = {
        'student': 1,
        'professional': 2,
        'admin': 3
    }
    
    return role_hierarchy.get(user_role, 0) >= role_hierarchy.get(required_role, 0)

def format_currency(amount, currency='INR'):
    """
    Format currency amounts for API responses
    
    Args:
        amount: Numeric amount
        currency: Currency code
        
    Returns:
        str: Formatted currency string
    """
    if currency == 'INR':
        return f"₹{amount:,.2f}"
    else:
        return f"{amount:,.2f} {currency}"

def paginate_results(data, page=1, per_page=20):
    """
    Paginate API results
    
    Args:
        data: List of data items
        page: Page number (1-based)
        per_page: Items per page
        
    Returns:
        dict: Paginated response with metadata
    """
    total_items = len(data)
    total_pages = (total_items + per_page - 1) // per_page
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    
    return {
        'data': data[start_idx:end_idx],
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total_items': total_items,
            'total_pages': total_pages,
            'has_next': page < total_pages,
            'has_prev': page > 1
        }
    }

# Rate limiting configuration (if implementing rate limiting)
RATE_LIMITS = {
    'chat': '30 per minute',
    'market': '100 per minute',
    'investment': '50 per minute',
    'tax': '20 per minute',
    'budget': '20 per minute'
}

# API documentation helper
def generate_api_docs():
    """
    Generate API documentation structure
    
    Returns:
        dict: API documentation data
    """
    return {
        'info': API_CONFIG,
        'endpoints': get_api_info()['endpoints'],
        'authentication': {
            'type': 'session',
            'description': 'Session-based authentication required for all endpoints'
        },
        'rate_limits': RATE_LIMITS,
        'response_format': {
            'success': {
                'error': False,
                'data': '...',
                'message': 'Success'
            },
            'error': {
                'error': True,
                'status_code': 400,
                'message': 'Error description',
                'timestamp': 'ISO timestamp'
            }
        }
    }

# Export commonly used items
__all__ = [
    'API_BLUEPRINTS',
    'API_CONFIG',
    'API_RESPONSES',
    'DEFAULT_HEADERS',
    'register_api_blueprints',
    'get_api_info',
    'handle_api_error',
    'validate_required_fields',
    'validate_user_role',
    'format_currency',
    'paginate_results',
    'generate_api_docs'
]
