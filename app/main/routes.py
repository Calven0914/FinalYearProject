from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app.main import main
from app import db
from app.models import Video
from config import Config
import os
import cv2
from PIL import Image
import io
import base64

def generate_thumbnail(video_path):
    """Generate thumbnail from first frame of video"""
    try:
        cap = cv2.VideoCapture(video_path)
        ret, frame = cap.read()
        cap.release()
        
        if ret:
            # Resize frame
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame)
            img.thumbnail((200, 150))
            
            # Convert to base64
            buffered = io.BytesIO()
            img.save(buffered, format="JPEG")
            img_str = base64.b64encode(buffered.getvalue()).decode()
            
            return f"data:image/jpeg;base64,{img_str}"
    except:
        pass
    
    return None

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

@main.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('auth.login'))

@main.route('/dashboard')
@login_required
def dashboard():
    # Get all videos for current user
    videos = Video.query.filter_by(user_id=current_user.id).order_by(Video.upload_date.desc()).all()
    
    # Generate thumbnails
    video_thumbnails = {}
    for video in videos:
        video_path = os.path.join(Config.UPLOAD_FOLDER, video.filename)
        if os.path.exists(video_path):
            thumbnail = generate_thumbnail(video_path)
            video_thumbnails[video.id] = thumbnail
    
    return render_template('dashboard.html', videos=videos, thumbnails=video_thumbnails)

@main.route('/help')
def help_page():
    return render_template('help.html')

@main.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    if request.method == 'POST':
        # Check if file is in request
        if 'video' not in request.files:
            flash('No file selected.', 'danger')
            return redirect(request.url)
        
        file = request.files['video']
        
        if file.filename == '':
            flash('No file selected.', 'danger')
            return redirect(request.url)
        
        if file and allowed_file(file.filename):
            try:
                # Secure the filename
                filename = secure_filename(file.filename)
                
                # Create unique filename with user ID
                unique_filename = f"{current_user.id}_{filename}"
                
                # Ensure upload folder exists
                if not os.path.exists(Config.UPLOAD_FOLDER):
                    os.makedirs(Config.UPLOAD_FOLDER)
                
                # Save file
                filepath = os.path.join(Config.UPLOAD_FOLDER, unique_filename)
                file.save(filepath)
                
                # Validate video file can be opened
                import cv2
                cap = cv2.VideoCapture(filepath)
                if not cap.isOpened():
                    os.remove(filepath)  # Delete invalid file
                    flash('Invalid video file. The file may be corrupted or in an unsupported format.', 'danger')
                    return redirect(request.url)
                cap.release()
                
                # Save to database
                new_video = Video(
                    user_id=current_user.id,
                    filename=unique_filename,
                    original_filename=file.filename,
                    status='pending'
                )
                db.session.add(new_video)
                db.session.commit()
                
                flash('Video uploaded successfully!', 'success')
                return redirect(url_for('main.dashboard'))
                
            except Exception as e:
                print(f"Upload error: {str(e)}")
                # Clean up file if exists
                if os.path.exists(filepath):
                    os.remove(filepath)
                flash(f'Error uploading video: {str(e)}', 'danger')
                return redirect(request.url)
        else:
            flash('Invalid file type. Only MP4, AVI, MOV allowed.', 'danger')
            return redirect(request.url)
    
    return render_template('upload.html')