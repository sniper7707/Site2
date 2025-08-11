from flask import Blueprint, request, jsonify
from src.models.user import db, User
from src.models.account import Account, Transaction
import json

account_bp = Blueprint('account', __name__)

@account_bp.route('/accounts', methods=['GET'])
def get_accounts():
    """Get all approved accounts for sale"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 12, type=int)
        
        # Filters
        min_level = request.args.get('min_level', type=int)
        max_level = request.args.get('max_level', type=int)
        min_price = request.args.get('min_price', type=float)
        max_price = request.args.get('max_price', type=float)
        search = request.args.get('search', '')
        
        query = Account.query.filter_by(status='approved', is_sold=False)
        
        # Apply filters
        if min_level:
            query = query.filter(Account.level >= min_level)
        if max_level:
            query = query.filter(Account.level <= max_level)
        if min_price:
            query = query.filter(Account.price >= min_price)
        if max_price:
            query = query.filter(Account.price <= max_price)
        if search:
            query = query.filter(Account.title.contains(search))
        
        # Order by creation date (newest first)
        query = query.order_by(Account.created_at.desc())
        
        # Paginate
        accounts = query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        return jsonify({
            'success': True,
            'accounts': [account.to_dict() for account in accounts.items],
            'total': accounts.total,
            'pages': accounts.pages,
            'current_page': page
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@account_bp.route('/accounts/<int:account_id>', methods=['GET'])
def get_account(account_id):
    """Get account details and increment views"""
    try:
        account = Account.query.get_or_404(account_id)
        
        # Increment views
        account.views += 1
        db.session.commit()
        
        return jsonify({
            'success': True,
            'account': account.to_dict()
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@account_bp.route('/accounts', methods=['POST'])
def create_account():
    """Create a new account for sale"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['title', 'level', 'price', 'seller_id', 'seller_name']
        for field in required_fields:
            if field not in data:
                return jsonify({'success': False, 'error': f'Missing field: {field}'}), 400
        
        # Create new account
        account = Account(
            title=data['title'],
            description=data.get('description', ''),
            level=data['level'],
            price=data['price'],
            game_type=data.get('game_type', 'PES Mobile'),
            username=data.get('username', ''),
            password=data.get('password', ''),
            email=data.get('email', ''),
            features=json.dumps(data.get('features', [])),
            seller_id=data['seller_id'],
            seller_name=data['seller_name']
        )
        
        db.session.add(account)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Account created successfully and is pending approval',
            'account_id': account.id
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@account_bp.route('/accounts/<int:account_id>/purchase', methods=['POST'])
def purchase_account(account_id):
    """Purchase an account"""
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        
        if not user_id:
            return jsonify({'success': False, 'error': 'User ID is required'}), 400
        
        # Get account and user
        account = Account.query.get_or_404(account_id)
        user = User.query.get_or_404(user_id)
        
        # Check if account is available
        if account.is_sold or account.status != 'approved':
            return jsonify({'success': False, 'error': 'Account is not available for purchase'}), 400
        
        # Check if user has enough balance
        if user.balance < account.price:
            return jsonify({'success': False, 'error': 'Insufficient balance'}), 400
        
        # Process purchase
        user.deduct_balance(account.price)
        account.is_sold = True
        account.buyer_id = user_id
        account.sold_at = db.datetime.utcnow()
        
        # Create transaction record
        transaction = Transaction(
            user_id=user_id,
            type='purchase',
            amount=-account.price,
            description=f'Purchased account: {account.title}',
            account_id=account_id
        )
        
        # Add balance to seller (minus commission)
        seller = User.query.get(account.seller_id)
        commission_rate = 0.1  # 10% commission
        seller_amount = account.price * (1 - commission_rate)
        seller.add_balance(seller_amount)
        
        # Create seller transaction
        seller_transaction = Transaction(
            user_id=account.seller_id,
            type='sale',
            amount=seller_amount,
            description=f'Sold account: {account.title}',
            account_id=account_id
        )
        
        db.session.add(transaction)
        db.session.add(seller_transaction)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Account purchased successfully',
            'account_details': {
                'username': account.username,
                'password': account.password,
                'email': account.email
            }
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@account_bp.route('/accounts/<int:account_id>/approve', methods=['POST'])
def approve_account(account_id):
    """Approve an account (Admin only)"""
    try:
        account = Account.query.get_or_404(account_id)
        account.status = 'approved'
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Account approved successfully'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@account_bp.route('/accounts/<int:account_id>/reject', methods=['POST'])
def reject_account(account_id):
    """Reject an account (Admin only)"""
    try:
        data = request.get_json()
        reason = data.get('reason', 'No reason provided')
        
        account = Account.query.get_or_404(account_id)
        account.status = 'rejected'
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Account rejected successfully'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@account_bp.route('/accounts/featured', methods=['GET'])
def get_featured_accounts():
    """Get featured accounts for homepage"""
    try:
        accounts = Account.query.filter_by(
            status='approved', 
            is_sold=False
        ).order_by(
            Account.views.desc(), 
            Account.rating.desc()
        ).limit(4).all()
        
        return jsonify({
            'success': True,
            'accounts': [account.to_dict() for account in accounts]
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

