"""
Database models for the Image Generation App
"""

from flask_login import UserMixin
from datetime import datetime


def init_models(db):
    """Initialize models with the db instance"""
    
    class User(UserMixin, db.Model):
        """User model for authentication"""
        __tablename__ = 'users'
        
        id = db.Column(db.Integer, primary_key=True)
        username = db.Column(db.String(80), unique=True, nullable=False, index=True)
        email = db.Column(db.String(120), unique=True, nullable=False, index=True)
        password_hash = db.Column(db.String(255), nullable=False)
        created_at = db.Column(db.DateTime, default=datetime.utcnow)
        
        # Relationship with generated images
        images = db.relationship('GeneratedImage', backref='user', lazy=True, cascade='all, delete-orphan')
        
        def __repr__(self):
            return f'<User {self.username}>'


    class GeneratedImage(db.Model):
        """Model for storing generated images"""
        __tablename__ = 'generated_images'
        
        id = db.Column(db.Integer, primary_key=True)
        user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
        prompt = db.Column(db.Text, nullable=False)
        revised_prompt = db.Column(db.Text, nullable=True)
        image_url = db.Column(db.String(500), nullable=False)
        preset = db.Column(db.String(50), nullable=True)
        size = db.Column(db.String(20), default='1024x1024')
        quality = db.Column(db.String(20), default='standard')
        created_at = db.Column(db.DateTime, default=datetime.utcnow)
        
        def __repr__(self):
            return f'<GeneratedImage {self.id} by User {self.user_id}>'
    
    return User, GeneratedImage
