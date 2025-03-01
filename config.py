"""
Configuration settings for the Smart Garden Protector system.
"""

import os
from pathlib import Path

class Config:
    """Configuration class for Smart Garden Protector."""
    
    # Project paths
    PROJECT_ROOT = Path(__file__).parent
    DATA_DIR = PROJECT_ROOT / "data"
    LOG_DIR = PROJECT_ROOT / "logs"
    IMAGES_DIR = DATA_DIR / "images"
    MODELS_DIR = PROJECT_ROOT / "models"
    
    # Detection settings
    DETECTION_INTERVAL = 1.0  # seconds between detections
    MIN_CONFIDENCE_THRESHOLD = 0.5  # minimum confidence for pest detection
    DETECTION_AREA_WIDTH = 10.0  # meters
    DETECTION_AREA_HEIGHT = 6.0  # meters
    DETECTION_ACCURACY = 0.5  # meters
    
    # Camera settings
    CAMERA_WIDTH = 1280
    CAMERA_HEIGHT = 720
    CAMERA_FPS = 30
    CAMERA_ROTATION = 0  # degrees
    
    # Water sprayer settings
    WATER_SPRAYER_ENABLED = True
    WATER_SPRAYER_PIN = 18  # GPIO pin for water sprayer control
    SPRAY_DURATION = 2.0  # seconds
    SPRAY_COOLDOWN = 30.0  # seconds between sprays
    
    # Notification settings
    NOTIFICATIONS_ENABLED = True
    EMAIL_ENABLED = True
    SMS_ENABLED = False  # Requires Twilio or similar service
    
    # Email settings (configure these in environment variables)
    SMTP_SERVER = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
    SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
    EMAIL_USER = os.getenv('EMAIL_USER', '')
    EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD', '')
    NOTIFICATION_EMAIL = os.getenv('NOTIFICATION_EMAIL', '')
    
    # Storage settings
    MAX_STORAGE_DAYS = 30  # days to keep images
    MAX_STORAGE_SIZE_GB = 5  # maximum storage size in GB
    IMAGE_COMPRESSION_QUALITY = 85  # JPEG quality (1-100)
    
    # Web interface settings
    HOST = '0.0.0.0'
    PORT = 8080
    DEBUG = False
    
    # Model settings
    MODEL_PATH = MODELS_DIR / "pest_detection_model.pt"
    MODEL_CONFIDENCE_THRESHOLD = 0.5
    MODEL_IOU_THRESHOLD = 0.45
    
    # Logging settings
    LOG_LEVEL = 'INFO'
    LOG_MAX_SIZE = 10 * 1024 * 1024  # 10MB
    LOG_BACKUP_COUNT = 5
    
    def __init__(self):
        """Initialize configuration and create necessary directories."""
        self.create_directories()
        self.validate_config()
    
    def create_directories(self):
        """Create necessary directories if they don't exist."""
        directories = [
            self.DATA_DIR,
            self.LOG_DIR,
            self.IMAGES_DIR,
            self.MODELS_DIR,
            self.IMAGES_DIR / "detections",
            self.IMAGES_DIR / "spray_events",
            self.LOG_DIR / "detection_logs",
            self.LOG_DIR / "spray_logs"
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
    
    def validate_config(self):
        """Validate configuration settings."""
        if self.MIN_CONFIDENCE_THRESHOLD < 0 or self.MIN_CONFIDENCE_THRESHOLD > 1:
            raise ValueError("MIN_CONFIDENCE_THRESHOLD must be between 0 and 1")
        
        if self.DETECTION_INTERVAL <= 0:
            raise ValueError("DETECTION_INTERVAL must be positive")
        
        if self.SPRAY_DURATION <= 0:
            raise ValueError("SPRAY_DURATION must be positive")
        
        if self.MAX_STORAGE_DAYS <= 0:
            raise ValueError("MAX_STORAGE_DAYS must be positive")
    
    def get_image_path(self, event_type, timestamp):
        """Get the path for saving images based on event type and timestamp."""
        date_str = timestamp.strftime("%Y-%m-%d")
        time_str = timestamp.strftime("%H-%M-%S")
        
        if event_type == "detection":
            return self.IMAGES_DIR / "detections" / date_str / f"detection_{time_str}"
        elif event_type == "spray":
            return self.IMAGES_DIR / "spray_events" / date_str / f"spray_{time_str}"
        else:
            return self.IMAGES_DIR / "misc" / date_str / f"{event_type}_{time_str}"










































