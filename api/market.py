from flask import Blueprint, request, jsonify, session
import yfinance as yf
from datetime import datetime, timedelta

market_bp = Blueprint('market', __name__)

@market_bp.route('/data', methods=['GET'])
def get_market_data():
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    
    user_role = session.get('user_role', 'student')
    symbol = request.args.get('symbol', 'SPY')
    
    # Role-based symbol restrictions
    if user_role == 'student':
        allowed_symbols = ['SPY', 'QQQ', 'VTI', 'NIFTYBEES.NS', 'SENSEX.BO']
        if symbol not in allowed_symbols:
            return jsonify({'error': 'Access restricted to major indices only'}), 403
    
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info
        hist = ticker.history(period="1mo")
        
        if hist.empty:
            return jsonify({'error': 'No data available for symbol'}), 404
        
        # Calculate technical indicators
        current_price = hist['Close'].iloc[-1]
        prev_close = hist['Close'].iloc[-2] if len(hist) > 1 else current_price
        change = current_price - prev_close
        change_percent = (change / prev_close) * 100
        
        # Volume analysis
        avg_volume = hist['Volume'].mean()
        current_volume = hist['Volume'].iloc[-1]
        volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1
        
        # Price ranges
        week_high = hist['High'].tail(7).max()
        week_low = hist['Low'].tail(7).min()
        month_high = hist['High'].max()
        month_low = hist['Low'].min()
        
        market_data = {
            'symbol': symbol,
            'name': info.get('longName', symbol),
            'current_price': current_price,
            'change': change,
            'change_percent': change_percent,
            'volume': current_volume,
            'avg_volume': avg_volume,
            'volume_ratio': volume_ratio,
            'week_high': week_high,
            'week_low': week_low,
            'month_high': month_high,
            'month_low': month_low,
            'market_cap': info.get('marketCap', 0),
            'pe_ratio': info.get('trailingPE', 0),
            'dividend_yield': info.get('dividendYield', 0),
            'beta': info.get('beta', 0),
            'sector': info.get('sector', 'N/A'),
            'last_updated': datetime.now().isoformat()
        }
        
        # Add historical data for charts
        if user_role == 'professional':
            chart_data = []
            for date, row in hist.iterrows():
                chart_data.append({
                    'date': date.strftime('%Y-%m-%d'),
                    'open': row['Open'],
                    'high': row['High'],
                    'low': row['Low'],
                    'close': row['Close'],
                    'volume': row['Volume']
                })
            market_data['chart_data'] = chart_data
        
        return jsonify(market_data)
    
    except Exception as e:
        return jsonify({'error': f'Market data error: {str(e)}'}), 500

@market_bp.route('/indices', methods=['GET'])
def get_major_indices():
    """Get major market indices data"""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    
    indices = {
        'US': ['^GSPC', '^IXIC', '^DJI'],
        'India': ['^NSEI', '^BSESN']
    }
    
    try:
        market_data = {}
        
        for region, symbols in indices.items():
            market_data[region] = []
            for symbol in symbols:
                ticker = yf.Ticker(symbol)
                info = ticker.info
                hist = ticker.history(period="1d")
                
                if not hist.empty:
                    current_price = hist['Close'].iloc[-1]
                    prev_close = info.get('previousClose', current_price)
                    change = current_price - prev_close
                    change_percent = (change / prev_close) * 100 if prev_close > 0 else 0
                    
                    market_data[region].append({
                        'symbol': symbol,
                        'name': info.get('longName', symbol),
                        'price': current_price,
                        'change': change,
                        'change_percent': change_percent
                    })
        
        return jsonify(market_data)
    
    except Exception as e:
        return jsonify({'error': f'Indices data error: {str(e)}'}), 500

@market_bp.route('/search', methods=['GET'])
def search_symbols():
    """Search for stock symbols"""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    
    user_role = session.get('user_role', 'student')
    query = request.args.get('query', '').upper()
    
    if not query:
        return jsonify({'error': 'Search query required'}), 400
    
    # For students, limit search to major ETFs and indices
    if user_role == 'student':
        student_symbols = {
            'SPY': 'SPDR S&P 500 ETF',
            'QQQ': 'Invesco QQQ ETF',
            'VTI': 'Vanguard Total Stock Market ETF',
            'NIFTYBEES': 'Nippon India ETF Nifty BeES'
        }
        
        results = []
        for symbol, name in student_symbols.items():
            if query in symbol or query in name.upper():
                results.append({'symbol': symbol, 'name': name})
        
        return jsonify({'results': results[:10]})
    
    # For professionals, allow broader search (simplified mock)
    try:
        # This would ideally use a proper symbol search API
        common_symbols = {
            'AAPL': 'Apple Inc.',
            'GOOGL': 'Alphabet Inc.',
            'MSFT': 'Microsoft Corporation',
            'AMZN': 'Amazon.com Inc.',
            'TSLA': 'Tesla Inc.',
            'RELIANCE.NS': 'Reliance Industries',
            'TCS.NS': 'Tata Consultancy Services',
            'INFY.NS': 'Infosys Limited'
        }
        
        results = []
        for symbol, name in common_symbols.items():
            if query in symbol or query in name.upper():
                results.append({'symbol': symbol, 'name': name})
        
        return jsonify({'results': results[:10]})
    
    except Exception as e:
        return jsonify({'error': f'Search error: {str(e)}'}), 500

@market_bp.route('/news', methods=['GET'])
def get_market_news():
    """Get market news (professional only)"""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    
    user_role = session.get('user_role', 'student')
    if user_role != 'professional':
        return jsonify({'error': 'Professional access required'}), 403
    
    # Mock news data (in production, integrate with news API)
    news = [
        {
            'title': 'Market Rally Continues Amid Economic Optimism',
            'summary': 'Major indices posted gains as investors remain optimistic about economic recovery.',
            'timestamp': datetime.now().isoformat(),
            'source': 'Financial News'
        },
        {
            'title': 'Tech Stocks Lead Market Higher',
            'summary': 'Technology sector outperforms as earnings season shows strong results.',
            'timestamp': (datetime.now() - timedelta(hours=2)).isoformat(),
            'source': 'Tech Finance'
        }
    ]
    
    return jsonify({'news': news})
