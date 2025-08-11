from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from src.models.user import db

class Account(db.Model):
    __tablename__ = 'accounts'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    level = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)
    game_type = db.Column(db.String(50), default='PES Mobile')
    
    # Account details
    username = db.Column(db.String(100))
    password = db.Column(db.String(100))
    email = db.Column(db.String(100))
    
    # Features (stored as JSON string)
    features = db.Column(db.Text)  # JSON string of player names
    
    # Status
    status = db.Column(db.String(20), default='pending')  # pending, approved, sold, rejected
    is_sold = db.Column(db.Boolean, default=False)
    
    # Seller information
    seller_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    seller_name = db.Column(db.String(100), nullable=False)
    
    # Buyer information (when sold)
    buyer_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Ratings and views
    rating = db.Column(db.Float, default=0.0)
    views = db.Column(db.Integer, default=0)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    sold_at = db.Column(db.DateTime)
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'level': self.level,
            'price': self.price,
            'game_type': self.game_type,
            'features': self.features,
            'status': self.status,
            'is_sold': self.is_sold,
            'seller_name': self.seller_name,
            'rating': self.rating,
            'views': self.views,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class RechargeRequest(db.Model):
    __tablename__ = 'recharge_requests'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Payment details
    payment_method = db.Column(db.String(20), nullable=False)  # vodafone_cash, orange_cash
    phone_number = db.Column(db.String(15), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    transaction_id = db.Column(db.String(100))  # Optional
    
    # Status
    status = db.Column(db.String(20), default='pending')  # pending, approved, rejected
    admin_notes = db.Column(db.Text)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    processed_at = db.Column(db.DateTime)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'payment_method': self.payment_method,
            'phone_number': self.phone_number,
            'amount': self.amount,
            'transaction_id': self.transaction_id,
            'status': self.status,
            'admin_notes': self.admin_notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'processed_at': self.processed_at.isoformat() if self.processed_at else None
        }

class Transaction(db.Model):
    __tablename__ = 'transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Transaction details
    type = db.Column(db.String(20), nullable=False)  # purchase, sale, recharge, coin_recharge
    amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(200))
    
    # Related records
    account_id = db.Column(db.Integer, db.ForeignKey('accounts.id'))
    recharge_request_id = db.Column(db.Integer, db.ForeignKey('recharge_requests.id'))
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'type': self.type,
            'amount': self.amount,
            'description': self.description,
            'account_id': self.account_id,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

