from flask import Blueprint, request, jsonify, session
import yfinance as yf
from models import save_investment, get_investments
import json

investment_bp = Blueprint('investment', __name__)


def get_local_recommendation(user_data, market_data):
    from app import generate_ai_response
    """Generate investment recommendations using the locally loaded Granite model."""
    prompt = f"""
    As a professional financial advisor, analyze the following user profile and market data to provide investment recommendations:
    
    User Profile:
    - Monthly Income: ₹{user_data.get('income', 0):,.2f}
    - Monthly Expenses: ₹{user_data.get('expenses', 0):,.2f}
    - Current Savings: ₹{user_data.get('savings', 0):,.2f}
    - Risk Tolerance: {user_data.get('risk_tolerance', 'moderate')}
    - Investment Goals: {user_data.get('goals', 'long-term growth')}
    
    Current Market Data:
    {json.dumps(market_data, indent=2)}
    
    Please provide:
    1. Asset allocation percentages
    2. Specific stock/fund recommendations
    3. Suggested investment amounts
    4. Risk assessment
    5. Expected returns
    
    Make advice actionable, clear, and suitable for the user's role.
    """

    return generate_ai_response(prompt, max_length=500)


@investment_bp.route('/analyze', methods=['POST'])
def analyze_investment():
    """Analyze user's investments and generate AI recommendations."""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401

    data = request.get_json()
    user_role = session.get('user_role', 'student')

    # Get market data
    try:
        if user_role == 'professional':
            symbols = data.get('symbols', ['SPY', 'QQQ', 'VTI'])
        else:
            symbols = ['SPY', 'QQQ']

        market_data = {}
        for symbol in symbols:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            hist = ticker.history(period="1mo")

            market_data[symbol] = {
                'current_price': info.get('currentPrice', 0),
                'change_percent': info.get('regularMarketChangePercent', 0),
                'volume': info.get('volume', 0),
                'market_cap': info.get('marketCap', 0),
                'pe_ratio': info.get('trailingPE', 0),
                'monthly_return': ((hist['Close'].iloc[-1] - hist['Close'].iloc[0]) / hist['Close'].iloc[0]) * 100
            }

    except Exception as e:
        return jsonify({'error': f'Market data error: {str(e)}'}), 500

    # User profile for AI
    user_data = {
        'income': data.get('income', 0),
        'expenses': data.get('expenses', 0),
        'savings': data.get('savings', 0),
        'risk_tolerance': data.get('risk_tolerance', 'moderate'),
        'goals': data.get('goals', 'long-term growth')
    }

    # Get AI recommendation from LOCAL model
    recommendation = get_local_recommendation(user_data, market_data)

    return jsonify({
        'market_data': market_data,
        'recommendation': recommendation,
        'user_role': user_role
    })


@investment_bp.route('/add', methods=['POST'])
def add_investment():
    """Add a new investment to the portfolio."""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401

    data = request.get_json()
    symbol = data.get('symbol')
    quantity = data.get('quantity')
    purchase_price = data.get('purchase_price')

    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info
        name = info.get('longName', symbol)

        save_investment(session['user_id'], symbol, name, quantity, purchase_price)
        return jsonify({'message': 'Investment added successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@investment_bp.route('/portfolio', methods=['GET'])
def get_portfolio():
    """Get all investments for the logged-in user."""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401

    investments = get_investments(session['user_id'])
    portfolio = []
    total_value = 0

    for investment in investments:
        try:
            ticker = yf.Ticker(investment['symbol'])
            current_price = ticker.history(period="1d")['Close'].iloc[-1]
            current_value = current_price * investment['quantity']
            gain_loss = current_value - investment['value']
            gain_loss_percent = (gain_loss / investment['value']) * 100

            portfolio.append({
                'id': investment['id'],
                'symbol': investment['symbol'],
                'name': investment['name'],
                'quantity': investment['quantity'],
                'purchase_price': investment['purchase_price'],
                'current_price': current_price,
                'current_value': current_value,
                'gain_loss': gain_loss,
                'gain_loss_percent': gain_loss_percent
            })
            total_value += current_value
        except:
            portfolio.append({
                'id': investment['id'],
                'symbol': investment['symbol'],
                'name': investment['name'],
                'quantity': investment['quantity'],
                'purchase_price': investment['purchase_price'],
                'current_price': investment['purchase_price'],
                'current_value': investment['value'],
                'gain_loss': 0,
                'gain_loss_percent': 0
            })
            total_value += investment['value']

    return jsonify({'portfolio': portfolio, 'total_value': total_value})


@investment_bp.route('/roi', methods=['POST'])
def calculate_roi():
    """Calculate return on investment."""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401

    investments = get_investments(session['user_id'])
    total_invested = 0
    current_value = 0

    for investment in investments:
        total_invested += investment['value']
        try:
            ticker = yf.Ticker(investment['symbol'])
            current_price = ticker.history(period="1d")['Close'].iloc[-1]
            current_value += current_price * investment['quantity']
        except:
            current_value += investment['value']

    roi = ((current_value - total_invested) / total_invested) * 100 if total_invested > 0 else 0

    return jsonify({
        'total_invested': total_invested,
        'current_value': current_value,
        'roi_percent': roi,
        'gain_loss': current_value - total_invested
    })
