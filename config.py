#database, app configuration

import os

class Config:
    # Secret key for session management
    SECRET_KEY = '*******'
    
    # Database configuration
    SQLALCHEMY_DATABASE_URI ='******/cafe_analysis'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Upload folder configuration
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
    MAX_CONTENT_LENGTH = 500 * 1024 * 1024  # 500MB max file size
    ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov'}