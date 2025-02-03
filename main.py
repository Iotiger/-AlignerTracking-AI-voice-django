#!/usr/bin/env python3
"""
Smart Garden Protector - Main Application
A computer vision-based pest detection and deterrence system for Raspberry Pi.
"""

import os
import sys
import time
import logging
import signal
import threading
from datetime import datetime
from pathlib import Path

# Add the project root to Python path
sys.path.append(str(Path(__file__).parent))

from config import Config
from pest_detector import PestDetector
from water_sprayer import WaterSprayer
from notification_system import NotificationSystem
from image_manager import ImageManager
from web_interface import WebInterface
from storage_manager import StorageManager

class SmartGardenProtector:
    """Main application class for the Smart Garden Protector system."""
    
    def __init__(self):
        """Initialize the Smart Garden Protector system."""
        self.config = Config()
        self.running = False
        self.detection_thread = None
        
        # Initialize components
        self.pest_detector = PestDetector(self.config)
        self.water_sprayer = WaterSprayer(self.config)
        self.notification_system = NotificationSystem(self.config)
        self.image_manager = ImageManager(self.config)
        self.storage_manager = StorageManager(self.config)
        self.web_interface = WebInterface(self.config)
        
        # Setup logging
        self.setup_logging()
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
        
        self.logger.info("Smart Garden Protector initialized successfully")
    
    def setup_logging(self):
        """Setup logging configuration."""
        log_dir = Path(self.config.LOG_DIR)
        log_dir.mkdir(parents=True, exist_ok=True)
        
        logging.basicConfig(
            level=getattr(logging, self.config.LOG_LEVEL),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_dir / 'smart_garden_protector.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully."""
        self.logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.stop()
    
    def start(self):
        """Start the Smart Garden Protector system."""
        try:
            self.logger.info("Starting Smart Garden Protector system...")
            
            # Initialize all components
            self.pest_detector.initialize()
            self.water_sprayer.initialize()
            self.notification_system.initialize()
            self.image_manager.initialize()
            self.storage_manager.initialize()
            
            # Start web interface
            web_thread = threading.Thread(target=self.web_interface.start, daemon=True)
            web_thread.start()
            
            # Start detection loop
            self.running = True
            self.detection_thread = threading.Thread(target=self.detection_loop, daemon=True)
            self.detection_thread.start()
            
            self.logger.info("Smart Garden Protector system started successfully")
            self.logger.info(f"Web interface available at: http://{self.config.HOST}:{self.config.PORT}")
            
            # Keep main thread alive
            while self.running:
                time.sleep(1)
                
        except Exception as e:
            self.logger.error(f"Error starting system: {e}")
            self.stop()
    
    def detection_loop(self):
        """Main detection loop that runs continuously."""
        self.logger.info("Starting pest detection loop...")
        
        while self.running:
            try:
                # Capture and analyze frame
                detection_result = self.pest_detector.detect_pests()
                
                if detection_result and detection_result.get('pests_detected', False):
                    self.handle_pest_detection(detection_result)
                
                # Sleep for the configured detection interval
                time.sleep(self.config.DETECTION_INTERVAL)
                
            except Exception as e:
                self.logger.error(f"Error in detection loop: {e}")
                time.sleep(5)  # Wait before retrying
    
    def handle_pest_detection(self, detection_result):
        """Handle when pests are detected."""
        timestamp = datetime.now()
        pest_count = detection_result.get('pest_count', 0)
        confidence = detection_result.get('confidence', 0)
        
        self.logger.info(f"Pests detected! Count: {pest_count}, Confidence: {confidence:.2f}")
        
        # Save images if confidence is above threshold
        if confidence >= self.config.MIN_CONFIDENCE_THRESHOLD:
            # Capture and save images
            image_paths = self.image_manager.capture_and_save_images(
                detection_result.get('frame'),
                timestamp,
                pest_count,
                confidence
            )
            
            # Activate water sprayer if enabled
            if self.config.WATER_SPRAYER_ENABLED:
                self.water_sprayer.activate()
                
                # Log spray event
                self.storage_manager.log_spray_event(timestamp, pest_count, confidence)
            
            # Send notifications
            self.notification_system.send_pest_alert(
                pest_count, confidence, timestamp, image_paths
            )
            
            # Log detection event
            self.storage_manager.log_detection_event(
                timestamp, pest_count, confidence, image_paths
            )
    
    def stop(self):
        """Stop the Smart Garden Protector system."""
        self.logger.info("Stopping Smart Garden Protector system...")
        self.running = False
        
        # Cleanup components
        if hasattr(self, 'pest_detector'):
            self.pest_detector.cleanup()
        if hasattr(self, 'water_sprayer'):
            self.water_sprayer.cleanup()
        
        self.logger.info("Smart Garden Protector system stopped")

def main():
    """Main entry point for the application."""
    try:
        protector = SmartGardenProtector()
        protector.start()
    except KeyboardInterrupt:
        print("\nShutting down...")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()







































