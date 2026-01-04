import cv2
from ultralytics import YOLO
import sys

def demo_live_analysis(video_path):
    """
    Demo script to show live video analysis with tracking visualization
    Press 'q' to quit, 'p' to pause/resume
    """
    
    # Load YOLO model
    print("Loading YOLO model...")
    model = YOLO('yolov8n.pt')
    
    # Open video
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        print(f"Error: Cannot open video {video_path}")
        return
    
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    print(f"Video loaded: {total_frames} frames at {fps} FPS")
    print("Press 'q' to quit, 'p' to pause/resume, 's' to slow down")
    
    frame_count = 0
    paused = False
    delay = int(1000 / fps)  # milliseconds per frame
    tracked_ids = set()
    
    while cap.isOpened():
        if not paused:
            ret, frame = cap.read()
            if not ret:
                print("End of video")
                break
            
            frame_count += 1
            
            # Run YOLO tracking
            results = model.track(
                frame, 
                persist=True, 
                classes=[0],
                tracker="bytetrack.yaml",  # Same as video_processor.py
                conf=0.5,                   # Same as video_processor.py
                iou=0.5,                    # Same as video_processor.py
                verbose=False
            )
            
            # Draw detections
            if results[0].boxes is not None and len(results[0].boxes) > 0:
                boxes = results[0].boxes
                
                for box in boxes:
                    # Get bounding box coordinates
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
                    track_id = int(box.id[0]) if box.id is not None else -1
                    confidence = float(box.conf[0])
                    
                    # Track unique IDs
                    if track_id != -1:
                        tracked_ids.add(track_id)
                    
                    # Draw bounding box
                    color = (0, 255, 0)  # Green
                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                    
                    # Draw track ID and confidence
                    label = f"ID: {track_id} ({confidence:.2f})"
                    cv2.putText(frame, label, (x1, y1 - 10),
                              cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
            
            # Add info overlay
            info_bg = frame.copy()
            cv2.rectangle(info_bg, (10, 10), (400, 120), (0, 0, 0), -1)
            frame = cv2.addWeighted(frame, 0.7, info_bg, 0.3, 0)
            
            cv2.putText(frame, f"Frame: {frame_count}/{total_frames}", (20, 35),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.putText(frame, f"Total Customers Detected: {len(tracked_ids)}", (20, 65),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.putText(frame, f"Current Frame Detections: {len(results[0].boxes) if results[0].boxes is not None else 0}", (20, 95),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # Display frame
            cv2.imshow('Cafe Analytics - Live Detection Demo', frame)
        
        # Handle keyboard input
        key = cv2.waitKey(delay) & 0xFF
        
        if key == ord('q'):
            print("Quitting demo...")
            break
        elif key == ord('p'):
            paused = not paused
            print("Paused" if paused else "Resumed")
        elif key == ord('s'):
            delay = min(delay * 2, 1000)  # Slow down
            print(f"Slowed down (delay: {delay}ms)")
        elif key == ord('f'):
            delay = max(delay // 2, 1)  # Speed up
            print(f"Sped up (delay: {delay}ms)")
    
    cap.release()
    cv2.destroyAllWindows()
    
    print(f"\nAnalysis Complete!")
    print(f"Total unique customers tracked: {len(tracked_ids)}")
    print(f"Total frames processed: {frame_count}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python demo_live_analysis.py <path_to_video>")
        print("\nExample: python demo_live_analysis.py uploads/1_cafe_video.mp4")
    else:
        video_path = sys.argv[1]
        demo_live_analysis(video_path)