"""
Pest Detection Module using Computer Vision
Detects rabbits, squirrels, and other garden pests using YOLO model.
"""

import cv2
import numpy as np
import torch
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import time

class PestDetector:
    """Computer vision-based pest detection using YOLO."""
    
    # Pest classes to detect (COCO dataset classes)
    PEST_CLASSES = {
        0: 'person',  # Sometimes needed to avoid false positives
        15: 'cat',
        16: 'dog',
        17: 'horse',
        18: 'sheep',
        19: 'cow',
        20: 'elephant',
        21: 'bear',
        22: 'zebra',
        23: 'giraffe'
    }
    
    # Focus on small animals that are likely garden pests
    TARGET_PEST_CLASSES = [15, 16]  # cat, dog (as proxies for rabbits/squirrels)
    
    def __init__(self, config):
        """Initialize the pest detector."""
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.model = None
        self.camera = None
        self.last_detection_time = 0
        self.detection_cooldown = 2.0  # seconds
        
    def initialize(self):
        """Initialize the detection system."""
        try:
            # Initialize camera
            self.camera = cv2.VideoCapture(0)
            if not self.camera.isOpened():
                raise RuntimeError("Could not open camera")
            
            # Set camera properties
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, self.config.CAMERA_WIDTH)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self.config.CAMERA_HEIGHT)
            self.camera.set(cv2.CAP_PROP_FPS, self.config.CAMERA_FPS)
            
            # Load YOLO model
            self.load_model()
            
            self.logger.info("Pest detector initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Error initializing pest detector: {e}")
            raise
    
    def load_model(self):
        """Load the YOLO model for pest detection."""
        try:
            # Try to load custom model first
            if self.config.MODEL_PATH.exists():
                self.model = torch.hub.load('ultralytics/yolov5', 'custom', 
                                          path=str(self.config.MODEL_PATH))
                self.logger.info("Loaded custom pest detection model")
            else:
                # Use pre-trained YOLOv5 model
                self.model = torch.hub.load('ultralytics/yolov5', 'yolov5s', pretrained=True)
                self.logger.info("Loaded pre-trained YOLOv5 model")
            
            # Set model to evaluation mode
            self.model.eval()
            
            # Configure model parameters
            self.model.conf = self.config.MODEL_CONFIDENCE_THRESHOLD
            self.model.iou = self.config.MODEL_IOU_THRESHOLD
            
        except Exception as e:
            self.logger.error(f"Error loading model: {e}")
            raise
    
    def detect_pests(self) -> Optional[Dict]:
        """
        Detect pests in the current frame.
        
        Returns:
            Dict containing detection results or None if no pests detected
        """
        try:
            # Check cooldown
            current_time = time.time()
            if current_time - self.last_detection_time < self.detection_cooldown:
                return None
            
            # Capture frame
            ret, frame = self.camera.read()
            if not ret:
                self.logger.warning("Failed to capture frame")
                return None
            
            # Apply camera rotation if needed
            if self.config.CAMERA_ROTATION != 0:
                frame = self.rotate_frame(frame, self.config.CAMERA_ROTATION)
            
            # Run detection
            results = self.model(frame)
            
            # Parse results
            detections = self.parse_detections(results, frame)
            
            if detections['pests_detected']:
                self.last_detection_time = current_time
                detections['frame'] = frame
                return detections
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error in pest detection: {e}")
            return None
    
    def parse_detections(self, results, frame) -> Dict:
        """
        Parse YOLO detection results to identify pests.
        
        Args:
            results: YOLO model results
            frame: Original frame for drawing
            
        Returns:
            Dict containing detection information
        """
        detections = {
            'pests_detected': False,
            'pest_count': 0,
            'confidence': 0.0,
            'pest_locations': [],
            'annotated_frame': frame.copy()
        }
        
        try:
            # Get detection results
            pred = results.pred[0]  # Get predictions for first image
            
            if len(pred) == 0:
                return detections
            
            pest_detections = []
            max_confidence = 0.0
            
            for detection in pred:
                x1, y1, x2, y2, conf, cls = detection
                class_id = int(cls)
                
                # Check if this is a pest class
                if class_id in self.TARGET_PEST_CLASSES:
                    pest_detections.append({
                        'class_id': class_id,
                        'class_name': self.PEST_CLASSES.get(class_id, 'unknown'),
                        'confidence': float(conf),
                        'bbox': [int(x1), int(y1), int(x2), int(y2)],
                        'center': [int((x1 + x2) / 2), int((y1 + y2) / 2)]
                    })
                    
                    max_confidence = max(max_confidence, float(conf))
            
            if pest_detections:
                detections['pests_detected'] = True
                detections['pest_count'] = len(pest_detections)
                detections['confidence'] = max_confidence
                detections['pest_locations'] = pest_detections
                
                # Draw bounding boxes on frame
                detections['annotated_frame'] = self.draw_detections(
                    frame, pest_detections
                )
            
        except Exception as e:
            self.logger.error(f"Error parsing detections: {e}")
        
        return detections
    
    def draw_detections(self, frame, detections):
        """Draw bounding boxes and labels on the frame."""
        annotated_frame = frame.copy()
        
        for detection in detections:
            x1, y1, x2, y2 = detection['bbox']
            class_name = detection['class_name']
            confidence = detection['confidence']
            
            # Draw bounding box
            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            
            # Draw label
            label = f"{class_name}: {confidence:.2f}"
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)[0]
            
            # Draw label background
            cv2.rectangle(annotated_frame, 
                         (x1, y1 - label_size[1] - 10), 
                         (x1 + label_size[0], y1), 
                         (0, 255, 0), -1)
            
            # Draw label text
            cv2.putText(annotated_frame, label, (x1, y1 - 5), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)
        
        return annotated_frame
    
    def rotate_frame(self, frame, angle):
        """Rotate frame by specified angle."""
        if angle == 0:
            return frame
        
        height, width = frame.shape[:2]
        center = (width // 2, height // 2)
        
        # Get rotation matrix
        rotation_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
        
        # Rotate frame
        rotated = cv2.warpAffine(frame, rotation_matrix, (width, height))
        
        return rotated
    
    def test_detection(self) -> bool:
        """Test the detection system."""
        try:
            self.logger.info("Testing pest detection system...")
            
            # Capture a test frame
            ret, frame = self.camera.read()
            if not ret:
                self.logger.error("Failed to capture test frame")
                return False
            
            # Run detection
            results = self.detect_pests()
            
            if results:
                self.logger.info(f"Test detection successful: {results['pest_count']} pests detected")
            else:
                self.logger.info("Test detection completed - no pests detected")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error in test detection: {e}")
            return False
    
    def get_camera_info(self) -> Dict:
        """Get camera information and status."""
        if not self.camera:
            return {'status': 'not_initialized'}
        
        return {
            'status': 'active' if self.camera.isOpened() else 'inactive',
            'width': int(self.camera.get(cv2.CAP_PROP_FRAME_WIDTH)),
            'height': int(self.camera.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            'fps': int(self.camera.get(cv2.CAP_PROP_FPS))
        }
    
    def cleanup(self):
        """Cleanup resources."""
        if self.camera:
            self.camera.release()
            self.logger.info("Camera released")
        
        if self.model:
            del self.model
            self.logger.info("Model cleaned up")







































