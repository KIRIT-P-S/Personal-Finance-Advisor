"""
Personal Finance Advisor - Main Application
==========================================

A comprehensive Flask-based personal finance advisor application with:
- Role-based access (Student/Professional)
- AI-powered financial advice using IBM Granite 3.3-2B-Instruct
- Real-time market data integration
- Advanced portfolio management
- Tax planning and filing assistance
- Emergency fund planning
- Interactive learning hub
"""
from dotenv import load_dotenv
import inspect
if not hasattr(inspect, 'getargspec'):
    inspect.getargspec = inspect.getfullargspec
load_dotenv()    

from phi.agent import Agent
from phi.model.groq import Groq
from phi.tools.firecrawl import FirecrawlTools
from phi.tools.duckduckgo import DuckDuckGo
from phi.tools.yfinance import YFinanceTools
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash, send_from_directory
from werkzeug.security import check_password_hash, generate_password_hash
from functools import wraps
import sqlite3
import os
from datetime import datetime, timedelta
import yfinance as yf
import requests
import json
import logging
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from groq import Groq


# Import models and API blueprints
from models import (
    init_db, get_user, create_user, save_budget, get_budget, 
    save_investment, get_investments, save_chat_message, get_chat_history,
    get_db_connection
)

# Import API blueprints
from api.investment import investment_bp
from api.tax import tax_bp
from api.budget import budget_bp
from api.chat import chat_bp
from api.market import market_bp

# Initialize Flask application
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('finance_advisor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Application configuration
app.config.update(
    DEBUG=os.environ.get('DEBUG', 'False').lower() == 'true',
    DATABASE_URL=os.environ.get('DATABASE_URL', 'finance_advisor.db'),
    MAX_CONTENT_LENGTH=16 * 1024 * 1024,  # 16MB max file upload
    PERMANENT_SESSION_LIFETIME=timedelta(days=7)
)

# ===== AI MODEL (IBM Granite 3.3-2B-Instruct) =====
MODEL_NAME = "ibm-granite/granite-3.3-2b-instruct"
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# Global variables for model
ai_tokenizer = None
ai_model = None

groq_client = None
model_loaded = False

# Add this section after logging configuration and before routes
class FinanceLLM:
    def __init__(self):
        self.client = None
        self.model = "llama-3.3-70b-versatile"  # FIXED MODEL NAME
        self.initialize()
    
    def initialize(self):
        try:
            api_key = os.environ.get('GROQ_API_KEY')
            if not api_key:
                logger.error("GROQ_API_KEY not found for Finance LLM")
                return False
                
            from groq import Groq
            self.client = Groq(api_key=api_key)
            
            # Test connection with correct model
            test = self.client.chat.completions.create(
                messages=[{"role": "user", "content": "test"}],
                model="llama3-8b-8192",  # Use fast model for testing
                max_completion_tokens=5
            )
            logger.info("Finance LLM initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Finance LLM initialization failed: {e}")
            return False
    
    def get_stock_data(self, symbol):
        """Get stock data with retry logic"""
        try:
            import time
            ticker = yf.Ticker(symbol.upper())
            
            info = ticker.info
            hist = ticker.history(period="1mo")
            
            if hist.empty:
                return None
                
            current_price = hist['Close'].iloc[-1]
            prev_price = hist['Close'].iloc[-2] if len(hist) > 1 else current_price
            change = current_price - prev_price
            change_percent = (change / prev_price) * 100 if prev_price > 0 else 0
            
            return {
                'symbol': symbol.upper(),
                'current_price': current_price,
                'change': change,
                'change_percent': change_percent,
                'volume': hist['Volume'].iloc[-1] if 'Volume' in hist else 0,
                'market_cap': info.get('marketCap', 'N/A'),
                'pe_ratio': info.get('trailingPE', 'N/A'),
                'sector': info.get('sector', 'N/A'),
                'company_name': info.get('longName', symbol.upper())
            }
            
        except Exception as e:
            logger.warning(f"Stock data fetch failed for {symbol}: {e}")
            return None
    
    def analyze_query(self, query):
        """Main finance analysis method"""
        if not self.client:
            return "Finance LLM is not available. Please check configuration."
        
        try:
            import re
            symbols = re.findall(r'\b[A-Z]{3,5}\b', query.upper())
            
            stock_context = ""
            for symbol in symbols[:3]:
                stock_data = self.get_stock_data(symbol)
                if stock_data:
                    stock_context += f"""
**{stock_data['company_name']} ({stock_data['symbol']})**
- Current Price: ${stock_data['current_price']:.2f}
- Change: ${stock_data['change']:.2f} ({stock_data['change_percent']:.2f}%)
- Market Cap: {stock_data['market_cap']}
- P/E Ratio: {stock_data['pe_ratio']}
- Sector: {stock_data['sector']}
"""
            
            finance_prompt = f"""You are a professional financial advisor and market analyst. 

User Query: {query}

Current Market Data:
{stock_context if stock_context else "No specific stock data requested."}

Please provide:
1. Direct answer to the user's question
2. Market analysis and current trends (if applicable)  
3. Risk assessment and considerations
4. Actionable investment recommendations
5. Key factors to monitor

Use clear sections, bullet points, and professional financial terminology.
"""
            
            # Use the corrected model name
            response = self.client.chat.completions.create(
                messages=[
                    {"role": "system", "content": "You are a professional financial advisor with expertise in market analysis, investment strategies, and financial planning."},
                    {"role": "user", "content": finance_prompt}
                ],
                model=self.model,  # Now uses correct model name
                max_completion_tokens=800,
                temperature=0.7,
                top_p=0.9
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Finance LLM analysis failed: {e}")
            return f"Analysis temporarily unavailable: {str(e)}"


def initialize_ai_model():
    """Initialize IBM Granite model with simple retry handling."""
    global ai_tokenizer, ai_model
    try:
        logger.info(f"Loading AI model: {MODEL_NAME}")
        import time

        max_retries = 3
        for attempt in range(max_retries):
            try:
                ai_tokenizer = AutoTokenizer.from_pretrained(
                    MODEL_NAME,
                    use_fast=True,
                    trust_remote_code=True
                )
                # Choose dtype based on availability
                torch_dtype = torch.float16 if torch.cuda.is_available() else torch.float32

                ai_model = AutoModelForCausalLM.from_pretrained(
                    MODEL_NAME,
                    torch_dtype=torch_dtype,
                    device_map="auto" if torch.cuda.is_available() else None,
                    trust_remote_code=True
                )
                ai_model.eval()
                logger.info(f"Successfully loaded {MODEL_NAME} on {device}")
                return True
            except Exception as e:
                # Optional basic backoff
                if attempt < max_retries - 1:
                    wait_time = (attempt + 1) * 10
                    logger.warning(f"Model load failed (attempt {attempt+1}/{max_retries}): {e}. Retrying in {wait_time}s")
                    time.sleep(wait_time)
                    continue
                else:
                    raise e
    except Exception as e:
        logger.error(f"Error loading AI model: {e}")
        logger.info("Continuing without AI model - app will work with limited functionality")
        return False
    # 
    """Initialize Groq client with API key."""
    global groq_client, model_loaded
    try:
        api_key = os.environ.get('GROQ_API_KEY')
        if not api_key:
            logger.error("GROQ_API_KEY environment variable not set")
            return False
            
        groq_client = Groq(api_key=api_key)
        logger.info("Groq client initialized successfully")
        model_loaded = True
        return True
        
    except Exception as e:
        logger.error(f"Error initializing Groq client: {e}")
        groq_client = None
        model_loaded = False
        return False


def generate_ai_response(prompt, max_length=256):
    """
    Generate AI-powered text using ibm-granite/granite-3.3-2b-instruct
    via chat template formatting.
    """
    global ai_tokenizer, ai_model
    if ai_model is None or ai_tokenizer is None:
        return "AI advisor is currently unavailable. Please try again later or contact support."
    try:
        # Build a minimal chat with a helpful system prompt
        messages = [
            {"role": "system", "content": "You are a helpful, safe, and concise personal finance assistant."},
            {"role": "user", "content": prompt},
        ]

        inputs = ai_tokenizer.apply_chat_template(
            messages,
            add_generation_prompt=True,
            tokenize=True,
            return_dict=True,
            return_tensors="pt",
        )
        # Move tensors to the correct device
        inputs = {k: v.to(ai_model.device if hasattr(ai_model, "device") else device) for k, v in inputs.items()}

        with torch.no_grad():
            outputs = ai_model.generate(
                **inputs,
                max_new_tokens=max_length,
                do_sample=True,
                temperature=0.7,
                top_p=0.9,
                repetition_penalty=1.1,
                pad_token_id=ai_tokenizer.eos_token_id,
            )

        # Only decode generated continuation
        start = inputs["input_ids"].shape[-1]
        text = ai_tokenizer.decode(outputs[0][start:], skip_special_tokens=True)
        return text.strip()
    except Exception as e:
        logger.error(f"Error generating AI response: {e}")
        return "I'm having trouble generating a response right now. Please try again later."
    
    """
    Generate AI-powered text using Groq Llama models
    """
    global groq_client
    if groq_client is None:
        return "AI advisor is currently unavailable. Please try again later or contact support."
    
    try:
        messages = [
            {"role": "system", "content": "You are a helpful, safe, and concise personal finance assistant."},
            {"role": "user", "content": prompt},
        ]

        completion = groq_client.chat.completions.create(
            messages=messages,
            model="llama3-8b-8192",
            max_completion_tokens=max_length,
            temperature=0.7,
            top_p=0.9,
            stop=None
        )
        
        return completion.choices[0].message.content.strip()
        
    except Exception as e:
        logger.error(f"Error generating AI response with Groq: {e}")
        return "I'm having trouble generating a response right now. Please try again later."



# Register all API blueprints
app.register_blueprint(investment_bp, url_prefix='/api/investment')
app.register_blueprint(tax_bp, url_prefix='/api/tax')
app.register_blueprint(budget_bp, url_prefix='/api/budget')
app.register_blueprint(chat_bp, url_prefix='/api/chat')
app.register_blueprint(market_bp, url_prefix='/api/market')

# Initialize database on startup
try:
    init_db()
    logger.info("Database initialized successfully")
except Exception as e:
    logger.error(f"Database initialization failed: {e}")

# Initialize AI model (on startup)
model_loaded = initialize_ai_model()

# Create necessary directories and templates
def create_missing_templates():
    """Create missing error templates"""
    errors_dir = os.path.join('templates', 'errors')
    os.makedirs(errors_dir, exist_ok=True)
    
    # Create static directory
    os.makedirs('static', exist_ok=True)
    
    # Create empty favicon if it doesn't exist
    favicon_path = os.path.join('static', 'favicon.ico')
    if not os.path.exists(favicon_path):
        with open(favicon_path, 'wb') as f:
            f.write(b'')  # Empty file as placeholder
    
    templates = {
        '404.html': '''<!DOCTYPE html>
<html>
<head>
    <title>404 - Page Not Found</title>
    <style>
        body { font-family: Arial, sans-serif; text-align: center; margin-top: 50px; }
        .error-code { font-size: 6rem; color: #007bff; margin: 0; }
        .container { max-width: 600px; margin: 0 auto; padding: 20px; }
        .btn { display: inline-block; padding: 10px 20px; margin: 10px; text-decoration: none; 
               background: #007bff; color: white; border-radius: 5px; }
    </style>
</head>
<body>
    <div class="container">
        <h1 class="error-code">404</h1>
        <h2>Page Not Found</h2>
        <p>Sorry, the page you are looking for doesn't exist.</p>
        <a href="/" class="btn">Go Home</a>
    </div>
</body>
</html>''',
        
        '500.html': '''<!DOCTYPE html>
<html>
<head>
    <title>500 - Server Error</title>
    <style>
        body { font-family: Arial, sans-serif; text-align: center; margin-top: 50px; }
        .error-code { font-size: 6rem; color: #dc3545; margin: 0; }
        .container { max-width: 600px; margin: 0 auto; padding: 20px; }
        .btn { display: inline-block; padding: 10px 20px; margin: 10px; text-decoration: none; 
               background: #007bff; color: white; border-radius: 5px; }
    </style>
</head>
<body>
    <div class="container">
        <h1 class="error-code">500</h1>
        <h2>Server Error</h2>
        <p>Something went wrong on our end. We're working to fix it.</p>
        <a href="/" class="btn">Go Home</a>
        <a href="javascript:window.location.reload()" class="btn">Try Again</a>
    </div>
</body>
</html>''',
        
        '403.html': '''<!DOCTYPE html>
<html>
<head>
    <title>403 - Access Forbidden</title>
    <style>
        body { font-family: Arial, sans-serif; text-align: center; margin-top: 50px; }
        .error-code { font-size: 6rem; color: #ffc107; margin: 0; }
        .container { max-width: 600px; margin: 0 auto; padding: 20px; }
        .btn { display: inline-block; padding: 10px 20px; margin: 10px; text-decoration: none; 
               background: #007bff; color: white; border-radius: 5px; }
    </style>
</head>
<body>
    <div class="container">
        <h1 class="error-code">403</h1>
        <h2>Access Forbidden</h2>
        <p>You don't have permission to access this resource.</p>
        <a href="/" class="btn">Go Home</a>
        <a href="/login" class="btn">Login</a>
    </div>
</body>
</html>'''
    }
    
    for filename, content in templates.items():
        filepath = os.path.join(errors_dir, filename)
        if not os.path.exists(filepath):
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
    
    logger.info("Error templates created successfully")

# Create templates on startup
create_missing_templates()

# Decorators for authentication and authorization
def login_required(f):
    """Decorator to require user login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def professional_required(f):
    """Decorator to require professional user role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_role' not in session or session['user_role'] != 'professional':
            flash('Professional access required for this feature', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Decorator to require admin user role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_role' not in session or session['user_role'] != 'admin':
            flash('Administrator access required', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    """Handle 404 errors"""
    try:
        return render_template('errors/404.html'), 404
    except:
        # Fallback if template fails
        return '''
        <html><head><title>404 - Not Found</title></head>
        <body style="font-family:Arial,sans-serif;text-align:center;margin-top:50px;">
            <h1 style="font-size:6rem;color:#007bff;">404</h1>
            <h2>Page Not Found</h2>
            <p>Sorry, the page you're looking for doesn't exist.</p>
            <a href="/" style="display:inline-block;padding:10px 20px;background:#007bff;color:white;text-decoration:none;border-radius:5px;">Go Home</a>
        </body></html>
        ''', 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    logger.error(f"Internal server error: {error}")
    try:
        return render_template('errors/500.html'), 500
    except:
        # Fallback if template fails
        return '''
        <html><head><title>500 - Server Error</title></head>
        <body style="font-family:Arial,sans-serif;text-align:center;margin-top:50px;">
            <h1 style="font-size:6rem;color:#dc3545;">500</h1>
            <h2>Server Error</h2>
            <p>Something went wrong. Please try again later.</p>
            <a href="/" style="display:inline-block;padding:10px 20px;background:#007bff;color:white;text-decoration:none;border-radius:5px;">Go Home</a>
        </body></html>
        ''', 500

@app.errorhandler(403)
def forbidden_error(error):
    """Handle 403 errors"""
    try:
        return render_template('errors/403.html'), 403
    except:
        # Fallback if template fails
        return '''
        <html><head><title>403 - Forbidden</title></head>
        <body style="font-family:Arial,sans-serif;text-align:center;margin-top:50px;">
            <h1 style="font-size:6rem;color:#ffc107;">403</h1>
            <h2>Access Forbidden</h2>
            <p>You don't have permission to access this resource.</p>
            <a href="/" style="display:inline-block;padding:10px 20px;background:#007bff;color:white;text-decoration:none;border-radius:5px;">Go Home</a>
        </body></html>
        ''', 403

# Favicon route
@app.route('/favicon.ico')
def favicon():
    """Serve favicon"""
    try:
        return send_from_directory('static', 'favicon.ico', mimetype='image/vnd.microsoft.icon')
    except:
        # Return empty response if favicon not found
        return '', 204

# Context processors for templates
@app.context_processor
def inject_user_data():
    """Inject user data into all templates"""
    return {
        'current_user': {
            'id': session.get('user_id'),
            'username': session.get('username'),
            'role': session.get('user_role', 'student'),
            'is_authenticated': 'user_id' in session
        },
        'app_config': {
            'version': '1.0.0',
            'environment': 'development' if app.debug else 'production',
            'ai_model_loaded': model_loaded
        }
    }

# Main routes
@app.route('/')
def index():
    """Landing page"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    
    # Get some stats for landing page
    try:
        conn = get_db_connection()
        total_users = conn.execute('SELECT COUNT(*) FROM users').fetchone()[0]
        total_investments = conn.execute('SELECT COUNT(*) FROM investments').fetchone()[0]
        conn.close()
        
        stats = {
            'total_users': total_users,
            'total_investments': total_investments,
            'features_count': 8
        }
    except Exception as e:
        logger.error(f"Error fetching stats: {e}")
        stats = {'total_users': 0, 'total_investments': 0, 'features_count': 8}
    
    return render_template('index.html', stats=stats)

@app.route('/about')
def about():
    """About page"""
    return render_template('about.html')

@app.route('/features')
def features():
    """Features page"""
    return render_template('features.html')

@app.route('/pricing')
def pricing():
    """Pricing page"""
    return render_template('pricing.html')

# Authentication routes
@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration"""
    if request.method == 'POST':
        try:
            # Get form data
            username = request.form.get('username', '').strip()
            email = request.form.get('email', '').strip()
            password = request.form.get('password', '')
            confirm_password = request.form.get('confirm_password', '')
            role = request.form.get('role', 'student')
            full_name = request.form.get('full_name', '').strip()
            phone = request.form.get('phone', '').strip()
            
            # Validation
            if not all([username, email, password, confirm_password]):
                flash('All fields are required', 'error')
                return render_template('register.html')
            
            if password != confirm_password:
                flash('Passwords do not match', 'error')
                return render_template('register.html')
            
            if len(password) < 6:
                flash('Password must be at least 6 characters long', 'error')
                return render_template('register.html')
            
            # Check if user exists
            if get_user(username):
                flash('Username already exists', 'error')
                return render_template('register.html')
            
            # Create user
            user_id = create_user(username, email, password, role, full_name, phone)
            if user_id:
                session['user_id'] = user_id
                session['username'] = username
                session['user_role'] = role
                
                logger.info(f"New user registered: {username} ({role})")
                flash('Registration successful! Welcome to Finance Advisor!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Registration failed. Please try again.', 'error')
                
        except Exception as e:
            logger.error(f"Registration error: {e}")
            flash('An error occurred during registration', 'error')
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    if request.method == 'POST':
        try:
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '')
            remember_me = request.form.get('remember_me', False)
            
            if not username or not password:
                flash('Username and password are required', 'error')
                return render_template('login.html')
            
            user = get_user(username)
            if user and check_password_hash(user['password'], password):
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['user_role'] = user['role']
                
                # Set session permanent if remember me is checked
                if remember_me:
                    session.permanent = True
                
                logger.info(f"User logged in: {username}")
                flash(f'Welcome back, {username}!', 'success')
                
                # Redirect to next page if provided
                next_page = request.args.get('next')
                if next_page:
                    return redirect(next_page)
                
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid username or password', 'error')
                logger.warning(f"Failed login attempt for username: {username}")
                
        except Exception as e:
            logger.error(f"Login error: {e}")
            flash('An error occurred during login', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """User logout"""
    username = session.get('username', 'User')
    session.clear()
    logger.info(f"User logged out: {username}")
    flash('You have been logged out successfully', 'info')
    return redirect(url_for('index'))

# Dashboard and main application routes
@app.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard"""
    try:
        user_role = session.get('user_role', 'student')
        user_id = session['user_id']
        
        # Get user's financial summary
        budget_data = get_budget(user_id)
        investments = get_investments(user_id)
        
        # Calculate portfolio metrics
        portfolio_metrics = calculate_portfolio_metrics(investments, user_role)
        
        # Get recent chat messages
        recent_chats = get_chat_history(user_id, limit=3)
        
        # Get financial health score
        financial_health = calculate_financial_health(budget_data, portfolio_metrics)
        
        return render_template('dashboard.html', 
                             user_role=user_role,
                             budget_data=budget_data,
                             investments=investments,
                             portfolio_metrics=portfolio_metrics,
                             recent_chats=recent_chats,
                             financial_health=financial_health)
                             
    except Exception as e:
        logger.error(f"Dashboard error for user {session.get('user_id')}: {e}")
        flash('Error loading dashboard data', 'error')
        return render_template('dashboard.html', 
                             user_role='student',
                             budget_data=None,
                             investments=[],
                             portfolio_metrics={},
                             recent_chats=[],
                             financial_health={})

@app.route('/budget')
@login_required
def budget():
    """Budget planner page"""
    try:
        budget_data = get_budget(session['user_id'])
        
        # Get budget history for charts
        conn = get_db_connection()
        budget_history = conn.execute('''
            SELECT income, expenses, savings, month, year 
            FROM budgets 
            WHERE user_id = ? 
            ORDER BY year DESC, month DESC 
            LIMIT 12
        ''', (session['user_id'],)).fetchall()
        conn.close()
        
        return render_template('budget.html', 
                             budget_data=budget_data,
                             budget_history=budget_history)
    except Exception as e:
        logger.error(f"Budget page error: {e}")
        flash('Error loading budget data', 'error')
        return render_template('budget.html', budget_data=None, budget_history=[])

@app.route('/investment')
@login_required
def investment():
    """Investment planning page"""
    try:
        investments = get_investments(session['user_id'])
        user_role = session.get('user_role', 'student')
        
        # Calculate portfolio performance
        portfolio_performance = calculate_portfolio_performance(investments, user_role)
        
        return render_template('investment.html', 
                             investments=investments, 
                             user_role=user_role,
                             portfolio_performance=portfolio_performance)
    except Exception as e:
        logger.error(f"Investment page error: {e}")
        flash('Error loading investment data', 'error')
        return render_template('investment.html', 
                             investments=[], 
                             user_role='student',
                             portfolio_performance={})

@app.route('/tax')
@login_required
def tax():
    """Tax calculator and planning page"""
    try:
        user_role = session.get('user_role', 'student')
        
        # Get user's tax history
        conn = get_db_connection()
        tax_history = conn.execute('''
            SELECT * FROM tax_records 
            WHERE user_id = ? 
            ORDER BY financial_year DESC 
            LIMIT 5
        ''', (session['user_id'],)).fetchall()
        conn.close()
        
        return render_template('tax.html', 
                             user_role=user_role,
                             tax_history=tax_history)
    except Exception as e:
        logger.error(f"Tax page error: {e}")
        flash('Error loading tax data', 'error')
        return render_template('tax.html', user_role='student', tax_history=[])

@app.route('/summarizer')
@login_required
def summarizer():
    """AI-powered financial summarizer"""
    try:
        user_id = session['user_id']
        
        # Get comprehensive user data for AI analysis
        budget_data = get_budget(user_id)
        investments = get_investments(user_id)
        
        # Generate AI summary
        summary_data = {
            'budget_summary': generate_budget_summary(budget_data),
            'investment_summary': generate_investment_summary(investments),
            'recommendations': generate_ai_recommendations(budget_data, investments)
        }
        
        return render_template('summarizer.html', summary_data=summary_data)
    except Exception as e:
        logger.error(f"Summarizer error: {e}")
        flash('Error generating financial summary', 'error')
        return render_template('summarizer.html', summary_data={})

@app.route('/learning')
@login_required
def learning():
    """Learning hub page"""
    user_role = session.get('user_role', 'student')
    return render_template('learning.html', user_role=user_role)

@app.route('/emergency')
@login_required
def emergency():
    """Emergency fund planning page"""
    try:
        budget_data = get_budget(session['user_id'])
        
        # Get emergency fund data
        conn = get_db_connection()
        emergency_fund = conn.execute('''
            SELECT * FROM emergency_funds 
            WHERE user_id = ? 
            ORDER BY created_at DESC 
            LIMIT 1
        ''', (session['user_id'],)).fetchone()
        conn.close()
        
        return render_template('emergency.html', 
                             budget_data=budget_data,
                             emergency_fund=emergency_fund)
    except Exception as e:
        logger.error(f"Emergency fund page error: {e}")
        flash('Error loading emergency fund data', 'error')
        return render_template('emergency.html', budget_data=None, emergency_fund=None)

# API information routes
@app.route('/api')
def api_info():
    """API information and documentation"""
    return jsonify({
        'version': '1.0.0',
        'endpoints': {
            'investment': '/api/investment',
            'tax': '/api/tax',
            'budget': '/api/budget',
            'chat': '/api/chat',
            'market': '/api/market'
        },
        'ai_model': {
            'name': 'Groq Llama 3-8B',
            'status': 'connected' if model_loaded else 'not_connected',
            'provider': 'Groq'
        }
    })


@app.route('/api/health')
def api_health():
    """API health check"""
    try:
        # Test database connection
        conn = get_db_connection()
        conn.execute('SELECT 1').fetchone()
        conn.close()
        
        # Test external services
        market_status = test_market_connection()
        
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'database': 'connected',
            'market_data': 'available' if market_status else 'unavailable',
            'ai_model': 'loaded' if model_loaded else 'not_loaded',
            'version': '1.0.0'
        })
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({
            'status': 'unhealthy',
            'timestamp': datetime.now().isoformat(),
            'error': str(e),
            'version': '1.0.0'
        }), 500

# Chat API endpoint (integrated here for AI model access)
@app.route('/api/chat/query', methods=['POST'])
@login_required
def chat_query():
    """Chat with AI advisor"""
    try:
        data = request.get_json()
        message = data.get('message', '')
        user_role = session.get('user_role', 'student')
        
        if not message:
            return jsonify({'error': 'Message is required'}), 400
        
        # Generate AI response
        response = generate_ai_response(message, max_length=400)
        
        # Save to database
        save_chat_message(session['user_id'], message, response)
        
        return jsonify({
            'response': response,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Chat query error: {e}")
        return jsonify({'error': 'Error processing chat query'}), 500

@app.route('/finance', methods=['GET', 'POST'])  
def finance():
    """Dedicated Finance LLM Route"""
    ai_answer = None
    error = None
    
    if request.method == 'POST':
        stock_question = request.form.get('stock_question', '').strip()
        
        if stock_question:
            try:
                # Use dedicated Finance LLM
                ai_answer = finance_llm.analyze_query(stock_question)
                
                # Save to chat history if user is logged in
                if 'user_id' in session:
                    save_chat_message(session['user_id'], stock_question, ai_answer)
                    
            except Exception as e:
                logger.error(f"Finance route error: {e}")
                error = f"Error processing query: {str(e)}"
        else:
            error = "Please enter a financial question."
    
    return render_template('finance_agent.html',
                         ai_answer=ai_answer,
                         error=error,
                         agent_loaded=finance_llm.client is not None)


# Utility functions
def calculate_portfolio_metrics(investments, user_role):
    """Calculate portfolio performance metrics"""
    if not investments:
        return {}
    
    total_invested = sum(inv['value'] for inv in investments)
    current_value = 0
    
    if user_role == 'professional':
        # Calculate current value with real-time prices
        for investment in investments:
            try:
                ticker = yf.Ticker(investment['symbol'])
                current_price = ticker.history(period="1d")['Close'].iloc[-1]
                current_value += current_price * investment['quantity']
            except:
                current_value += investment['value']
    else:
        current_value = total_invested  # Student users see static values
    
    total_gain_loss = current_value - total_invested
    gain_loss_percent = (total_gain_loss / total_invested * 100) if total_invested > 0 else 0
    
    return {
        'total_invested': total_invested,
        'current_value': current_value,
        'total_gain_loss': total_gain_loss,
        'gain_loss_percent': gain_loss_percent,
        'investment_count': len(investments)
    }

def calculate_portfolio_performance(investments, user_role):
    """Calculate detailed portfolio performance"""
    return calculate_portfolio_metrics(investments, user_role)

def calculate_financial_health(budget_data, portfolio_metrics):
    """Calculate overall financial health score"""
    score = 0
    factors = []
    
    if budget_data:
        # Savings rate factor
        if budget_data['income'] > 0:
            savings_rate = (budget_data['savings'] / budget_data['income']) * 100
            if savings_rate >= 20:
                score += 30
                factors.append("Excellent savings rate")
            elif savings_rate >= 10:
                score += 20
                factors.append("Good savings rate")
            else:
                score += 10
                factors.append("Low savings rate")
    
    # Investment diversification factor
    if portfolio_metrics.get('investment_count', 0) > 0:
        score += 25
        factors.append("Has investments")
        
        if portfolio_metrics.get('gain_loss_percent', 0) > 0:
            score += 15
            factors.append("Positive returns")
    
    # Emergency fund factor (simplified)
    if budget_data and budget_data['savings'] > 0:
        score += 20
        factors.append("Building emergency fund")
    
    # Cap score at 100
    score = min(score, 100)
    
    # Determine health level
    if score >= 80:
        level = "Excellent"
        color = "success"
    elif score >= 60:
        level = "Good"
        color = "primary"
    elif score >= 40:
        level = "Fair"
        color = "warning"
    else:
        level = "Needs Improvement"
        color = "danger"
    
    return {
        'score': score,
        'level': level,
        'color': color,
        'factors': factors
    }

def generate_budget_summary(budget_data):
    """Generate budget summary for AI analysis"""
    if not budget_data:
        return "No budget data available"
    
    return f"Monthly income: ₹{budget_data['income']:,.2f}, Expenses: ₹{budget_data['expenses']:,.2f}, Savings: ₹{budget_data['savings']:,.2f}"

def generate_investment_summary(investments):
    """Generate investment summary for AI analysis"""
    if not investments:
        return "No investments recorded"
    
    total_value = sum(inv['value'] for inv in investments)
    return f"Total investments: {len(investments)} positions worth ₹{total_value:,.2f}"

def generate_ai_recommendations(budget_data, investments):
    """Generate AI-powered recommendations"""
    recommendations = []
    
    if budget_data:
        savings_rate = (budget_data['savings'] / budget_data['income'] * 100) if budget_data['income'] > 0 else 0
        if savings_rate < 20:
            recommendations.append("Consider increasing your savings rate to at least 20%")
    
    if len(investments) < 3:
        recommendations.append("Diversify your portfolio by adding more investment options")
    
    return recommendations

def test_market_connection():
    """Test connection to market data service"""
    try:
        ticker = yf.Ticker("SPY")
        ticker.history(period="1d")
        return True
    except:
        return False

# CLI commands
@app.cli.command()
def init_db_command():
    """Initialize the database"""
    try:
        init_db()
        print("Database initialized successfully!")
    except Exception as e:
        print(f"Database initialization failed: {e}")

@app.cli.command()
def create_admin():
    """Create an admin user"""
    username = input("Admin username: ")
    email = input("Admin email: ")
    password = input("Admin password: ")
    
    try:
        user_id = create_user(username, email, password, 'admin', 'Administrator', '')
        if user_id:
            print(f"Admin user '{username}' created successfully!")
        else:
            print("Failed to create admin user")
    except Exception as e:
        print(f"Error creating admin user: {e}")

@app.cli.command()
def load_ai_model():
    """Load AI model manually"""
    success = initialize_ai_model()
    if success:
        print("AI model loaded successfully!")
    else:
        print("Failed to load AI model")
        

# Development route for testing
@app.route('/test')
def test_page():
    """Test page for development"""
    if not app.debug:
        return "Not available in production", 404
    
    return render_template('test.html')

@app.route('/debug-config')
def debug_config():
    """Debug route to check configuration"""
    if not app.debug:
        return "Debug not available in production", 403
    
    return jsonify({
        'groq_api_key_exists': bool(os.environ.get('GROQ_API_KEY')),
        'groq_api_key_length': len(os.environ.get('GROQ_API_KEY', '')),
        'env_file_exists': os.path.exists('.env'),
        'model_loaded': model_loaded,
        'finance_agent_exists': finance_agent is not None
    })


if __name__ == '__main__':
    # Create necessary directories
    os.makedirs('logs', exist_ok=True)
    os.makedirs('uploads', exist_ok=True)
    
    # Start the application
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('DEBUG', 'True').lower() == 'true'
    
    logger.info(f"Starting Finance Advisor application on port {port}")
    logger.info(f"AI Model Status: {'Loaded' if model_loaded else 'Not Loaded'}")
    
    app.run(host='0.0.0.0', port=port, debug=debug)
