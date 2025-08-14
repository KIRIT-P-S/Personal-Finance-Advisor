from flask import Blueprint, request, jsonify, session
from models import save_chat_message, get_chat_history
import yfinance as yf
from datetime import datetime

chat_bp = Blueprint('chat', __name__)


def get_market_context():
    """Get current market context for AI responses"""
    try:
        # Fetch major indices using yfinance
        sp500 = yf.Ticker("^GSPC")
        nasdaq = yf.Ticker("^IXIC")
        dow = yf.Ticker("^DJI")

        sp500_data = sp500.history(period="1d")
        nasdaq_data = nasdaq.history(period="1d")
        dow_data = dow.history(period="1d")

        context = f"""
        Current Market Data:
        S&P 500: {sp500_data['Close'].iloc[-1]:.2f}
        NASDAQ: {nasdaq_data['Close'].iloc[-1]:.2f}
        Dow Jones: {dow_data['Close'].iloc[-1]:.2f}
        """

        return context
    except:
        return "Market data temporarily unavailable."


def query_local_model(message, context="", user_role="student"):
    from app import generate_ai_response
    """Query locally loaded Granite LLM with financial + market context"""
    
    # Role-based system prompt
    if user_role == "professional":
        system_prompt = (
            "You are an advanced financial advisor for professional users. "
            "Provide detailed, sophisticated investment strategies, tax optimization, "
            "and portfolio management advice. Incorporate real-time market data "
            "and provide specific but well-reasoned recommendations."
        )
    else:
        system_prompt = (
            "You are a helpful financial advisor for beginners and students. "
            "Offer clear, educational financial guidance on budgeting, saving, "
            "and simple investing. Avoid heavy jargon and use easy examples."
        )

    full_prompt = f"""
    {system_prompt}

    {context}

    User Question: {message}

    Please provide accurate, useful financial advice. 
    If discussing investments, take the market context into account. 
    Always include a risk disclaimer for any investment suggestions.
    """

    # Call your local Granite model
    return generate_ai_response(full_prompt, max_length=400)


@chat_bp.route('/query', methods=['POST'])
def chat_query():
    """Handle chat queries and return AI response"""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401

    data = request.get_json()
    message = data.get('message', '').strip()
    user_role = session.get('user_role', 'student')

    if not message:
        return jsonify({'error': 'Message is required'}), 400

    # Market context
    market_context = get_market_context()

    # Add recent conversation history
    history = get_chat_history(session['user_id'], limit=3)
    context = market_context
    if history:
        context += "\n\nRecent conversation:\n"
        for chat in reversed(history):
            context += f"User: {chat['message']}\nAssistant: {chat['response']}\n"

    # Generate AI response locally
    response = query_local_model(message, context, user_role)

    # Save the message/response pair
    save_chat_message(session['user_id'], message, response)

    return jsonify({
        'response': response,
        'timestamp': datetime.now().isoformat()
    })


@chat_bp.route('/history', methods=['GET'])
def get_history():
    """Retrieve chat history"""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401

    limit = request.args.get('limit', 20, type=int)
    history = get_chat_history(session['user_id'], limit)

    return jsonify({
        'history': [dict(chat) for chat in history]
    })
