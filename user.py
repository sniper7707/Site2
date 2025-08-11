from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    phone_number = db.Column(db.String(15))
    
    # Balance and role
    balance = db.Column(db.Float, default=0.0)
    role = db.Column(db.String(20), default='user')  # user, admin
    
    # Profile information
    full_name = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    # Relationships
    accounts = db.relationship('Account', foreign_keys='Account.seller_id', backref='seller', lazy='dynamic')
    purchases = db.relationship('Account', foreign_keys='Account.buyer_id', backref='buyer', lazy='dynamic')
    recharge_requests = db.relationship('RechargeRequest', backref='user', lazy='dynamic')
    transactions = db.relationship('Transaction', backref='user', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def add_balance(self, amount):
        self.balance += amount
        db.session.commit()

    def deduct_balance(self, amount):
        if self.balance >= amount:
            self.balance -= amount
            db.session.commit()
            return True
        return False

    def __repr__(self):
        return f'<User {self.username}>'

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'phone_number': self.phone_number,
            'balance': self.balance,
            'role': self.role,
            'full_name': self.full_name,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }

