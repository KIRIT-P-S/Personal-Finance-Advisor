from flask import Blueprint, request, jsonify, session
from models import save_budget, get_budget

budget_bp = Blueprint('budget', __name__)


def get_budget_advice(income, expenses, savings, user_role):
    from app import generate_ai_response
    """Generate AI-powered budget optimization advice using local Granite model"""
    savings_rate = (savings / income * 100) if income > 0 else 0
    expense_ratio = (expenses / income * 100) if income > 0 else 0

    prompt = f"""
    As a financial advisor, analyze this budget and provide optimization advice:
    
    Monthly Income: ₹{income:,.2f}
    Monthly Expenses: ₹{expenses:,.2f}
    Monthly Savings: ₹{savings:,.2f}
    Savings Rate: {savings_rate:.1f}%
    Expense Ratio: {expense_ratio:.1f}%
    User Level: {user_role}
    
    Provide specific, actionable advice on:
    1. Budget optimization opportunities
    2. Expense reduction strategies
    3. Savings improvement recommendations
    4. Emergency fund guidance
    5. Investment readiness assessment
    
    Tailor advice to {"professional investor" if user_role == "professional" else "beginner/student"} level.
    """

    return generate_ai_response(prompt, max_length=350)


@budget_bp.route('/save', methods=['POST'])
def save_budget_data():
    """Save budget to the database"""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    
    data = request.get_json()
    income = data.get('income', 0)
    expenses = data.get('expenses', 0)
    savings = data.get('savings', 0)
    category = data.get('category', 'general')
    
    try:
        save_budget(session['user_id'], income, expenses, savings, category)
        return jsonify({'message': 'Budget saved successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@budget_bp.route('/optimize', methods=['POST'])
def optimize_budget():
    """Run optimization and give AI advice"""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    
    data = request.get_json()
    income = data.get('income', 0)
    expenses = data.get('expenses', 0)
    savings = data.get('savings', 0)
    user_role = session.get('user_role', 'student')

    if income > 0:
        budget_analysis = {
            'current_savings_rate': (savings / income) * 100,
            'recommended_savings_rate': 20,
            'current_expense_ratio': (expenses / income) * 100,
            'recommended_needs': income * 0.5,
            'recommended_wants': income * 0.3,
            'recommended_savings': income * 0.2,
            'surplus_deficit': savings - (income * 0.2)
        }
    else:
        budget_analysis = {'error': 'Income must be greater than 0'}

    # Use local Granite model
    advice = get_budget_advice(income, expenses, savings, user_role)

    return jsonify({'analysis': budget_analysis, 'advice': advice})


@budget_bp.route('/track', methods=['GET'])
def track_budget():
    """Retrieve last budget record"""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401
    
    budget_data = get_budget(session['user_id'])
    if budget_data:
        return jsonify(budget_data)
    else:
        return jsonify({'message': 'No budget data found'})
