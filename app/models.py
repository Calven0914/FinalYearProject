from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship with videos
    videos = db.relationship('Video', backref='owner', lazy=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Video(db.Model):
    __tablename__ = 'videos'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    duration = db.Column(db.Float)  # in seconds
    status = db.Column(db.String(20), default='pending')  # pending, processing, completed, failed
    
    # Relationship with analytics
    analytics = db.relationship('Analytics', backref='video', lazy=True, uselist=False)

class Analytics(db.Model):
    __tablename__ = 'analytics'
    
    id = db.Column(db.Integer, primary_key=True)
    video_id = db.Column(db.Integer, db.ForeignKey('videos.id'), nullable=False)
    total_customers = db.Column(db.Integer)
    peak_hours = db.Column(db.String(255))  # JSON string of peak hours
    avg_dwell_time = db.Column(db.Float)  # in minutes
    heatmap_data = db.Column(db.Text)  # JSON string of heatmap data
    daily_distribution = db.Column(db.Text)  # JSON string of hourly distribution
    zone_occupation = db.Column(db.Text)  # NEW: JSON string of zone occupation times
    created_at = db.Column(db.DateTime, default=datetime.utcnow)