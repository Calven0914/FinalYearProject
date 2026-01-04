import cv2
import numpy as np
from ultralytics import YOLO
import json
from datetime import datetime, timedelta
from collections import defaultdict
import os

class VideoProcessor:
    def __init__(self, video_path):
        self.video_path = video_path
        self.model = YOLO('yolov8n.pt')  # Load YOLOv8 nano model (lightweight)
        self.cap = cv2.VideoCapture(video_path)
        self.fps = int(self.cap.get(cv2.CAP_PROP_FPS))
        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.duration = self.total_frames / self.fps if self.fps > 0 else 0
        
        # Analytics data
        self.customer_tracks = {}
        self.time_period_ids = {}
        ##self.hourly_counts = defaultdict(int)
        self.heatmap_data = []
        
    def process_video(self):
        """Main processing function"""
        frame_count = 0
        process_every_n_frames = 5  # Process every 5th frame for speed
        
        print(f"Processing video: {self.video_path}")
        print(f"Total frames: {self.total_frames}, FPS: {self.fps}, Duration: {self.duration:.2f}s")
        
        while self.cap.isOpened():
            ret, frame = self.cap.read()
            if not ret:
                break
            
            frame_count += 1
            
            # Skip frames for faster processing
            if frame_count % process_every_n_frames != 0:
                continue
            
            #Detect persons in frame
            results = self.model.track(
                frame, 
                persist=True, 
                classes=[0],
                tracker="bytetrack.yaml",  # Use ByteTrack algorithm
                conf=0.5,  # Lower confidence threshold (was ~0.25)
                iou=0.5   # Lower IoU for more persistent tracking (was ~0.5)
            )

            
            
            if results[0].boxes is not None and len(results[0].boxes) > 0:
                boxes = results[0].boxes
                
                for box in boxes:
                    # Get bounding box coordinates
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    track_id = int(box.id[0]) if box.id is not None else None
                    
                    if track_id is not None:
                        # Calculate center point for heatmap
                        center_x = int((x1 + x2) / 2)
                        center_y = int((y1 + y2) / 2)
                        self.heatmap_data.append([center_x, center_y])
                        
                        # Track customer
                        if track_id not in self.customer_tracks:
                            self.customer_tracks[track_id] = {
                                'first_seen': frame_count,
                                'last_seen': frame_count,
                                'positions': []
                            }
                        
                        self.customer_tracks[track_id]['last_seen'] = frame_count
                        self.customer_tracks[track_id]['positions'].append([center_x, center_y])
                        
                        # Calculate time distribution with smart intervals
                        time_in_seconds = frame_count / self.fps
                        time_label = self._get_time_label(time_in_seconds)
                        #self.hourly_counts[time_label] += 1

                        # Track unique IDs per time period (not every detection)
                        if track_id is not None:
                            if time_label not in self.time_period_ids:
                                self.time_period_ids[time_label] = set()
                            self.time_period_ids[time_label].add(track_id)
            
            # Progress indicator
            if frame_count % 100 == 0:
                progress = (frame_count / self.total_frames) * 100
                print(f"Progress: {progress:.1f}%")
        
        self.cap.release()
        print("Video processing complete!")
        
        return self.calculate_analytics()
    
    def calculate_analytics(self):
        """Calculate final analytics from tracked data"""
        # Consolidate fragmented tracks first
        consolidated_tracks = self._consolidate_tracks()
        total_customers = len(consolidated_tracks)
        
        print(f"Original tracks: {len(self.customer_tracks)}, After consolidation: {total_customers}")
        
        # Calculate average dwell time (in minutes)
        dwell_times = []
        for track in consolidated_tracks.values():
            dwell_frames = track['last_seen'] - track['first_seen']
            dwell_seconds = dwell_frames / self.fps
            dwell_minutes = dwell_seconds / 60
            dwell_times.append(dwell_minutes)
        
        avg_dwell_time = np.mean(dwell_times) if dwell_times else 0
        
        # Find peak hours (top 3)
        #sorted_hours = sorted(self.hourly_counts.items(), key=lambda x: x[1], reverse=True)
        #peak_hours = [hour for hour, count in sorted_hours[:3]]
        #peak_hours_str = ", ".join(peak_hours) if peak_hours else "N/A"
        # Find peak hours (top 3) - use time_period_ids instead
        if self.time_period_ids:
            # Sort by number of unique customers in each period
            sorted_hours = sorted(self.time_period_ids.items(), key=lambda x: len(x[1]), reverse=True)
            peak_hours = [hour for hour, ids in sorted_hours[:3]]
            peak_hours_str = ", ".join(peak_hours) if peak_hours else "N/A"
        else:
            peak_hours_str = "N/A"


        # Calculate zone occupation time
        zone_occupation = self._calculate_zone_occupation()
        zone_occupation_json = json.dumps(zone_occupation)
        
        # Prepare heatmap data (sample for storage)
        heatmap_json = json.dumps(self.heatmap_data[:1000])  # Store first 1000 points
        
        # Prepare daily distribution
        #daily_distribution = dict(sorted(self.hourly_counts.items()))
        #daily_distribution_json = json.dumps(daily_distribution)
        daily_distribution = {
            period: len(ids) for period, ids in self.time_period_ids.items()
        }
        daily_distribution = dict(sorted(daily_distribution.items()))
        daily_distribution_json = json.dumps(daily_distribution)


        analytics_result = {
            'total_customers': total_customers,
            'avg_dwell_time': round(avg_dwell_time, 2),
            'peak_hours': peak_hours_str,
            'heatmap_data': heatmap_json,
            'daily_distribution': daily_distribution_json,
            'zone_occupation': zone_occupation_json
        }
        
        print(f"\nAnalytics Summary:")
        print(f"Total Customers: {total_customers}")
        print(f"Average Dwell Time: {avg_dwell_time:.2f} minutes")
        print(f"Peak Hours: {peak_hours_str}")
        print(f"Zone Occupation: {zone_occupation}")
        
        return analytics_result
    
    def _calculate_zone_occupation(self):
        """Calculate occupation time for each zone (grid-based)"""
        # Define grid zones (3x3 = 9 zones: A-I)
        zones = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I']
        zone_times = {zone: 0 for zone in zones}
        
        # Get video dimensions (approximate)
        if not self.heatmap_data:
            return zone_times
        
        # Find frame dimensions from heatmap data
        xs = [point[0] for point in self.heatmap_data]
        ys = [point[1] for point in self.heatmap_data]
        max_x = max(xs) if xs else 1920
        max_y = max(ys) if ys else 1080
        
        # Calculate zone boundaries (3x3 grid)
        zone_width = max_x / 3
        zone_height = max_y / 3
        
        # Track time spent in each zone by each customer
        for track_id, track_data in self.customer_tracks.items():
            for position in track_data['positions']:
                x, y = position
                
                # Determine which zone this position is in
                col = min(int(x / zone_width), 2)  # 0, 1, or 2
                row = min(int(y / zone_height), 2)  # 0, 1, or 2
                zone_index = row * 3 + col
                zone = zones[zone_index]
                
                # Add time (each position represents frames between detections)
                time_per_position = (1 / self.fps) / 60  # minutes
                zone_times[zone] += time_per_position
        
        # Round to 2 decimal places
        zone_times = {zone: round(time, 2) for zone, time in zone_times.items()}
        
        return zone_times


    def _get_time_label(self, time_in_seconds):
        """""
        Generate time label based on video duration
        - < 10 min: Every 1 minute (0-1min, 1-2min, etc.)
        - 10-60 min: Every 5 minutes
        - 1-6 hours: Every 30 minutes
        - > 6 hours: Every 1 hour
        """""
        duration_minutes = self.duration / 60
        
        if duration_minutes < 10:
            # Show every minute for short videos
            minute = int(time_in_seconds / 60)
            return f"{minute}-{minute+1}min"
        
        elif duration_minutes < 60:
            # Show every 5 minutes for videos under 1 hour
            interval = 5
            minute = int(time_in_seconds / 60)
            bucket = (minute // interval) * interval
            return f"{bucket}-{bucket+interval}min"
        
        elif duration_minutes < 360:  # Less than 6 hours
            # Show every 30 minutes
            interval = 30
            minute = int(time_in_seconds / 60)
            bucket = (minute // interval) * interval
            return f"{bucket}-{bucket+interval}min"
        
        else:
            # Show every hour for long videos
            hour = int(time_in_seconds / 3600)
            return f"{hour}-{hour+1}hr"

    
    def _consolidate_tracks(self):
        "Merge tracks that are likely the same person re-entering frame"
        if not self.customer_tracks:
            return {}
        
        consolidated = {}
        next_id = 1
        used_tracks = set()
        
        # Sort tracks by first appearance
        sorted_tracks = sorted(self.customer_tracks.items(), key=lambda x: x[1]['first_seen'])
        
        for track_id, track_data in sorted_tracks:
            if track_id in used_tracks:
                continue
            
            # Start new consolidated track
            merged_track = {
                'first_seen': track_data['first_seen'],
                'last_seen': track_data['last_seen'],
                'positions': track_data['positions'].copy()
            }
            used_tracks.add(track_id)
            
            # Look for other tracks that might be the same person
            for other_id, other_data in sorted_tracks:
                if other_id in used_tracks:
                    continue
                
                # Check time gap between tracks
                time_gap = other_data['first_seen'] - merged_track['last_seen']
                
                # If gap is small (< 3 seconds), likely same person
                gap_seconds = time_gap / self.fps if self.fps > 0 else 999
                
                if 0 < gap_seconds < 5:  # Within 5 seconds
                    # Merge this track
                    merged_track['last_seen'] = max(merged_track['last_seen'], other_data['last_seen'])
                    merged_track['positions'].extend(other_data['positions'])
                    used_tracks.add(other_id)
            
            consolidated[next_id] = merged_track
            next_id += 1
        
        print(f"Track consolidation: {len(self.customer_tracks)} raw tracks → {len(consolidated)} consolidated tracks")
        return consolidated


    
