from flask import render_template, redirect, url_for, flash, jsonify, send_file, make_response
from flask_login import login_required, current_user
from app.analytics import analytics
from app import db
from app.models import Video, Analytics
from app.video_processor import VideoProcessor
from config import Config
import os
import json
import traceback
import csv
import io

@analytics.route('/process/<int:video_id>')
@login_required
def process_video(video_id):
    video = Video.query.get_or_404(video_id)
    
    # Check if video belongs to current user
    if video.user_id != current_user.id:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    # Check if already processed
    if video.status == 'completed':
        flash('Video already processed.', 'info')
        return redirect(url_for('analytics.view_results', video_id=video_id))
    
    # Update status to processing
    video.status = 'processing'
    db.session.commit()
    
    try:
        # Get video file path
        video_path = os.path.join(Config.UPLOAD_FOLDER, video.filename)
        
        # Process video
        processor = VideoProcessor(video_path)
        analytics_result = processor.process_video()

        # DEBUG: Print what we got
        print("=" * 50)
        print("DEBUG: analytics_result =", analytics_result)
        print("DEBUG: zone_occupation =", analytics_result.get('zone_occupation'))
        print("DEBUG: type =", type(analytics_result.get('zone_occupation')))
        print("=" * 50)
        
        # Update video duration
        video.duration = processor.duration
        
        # Save analytics to database
        new_analytics = Analytics(
            video_id=video.id,
            total_customers=analytics_result.get('total_customers', 0),
            peak_hours=analytics_result.get('peak_hours', 'N/A'),
            avg_dwell_time=analytics_result.get('avg_dwell_time', 0.0),
            heatmap_data=analytics_result.get('heatmap_data', '[]'),
            daily_distribution=analytics_result.get('daily_distribution', '{}'),
            zone_occupation=analytics_result.get('zone_occupation', '{}')
        )
        
        db.session.add(new_analytics)
        
        # Update video status to completed
        video.status = 'completed'
        db.session.commit()
        
        flash('Video processed successfully!', 'success')
        return redirect(url_for('analytics.view_results', video_id=video_id))
        
    except Exception as e:
            
        print("FULL ERROR TRACEBACK:")
        print(traceback.format_exc())  # This will show the complete error
        
        db.session.rollback()
        video.status = 'failed'
        db.session.commit()
        flash(f'Error processing video: {str(e)}', 'danger')
        return redirect(url_for('main.dashboard'))

        print(f"Error processing video: {str(e)}")
        video.status = 'failed'
        db.session.commit()
        flash(f'Error processing video: {str(e)}', 'danger')
        return redirect(url_for('main.dashboard'))

@analytics.route('/results/<int:video_id>')
@login_required
def view_results(video_id):
    video = Video.query.get_or_404(video_id)
    
    # Check if video belongs to current user
    if video.user_id != current_user.id:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    # Check if processing is complete
    if video.status != 'completed':
        flash('Video processing not complete yet.', 'warning')
        return redirect(url_for('main.dashboard'))
    
    # Get analytics data
    analytics_data = Analytics.query.filter_by(video_id=video_id).first()
    
    if not analytics_data:
        flash('No analytics data found.', 'warning')
        return redirect(url_for('main.dashboard'))
    
    return render_template('results.html', video=video, analytics=analytics_data)

@analytics.route('/delete/<int:video_id>', methods=['POST'])
@login_required
def delete_video(video_id):
    video = Video.query.get_or_404(video_id)
    
    # Check if video belongs to current user
    if video.user_id != current_user.id:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    # Delete associated analytics
    Analytics.query.filter_by(video_id=video_id).delete()
    
    # Delete video file
    try:
        video_path = os.path.join(Config.UPLOAD_FOLDER, video.filename)
        if os.path.exists(video_path):
            os.remove(video_path)
    except Exception as e:
        print(f"Error deleting video file: {str(e)}")
    
    # Delete video record
    db.session.delete(video)
    db.session.commit()
    
    flash('Video deleted successfully.', 'success')
    return redirect(url_for('main.dashboard'))

@analytics.route('/export_csv/<int:video_id>')
@login_required
def export_csv(video_id):
    from flask import make_response
    import csv
    import io
    
    video = Video.query.get_or_404(video_id)
    
    # Check if video belongs to current user
    if video.user_id != current_user.id:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    # Get analytics data
    analytics_data = Analytics.query.filter_by(video_id=video_id).first()
    
    if not analytics_data:
        flash('No analytics data found.', 'warning')
        return redirect(url_for('main.dashboard'))
    
    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write headers and basic info
    writer.writerow(['Metric', 'Value'])
    writer.writerow(['Video Name', video.original_filename])
    writer.writerow(['Total Customers', analytics_data.total_customers or 0])
    writer.writerow(['Average Dwell Time (min)', round(analytics_data.avg_dwell_time, 2) if analytics_data.avg_dwell_time else 0])
    writer.writerow(['Peak Hours', analytics_data.peak_hours or 'N/A'])
    writer.writerow([])
    
    # Zone occupation data
    writer.writerow(['Zone Occupation Analysis'])
    writer.writerow(['Zone', 'Occupation Time (minutes)'])
    
    zone_success = False
    if analytics_data.zone_occupation:
        try:
            # Ensure it's a string, strip any whitespace
            zone_str = str(analytics_data.zone_occupation).strip()
            zone_data = json.loads(zone_str)
            
            if zone_data and len(zone_data) > 0:
                for zone in ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I']:
                    time_val = zone_data.get(zone, 0)
                    writer.writerow([f'Zone {zone}', f'{time_val:.2f}'])
                zone_success = True
        except Exception as e:
            print(f"Zone occupation error: {e}")
            print(f"Zone data type: {type(analytics_data.zone_occupation)}")
            print(f"Zone data content: {repr(analytics_data.zone_occupation)}")
    
    if not zone_success:
        writer.writerow(['No zone data available', 'N/A'])
    
    writer.writerow([])
    
    # Daily distribution
    writer.writerow(['Daily Activity Distribution'])
    writer.writerow(['Time Period', 'Customer Count'])
    
    daily_success = False
    if analytics_data.daily_distribution:
        try:
            # Ensure it's a string, strip any whitespace
            daily_str = str(analytics_data.daily_distribution).strip()
            daily_data = json.loads(daily_str)
            
            if daily_data and len(daily_data) > 0:
                for time_period, count in sorted(daily_data.items()):
                    writer.writerow([time_period, count])
                daily_success = True
        except Exception as e:
            print(f"Daily distribution error: {e}")
            print(f"Daily data type: {type(analytics_data.daily_distribution)}")
            print(f"Daily data content: {repr(analytics_data.daily_distribution)}")
    
    if not daily_success:
        writer.writerow(['No activity data available', 'N/A'])
    
    # Create response
    output.seek(0)
    response = make_response(output.getvalue())
    response.headers['Content-Disposition'] = f'attachment; filename=cafe_analytics_{video.id}.csv'
    response.headers['Content-Type'] = 'text/csv; charset=utf-8'
    
    return response

@analytics.route('/download_report/<int:video_id>')
@login_required
def download_report(video_id):
    from flask import send_file
    from app.report_generator import ReportGenerator
    import tempfile
    
    video = Video.query.get_or_404(video_id)
    
    # Check if video belongs to current user
    if video.user_id != current_user.id:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    # Get analytics data
    analytics_data = Analytics.query.filter_by(video_id=video_id).first()
    
    if not analytics_data:
        flash('No analytics data found.', 'warning')
        return redirect(url_for('main.dashboard'))
    
    try:
        # Create temporary file for PDF
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
        
        # Generate report
        generator = ReportGenerator(video, analytics_data, temp_file.name)
        pdf_path = generator.generate()
        
        # Send file to user
        return send_file(
            pdf_path,
            as_attachment=True,
            download_name=f"cafe_analytics_report_{video.id}.pdf",
            mimetype='application/pdf'
        )
    except Exception as e:
        print(f"Error generating report: {str(e)}")
        flash(f'Error generating report: {str(e)}', 'danger')
        return redirect(url_for('analytics.view_results', video_id=video_id))


    