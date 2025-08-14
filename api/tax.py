from flask import Blueprint, request, jsonify, session

tax_bp = Blueprint('tax', __name__)

# Indian Income Tax Slabs (2024-25)
TAX_SLABS_OLD = [
    (250000, 0),
    (500000, 0.05),
    (1000000, 0.20),
    (float('inf'), 0.30)
]

TAX_SLABS_NEW = [
    (300000, 0),
    (600000, 0.05),
    (900000, 0.10),
    (1200000, 0.15),
    (1500000, 0.20),
    (float('inf'), 0.30)
]


def calculate_tax(income, regime='new'):
    """Calculate income tax based on selected regime"""
    slabs = TAX_SLABS_NEW if regime == 'new' else TAX_SLABS_OLD
    tax = 0
    prev_limit = 0

    for limit, rate in slabs:
        if income <= prev_limit:
            break
        taxable_in_slab = min(income, limit) - prev_limit
        tax += taxable_in_slab * rate
        prev_limit = limit

    # Add cess (4% on total tax)
    cess = tax * 0.04
    total_tax = tax + cess

    return {
        'gross_income': income,
        'taxable_income': income,
        'tax_before_cess': tax,
        'cess': cess,
        'total_tax': total_tax,
        'net_income': income - total_tax,
        'effective_rate': (total_tax / income * 100) if income > 0 else 0
    }


def get_tax_advice(income, current_tax, user_role):
    from app import generate_ai_response
    """Generate tax advice using the local Granite model"""

    if user_role == 'professional':
        prompt = f"""
        As a professional tax advisor, provide comprehensive tax optimization strategies for:

        Annual Income: ₹{income:,.2f}
        Current Tax Liability: ₹{current_tax:,.2f}

        Provide:
        1. Section 80C investments (up to ₹1.5 lakh)
        2. Section 80D health insurance deductions
        3. Section 24(b) home loan interest deduction
        4. Section 80E education loan interest
        5. New vs Old tax regime comparison
        6. Advanced tax-saving strategies
        7. Capital gains tax optimization
        8. HRA and LTA optimization
        9. Professional expense deductions
        10. Investment planning for tax efficiency
        """
    else:
        prompt = f"""
        As a friendly tax advisor for students/beginners, provide simple tax guidance for:

        Annual Income: ₹{income:,.2f}
        Current Tax Liability: ₹{current_tax:,.2f}

        Explain in simple terms:
        1. Basic tax-saving investments (PPF, ELSS, NSC)
        2. Section 80C deductions (₹1.5 lakh limit)
        3. Health insurance benefits under 80D
        4. New vs Old tax regime - which is better?
        5. Simple tax-saving tips
        6. When to start tax planning
        7. Basic deductions available
        """

    return generate_ai_response(prompt, max_length=500)


@tax_bp.route('/calculate', methods=['POST'])
def calculate_tax_liability():
    """Calculate tax liability and suggest better regime"""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401

    data = request.get_json()
    income = data.get('income', 0)
    regime = data.get('regime', 'new')
    deductions = data.get('deductions', 0)

    # Tax for both regimes
    old_regime_tax = calculate_tax(income - deductions, 'old')
    new_regime_tax = calculate_tax(income, 'new')

    # Choose better
    better_regime = 'old' if old_regime_tax['total_tax'] < new_regime_tax['total_tax'] else 'new'
    savings = abs(old_regime_tax['total_tax'] - new_regime_tax['total_tax'])

    # AI tax advice
    user_role = session.get('user_role', 'student')
    advice = get_tax_advice(income, min(old_regime_tax['total_tax'], new_regime_tax['total_tax']), user_role)

    return jsonify({
        'old_regime': old_regime_tax,
        'new_regime': new_regime_tax,
        'better_regime': better_regime,
        'potential_savings': savings,
        'advice': advice
    })


@tax_bp.route('/filing-assistance', methods=['POST'])
def filing_assistance():
    """Provide ITR filing guidance using local Granite model"""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401

    user_role = session.get('user_role', 'student')

    if user_role != 'professional':
        return jsonify({'error': 'Professional access required'}), 403

    data = request.get_json()

    prompt = f"""
    As a professional tax filing assistant, guide the user through ITR filing process:

    Income Details: {data.get('income_details', 'Not provided')}
    Investment Details: {data.get('investments', 'Not provided')}
    Deduction Claims: {data.get('deductions', 'Not provided')}

    Provide:
    1. ITR form selection (ITR-1, ITR-2, ITR-3, etc.)
    2. Document preparation checklist
    3. Key sections to fill carefully
    4. Common mistakes to avoid
    5. Verification process
    6. Important deadlines
    7. E-filing tips
    8. Post-filing compliance
    """

    guidance = generate_ai_response(prompt, max_length=600)

    return jsonify({'filing_guidance': guidance})


@tax_bp.route('/deductions', methods=['GET'])
def get_deductions():
    """Get available tax deductions based on user role"""
    user_role = session.get('user_role', 'student')

    if user_role == 'professional':
        deductions = {
            'section_80c': {
                'limit': 150000,
                'options': ['PPF', 'ELSS', 'EPF', 'Life Insurance', 'NSC', 'Tax Saver FD', 'ULIP']
            },
            'section_80d': {
                'self_family': 25000,
                'parents': 25000,
                'senior_parents': 50000
            },
            'section_24b': {
                'home_loan_interest': 200000
            },
            'section_80e': {
                'education_loan': 'No limit'
            },
            'hra': {
                'calculation': 'Least of: Actual HRA, 50%/40% of salary, Rent - 10% of salary'
            }
        }
    else:
        deductions = {
            'section_80c': {
                'limit': 150000,
                'beginner_options': ['PPF', 'ELSS Mutual Funds', 'Life Insurance Premium']
            },
            'section_80d': {
                'health_insurance': 'Up to ₹25,000 for self and family'
            },
            'basic_deductions': {
                'standard_deduction': 50000,
                'professional_tax': 'Up to ₹2,500'
            }
        }

    return jsonify(deductions)
