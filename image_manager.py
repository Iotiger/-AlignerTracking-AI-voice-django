"""
Image Management Module
Handles image capture, storage, and management for the Smart Garden Protector.
"""

import cv2
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple
import numpy as np
import json
import shutil

class ImageManager:
    """Manages image capture, storage, and cleanup."""
    
    def __init__(self, config):
        """Initialize the image manager."""
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.capture_count = 0
        
    def initialize(self):
        """Initialize the image manager."""
        try:
            # Create necessary directories
            self._create_directories()
            self.logger.info("Image manager initialized successfully")
        except Exception as e:
            self.logger.error(f"Error initializing image manager: {e}")
            raise
    
    def _create_directories(self):
        """Create necessary directories for image storage."""
        directories = [
            self.config.IMAGES_DIR,
            self.config.IMAGES_DIR / "detections",
            self.config.IMAGES_DIR / "spray_events",
            self.config.IMAGES_DIR / "calibration",
            self.config.IMAGES_DIR / "archive"
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
    
    def capture_and_save_images(self, frame: np.ndarray, timestamp: datetime, 
                               pest_count: int, confidence: float) -> List[str]:
        """
        Capture and save images for a detection event.
        
        Args:
            frame: Original frame from camera
            timestamp: Detection timestamp
            pest_count: Number of pests detected
            confidence: Detection confidence
            
        Returns:
            List of saved image file paths
        """
        try:
            # Create event directory
            event_dir = self._create_event_directory("detection", timestamp)
            
            saved_paths = []
            
            # Save original frame
            original_path = event_dir / "original.jpg"
            cv2.imwrite(str(original_path), frame, 
                       [cv2.IMWRITE_JPEG_QUALITY, self.config.IMAGE_COMPRESSION_QUALITY])
            saved_paths.append(str(original_path))
            
            # Create annotated frame if not already provided
            annotated_frame = self._annotate_frame(frame, pest_count, confidence, timestamp)
            annotated_path = event_dir / "annotated.jpg"
            cv2.imwrite(str(annotated_path), annotated_frame,
                       [cv2.IMWRITE_JPEG_QUALITY, self.config.IMAGE_COMPRESSION_QUALITY])
            saved_paths.append(str(annotated_path))
            
            # Save metadata
            metadata = {
                'timestamp': timestamp.isoformat(),
                'pest_count': pest_count,
                'confidence': confidence,
                'event_type': 'detection',
                'images_saved': len(saved_paths)
            }
            
            metadata_path = event_dir / "metadata.json"
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            self.logger.info(f"Saved {len(saved_paths)} images for detection event")
            return saved_paths
            
        except Exception as e:
            self.logger.error(f"Error capturing and saving images: {e}")
            return []
    
    def capture_spray_event_images(self, frame: np.ndarray, timestamp: datetime) -> List[str]:
        """
        Capture and save images for a spray event.
        
        Args:
            frame: Frame captured during spray event
            timestamp: Spray timestamp
            
        Returns:
            List of saved image file paths
        """
        try:
            # Create event directory
            event_dir = self._create_event_directory("spray", timestamp)
            
            saved_paths = []
            
            # Save spray event frame
            spray_path = event_dir / "spray_event.jpg"
            cv2.imwrite(str(spray_path), frame,
                       [cv2.IMWRITE_JPEG_QUALITY, self.config.IMAGE_COMPRESSION_QUALITY])
            saved_paths.append(str(spray_path))
            
            # Save metadata
            metadata = {
                'timestamp': timestamp.isoformat(),
                'event_type': 'spray',
                'spray_duration': self.config.SPRAY_DURATION,
                'images_saved': len(saved_paths)
            }
            
            metadata_path = event_dir / "metadata.json"
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            self.logger.info(f"Saved {len(saved_paths)} images for spray event")
            return saved_paths
            
        except Exception as e:
            self.logger.error(f"Error capturing spray event images: {e}")
            return []
    
    def _create_event_directory(self, event_type: str, timestamp: datetime) -> Path:
        """Create directory for an event."""
        date_str = timestamp.strftime("%Y-%m-%d")
        time_str = timestamp.strftime("%H-%M-%S")
        
        if event_type == "detection":
            base_dir = self.config.IMAGES_DIR / "detections"
        elif event_type == "spray":
            base_dir = self.config.IMAGES_DIR / "spray_events"
        else:
            base_dir = self.config.IMAGES_DIR / "misc"
        
        event_dir = base_dir / date_str / f"{event_type}_{time_str}"
        event_dir.mkdir(parents=True, exist_ok=True)
        
        return event_dir
    
    def _annotate_frame(self, frame: np.ndarray, pest_count: int, 
                       confidence: float, timestamp: datetime) -> np.ndarray:
        """Add annotations to frame."""
        annotated = frame.copy()
        
        # Add timestamp
        timestamp_str = timestamp.strftime("%Y-%m-%d %H:%M:%S")
        cv2.putText(annotated, timestamp_str, (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        # Add pest count
        pest_text = f"Pests: {pest_count}"
        cv2.putText(annotated, pest_text, (10, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Add confidence
        conf_text = f"Confidence: {confidence:.2f}"
        cv2.putText(annotated, conf_text, (10, 90), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Add border
        cv2.rectangle(annotated, (0, 0), (annotated.shape[1]-1, annotated.shape[0]-1), 
                     (0, 255, 0), 3)
        
        return annotated
    
    def get_recent_images(self, event_type: str = "detection", limit: int = 10) -> List[dict]:
        """Get recent images with metadata."""
        try:
            if event_type == "detection":
                base_dir = self.config.IMAGES_DIR / "detections"
            elif event_type == "spray":
                base_dir = self.config.IMAGES_DIR / "spray_events"
            else:
                base_dir = self.config.IMAGES_DIR / "misc"
            
            if not base_dir.exists():
                return []
            
            images = []
            
            # Get all event directories, sorted by date
            for date_dir in sorted(base_dir.iterdir(), reverse=True):
                if not date_dir.is_dir():
                    continue
                
                for event_dir in sorted(date_dir.iterdir(), reverse=True):
                    if not event_dir.is_dir():
                        continue
                    
                    # Load metadata
                    metadata_path = event_dir / "metadata.json"
                    if metadata_path.exists():
                        with open(metadata_path, 'r') as f:
                            metadata = json.load(f)
                        
                        # Find images in this event
                        for img_file in event_dir.glob("*.jpg"):
                            images.append({
                                'path': str(img_file.relative_to(self.config.IMAGES_DIR)),
                                'filename': img_file.name,
                                'timestamp': metadata.get('timestamp'),
                                'event_type': metadata.get('event_type'),
                                'pest_count': metadata.get('pest_count', 0),
                                'confidence': metadata.get('confidence', 0.0)
                            })
                    
                    if len(images) >= limit:
                        break
                
                if len(images) >= limit:
                    break
            
            return images[:limit]
            
        except Exception as e:
            self.logger.error(f"Error getting recent images: {e}")
            return []
    
    def cleanup_old_images(self):
        """Clean up old images based on storage policy."""
        try:
            current_time = datetime.now()
            cutoff_date = current_time - timedelta(days=self.config.MAX_STORAGE_DAYS)
            
            # Clean up detection images
            self._cleanup_directory(self.config.IMAGES_DIR / "detections", cutoff_date)
            
            # Clean up spray event images
            self._cleanup_directory(self.config.IMAGES_DIR / "spray_events", cutoff_date)
            
            # Check storage size
            self._enforce_storage_limits()
            
            self.logger.info("Image cleanup completed")
            
        except Exception as e:
            self.logger.error(f"Error during image cleanup: {e}")
    
    def _cleanup_directory(self, directory: Path, cutoff_date: datetime):
        """Clean up old files in a directory."""
        if not directory.exists():
            return
        
        for date_dir in directory.iterdir():
            if not date_dir.is_dir():
                continue
            
            try:
                # Parse date from directory name
                dir_date = datetime.strptime(date_dir.name, "%Y-%m-%d")
                
                if dir_date < cutoff_date:
                    self.logger.info(f"Removing old directory: {date_dir}")
                    shutil.rmtree(date_dir)
                    
            except ValueError:
                # Skip directories that don't match date format
                continue
    
    def _enforce_storage_limits(self):
        """Enforce storage size limits."""
        try:
            # Calculate current storage usage
            total_size = 0
            for file_path in self.config.IMAGES_DIR.rglob('*'):
                if file_path.is_file():
                    total_size += file_path.stat().st_size
            
            max_size_bytes = self.config.MAX_STORAGE_SIZE_GB * 1024 * 1024 * 1024
            
            if total_size > max_size_bytes:
                self.logger.warning(f"Storage limit exceeded: {total_size / (1024**3):.2f}GB")
                # Remove oldest files until under limit
                self._remove_oldest_files()
                
        except Exception as e:
            self.logger.error(f"Error enforcing storage limits: {e}")
    
    def _remove_oldest_files(self):
        """Remove oldest files to free up space."""
        try:
            # Get all files with their modification times
            files_with_time = []
            for file_path in self.config.IMAGES_DIR.rglob('*'):
                if file_path.is_file():
                    files_with_time.append((file_path, file_path.stat().st_mtime))
            
            # Sort by modification time (oldest first)
            files_with_time.sort(key=lambda x: x[1])
            
            # Remove oldest files
            for file_path, _ in files_with_time:
                try:
                    file_path.unlink()
                    self.logger.info(f"Removed old file: {file_path}")
                except Exception as e:
                    self.logger.warning(f"Could not remove file {file_path}: {e}")
                    
        except Exception as e:
            self.logger.error(f"Error removing oldest files: {e}")
    
    def get_storage_stats(self) -> dict:
        """Get storage statistics."""
        try:
            total_files = 0
            total_size = 0
            detection_files = 0
            spray_files = 0
            
            for file_path in self.config.IMAGES_DIR.rglob('*'):
                if file_path.is_file():
                    total_files += 1
                    total_size += file_path.stat().st_size
                    
                    if 'detections' in str(file_path):
                        detection_files += 1
                    elif 'spray_events' in str(file_path):
                        spray_files += 1
            
            return {
                'total_files': total_files,
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'detection_files': detection_files,
                'spray_files': spray_files,
                'max_storage_days': self.config.MAX_STORAGE_DAYS,
                'max_storage_gb': self.config.MAX_STORAGE_SIZE_GB
            }
            
        except Exception as e:
            self.logger.error(f"Error getting storage stats: {e}")
            return {}
    
    def test_image_capture(self) -> bool:
        """Test image capture functionality."""
        try:
            self.logger.info("Testing image capture...")
            
            # Create a test frame
            test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
            test_frame[:] = (100, 150, 200)  # Blue background
            
            # Add some test content
            cv2.putText(test_frame, "Test Image", (200, 240), 
                       cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 3)
            
            # Test saving
            timestamp = datetime.now()
            saved_paths = self.capture_and_save_images(test_frame, timestamp, 1, 0.85)
            
            if saved_paths:
                self.logger.info("Image capture test successful")
                return True
            else:
                self.logger.error("Image capture test failed")
                return False
                
        except Exception as e:
            self.logger.error(f"Error in image capture test: {e}")
            return False







































