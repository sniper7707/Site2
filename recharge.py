from flask import Blueprint, request, jsonify
from src.models.user import db, User
from src.models.account import RechargeRequest, Transaction
from datetime import datetime

recharge_bp = Blueprint('recharge', __name__)

@recharge_bp.route('/recharge/request', methods=['POST'])
def create_recharge_request():
    """Create a new recharge request"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['user_id', 'payment_method', 'phone_number', 'amount']
        for field in required_fields:
            if field not in data:
                return jsonify({'success': False, 'error': f'Missing field: {field}'}), 400
        
        # Validate payment method
        valid_methods = ['vodafone_cash', 'orange_cash']
        if data['payment_method'] not in valid_methods:
            return jsonify({'success': False, 'error': 'Invalid payment method'}), 400
        
        # Validate amount
        if data['amount'] <= 0:
            return jsonify({'success': False, 'error': 'Amount must be greater than 0'}), 400
        
        # Check if user exists
        user = User.query.get(data['user_id'])
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404
        
        # Create recharge request
        recharge_request = RechargeRequest(
            user_id=data['user_id'],
            payment_method=data['payment_method'],
            phone_number=data['phone_number'],
            amount=data['amount'],
            transaction_id=data.get('transaction_id', '')
        )
        
        db.session.add(recharge_request)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Recharge request submitted successfully. It will be processed within 24 hours.',
            'request_id': recharge_request.id
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@recharge_bp.route('/recharge/requests', methods=['GET'])
def get_recharge_requests():
    """Get recharge requests (Admin only)"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        status = request.args.get('status', '')
        
        query = RechargeRequest.query
        
        if status:
            query = query.filter_by(status=status)
        
        # Order by creation date (newest first)
        query = query.order_by(RechargeRequest.created_at.desc())
        
        # Paginate
        requests = query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        return jsonify({
            'success': True,
            'requests': [req.to_dict() for req in requests.items],
            'total': requests.total,
            'pages': requests.pages,
            'current_page': page
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@recharge_bp.route('/recharge/requests/<int:request_id>/approve', methods=['POST'])
def approve_recharge_request(request_id):
    """Approve a recharge request (Admin only)"""
    try:
        data = request.get_json()
        admin_notes = data.get('admin_notes', '')
        
        # Get recharge request
        recharge_request = RechargeRequest.query.get_or_404(request_id)
        
        if recharge_request.status != 'pending':
            return jsonify({'success': False, 'error': 'Request has already been processed'}), 400
        
        # Get user
        user = User.query.get(recharge_request.user_id)
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404
        
        # Update request status
        recharge_request.status = 'approved'
        recharge_request.admin_notes = admin_notes
        recharge_request.processed_at = datetime.utcnow()
        
        # Add balance to user
        user.add_balance(recharge_request.amount)
        
        # Create transaction record
        transaction = Transaction(
            user_id=user.id,
            type='recharge',
            amount=recharge_request.amount,
            description=f'Balance recharge via {recharge_request.payment_method}',
            recharge_request_id=request_id
        )
        
        db.session.add(transaction)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Recharge request approved and balance added to user account'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@recharge_bp.route('/recharge/requests/<int:request_id>/reject', methods=['POST'])
def reject_recharge_request(request_id):
    """Reject a recharge request (Admin only)"""
    try:
        data = request.get_json()
        admin_notes = data.get('admin_notes', 'No reason provided')
        
        # Get recharge request
        recharge_request = RechargeRequest.query.get_or_404(request_id)
        
        if recharge_request.status != 'pending':
            return jsonify({'success': False, 'error': 'Request has already been processed'}), 400
        
        # Update request status
        recharge_request.status = 'rejected'
        recharge_request.admin_notes = admin_notes
        recharge_request.processed_at = datetime.utcnow()
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Recharge request rejected'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@recharge_bp.route('/recharge/user/<int:user_id>/requests', methods=['GET'])
def get_user_recharge_requests(user_id):
    """Get recharge requests for a specific user"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        # Check if user exists
        user = User.query.get_or_404(user_id)
        
        # Get user's recharge requests
        requests = RechargeRequest.query.filter_by(
            user_id=user_id
        ).order_by(
            RechargeRequest.created_at.desc()
        ).paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        return jsonify({
            'success': True,
            'requests': [req.to_dict() for req in requests.items],
            'total': requests.total,
            'pages': requests.pages,
            'current_page': page
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@recharge_bp.route('/recharge/stats', methods=['GET'])
def get_recharge_stats():
    """Get recharge statistics (Admin only)"""
    try:
        # Count requests by status
        pending_count = RechargeRequest.query.filter_by(status='pending').count()
        approved_count = RechargeRequest.query.filter_by(status='approved').count()
        rejected_count = RechargeRequest.query.filter_by(status='rejected').count()
        
        # Calculate total amounts
        total_approved = db.session.query(
            db.func.sum(RechargeRequest.amount)
        ).filter_by(status='approved').scalar() or 0
        
        total_pending = db.session.query(
            db.func.sum(RechargeRequest.amount)
        ).filter_by(status='pending').scalar() or 0
        
        return jsonify({
            'success': True,
            'stats': {
                'pending_requests': pending_count,
                'approved_requests': approved_count,
                'rejected_requests': rejected_count,
                'total_approved_amount': total_approved,
                'total_pending_amount': total_pending
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

