"""
Web Interface Module
Flask-based web interface for remote monitoring and control.
"""

import os
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from flask import Flask, render_template, jsonify, request, send_file, redirect, url_for
from werkzeug.utils import secure_filename
import threading
import time

class WebInterface:
    """Flask web interface for remote monitoring and control."""
    
    def __init__(self, config):
        """Initialize the web interface."""
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.app = Flask(__name__)
        self.app.secret_key = 'smart_garden_protector_secret_key'
        
        # System components (will be set by main application)
        self.pest_detector = None
        self.water_sprayer = None
        self.notification_system = None
        self.image_manager = None
        self.storage_manager = None
        
        # System status
        self.system_start_time = time.time()
        self.detection_count = 0
        self.spray_count = 0
        
        # Setup routes
        self._setup_routes()
    
    def set_components(self, pest_detector, water_sprayer, notification_system, 
                      image_manager, storage_manager):
        """Set system components for the web interface."""
        self.pest_detector = pest_detector
        self.water_sprayer = water_sprayer
        self.notification_system = notification_system
        self.image_manager = image_manager
        self.storage_manager = storage_manager
    
    def _setup_routes(self):
        """Setup Flask routes."""
        
        @self.app.route('/')
        def index():
            """Main dashboard page."""
            return render_template('index.html')
        
        @self.app.route('/api/status')
        def api_status():
            """Get system status."""
            try:
                status = self._get_system_status()
                return jsonify(status)
            except Exception as e:
                self.logger.error(f"Error getting system status: {e}")
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/detections')
        def api_detections():
            """Get recent detections."""
            try:
                limit = request.args.get('limit', 10, type=int)
                detections = self._get_recent_detections(limit)
                return jsonify(detections)
            except Exception as e:
                self.logger.error(f"Error getting detections: {e}")
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/spray_events')
        def api_spray_events():
            """Get recent spray events."""
            try:
                limit = request.args.get('limit', 10, type=int)
                spray_events = self._get_recent_spray_events(limit)
                return jsonify(spray_events)
            except Exception as e:
                self.logger.error(f"Error getting spray events: {e}")
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/images/<path:image_path>')
        def api_image(image_path):
            """Serve images."""
            try:
                full_path = Path(self.config.IMAGES_DIR) / image_path
                if full_path.exists() and full_path.is_file():
                    return send_file(full_path)
                else:
                    return jsonify({'error': 'Image not found'}), 404
            except Exception as e:
                self.logger.error(f"Error serving image: {e}")
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/test_detection', methods=['POST'])
        def api_test_detection():
            """Test detection system."""
            try:
                if self.pest_detector:
                    success = self.pest_detector.test_detection()
                    return jsonify({'success': success})
                else:
                    return jsonify({'error': 'Detection system not available'}), 500
            except Exception as e:
                self.logger.error(f"Error testing detection: {e}")
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/test_sprayer', methods=['POST'])
        def api_test_sprayer():
            """Test water sprayer."""
            try:
                if self.water_sprayer:
                    success = self.water_sprayer.test_sprayer()
                    return jsonify({'success': success})
                else:
                    return jsonify({'error': 'Water sprayer not available'}), 500
            except Exception as e:
                self.logger.error(f"Error testing sprayer: {e}")
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/test_notifications', methods=['POST'])
        def api_test_notifications():
            """Test notification system."""
            try:
                if self.notification_system:
                    success = self.notification_system.test_notifications()
                    return jsonify({'success': success})
                else:
                    return jsonify({'error': 'Notification system not available'}), 500
            except Exception as e:
                self.logger.error(f"Error testing notifications: {e}")
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/config', methods=['GET', 'POST'])
        def api_config():
            """Get or update configuration."""
            try:
                if request.method == 'GET':
                    config_data = self._get_config_data()
                    return jsonify(config_data)
                elif request.method == 'POST':
                    config_data = request.get_json()
                    success = self._update_config(config_data)
                    return jsonify({'success': success})
            except Exception as e:
                self.logger.error(f"Error handling config: {e}")
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/calibrate', methods=['POST'])
        def api_calibrate():
            """Calibrate detection system."""
            try:
                calibration_data = request.get_json()
                success = self._calibrate_system(calibration_data)
                return jsonify({'success': success})
            except Exception as e:
                self.logger.error(f"Error calibrating system: {e}")
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/emergency_stop', methods=['POST'])
        def api_emergency_stop():
            """Emergency stop water sprayer."""
            try:
                if self.water_sprayer:
                    self.water_sprayer.emergency_stop()
                    return jsonify({'success': True})
                else:
                    return jsonify({'error': 'Water sprayer not available'}), 500
            except Exception as e:
                self.logger.error(f"Error in emergency stop: {e}")
                return jsonify({'error': str(e)}), 500
    
    def _get_system_status(self) -> Dict:
        """Get comprehensive system status."""
        uptime = time.time() - self.system_start_time
        
        status = {
            'status': 'running',
            'uptime': self._format_uptime(uptime),
            'timestamp': datetime.now().isoformat(),
            'detection_count': self.detection_count,
            'spray_count': self.spray_count
        }
        
        # Add component statuses
        if self.pest_detector:
            camera_info = self.pest_detector.get_camera_info()
            status['camera'] = camera_info
        
        if self.water_sprayer:
            sprayer_status = self.water_sprayer.get_status()
            status['sprayer'] = sprayer_status
        
        if self.notification_system:
            notification_status = self.notification_system.get_notification_status()
            status['notifications'] = notification_status
        
        # Add storage status
        storage_status = self._get_storage_status()
        status['storage'] = storage_status
        
        return status
    
    def _get_recent_detections(self, limit: int) -> List[Dict]:
        """Get recent detection events."""
        try:
            if self.storage_manager:
                return self.storage_manager.get_recent_detections(limit)
            else:
                return []
        except Exception as e:
            self.logger.error(f"Error getting recent detections: {e}")
            return []
    
    def _get_recent_spray_events(self, limit: int) -> List[Dict]:
        """Get recent spray events."""
        try:
            if self.storage_manager:
                return self.storage_manager.get_recent_spray_events(limit)
            else:
                return []
        except Exception as e:
            self.logger.error(f"Error getting recent spray events: {e}")
            return []
    
    def _get_storage_status(self) -> Dict:
        """Get storage status information."""
        try:
            images_dir = Path(self.config.IMAGES_DIR)
            if not images_dir.exists():
                return {'status': 'not_available'}
            
            # Count images
            image_count = 0
            total_size = 0
            
            for file_path in images_dir.rglob('*'):
                if file_path.is_file():
                    image_count += 1
                    total_size += file_path.stat().st_size
            
            # Calculate available space
            statvfs = os.statvfs(images_dir)
            available_space = statvfs.f_frsize * statvfs.f_bavail
            
            return {
                'status': 'available',
                'image_count': image_count,
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'available_space_gb': round(available_space / (1024 * 1024 * 1024), 2)
            }
        except Exception as e:
            self.logger.error(f"Error getting storage status: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def _get_config_data(self) -> Dict:
        """Get current configuration data."""
        return {
            'detection_interval': self.config.DETECTION_INTERVAL,
            'min_confidence_threshold': self.config.MIN_CONFIDENCE_THRESHOLD,
            'water_sprayer_enabled': self.config.WATER_SPRAYER_ENABLED,
            'spray_duration': self.config.SPRAY_DURATION,
            'spray_cooldown': self.config.SPRAY_COOLDOWN,
            'notifications_enabled': self.config.NOTIFICATIONS_ENABLED,
            'email_enabled': self.config.EMAIL_ENABLED,
            'max_storage_days': self.config.MAX_STORAGE_DAYS
        }
    
    def _update_config(self, config_data: Dict) -> bool:
        """Update configuration settings."""
        try:
            # Update detection settings
            if 'detection_interval' in config_data:
                self.config.DETECTION_INTERVAL = float(config_data['detection_interval'])
            
            if 'min_confidence_threshold' in config_data:
                self.config.MIN_CONFIDENCE_THRESHOLD = float(config_data['min_confidence_threshold'])
            
            # Update sprayer settings
            if 'water_sprayer_enabled' in config_data:
                self.config.WATER_SPRAYER_ENABLED = bool(config_data['water_sprayer_enabled'])
            
            if 'spray_duration' in config_data:
                self.config.SPRAY_DURATION = float(config_data['spray_duration'])
                if self.water_sprayer:
                    self.water_sprayer.set_spray_duration(self.config.SPRAY_DURATION)
            
            if 'spray_cooldown' in config_data:
                self.config.SPRAY_COOLDOWN = float(config_data['spray_cooldown'])
                if self.water_sprayer:
                    self.water_sprayer.set_spray_cooldown(self.config.SPRAY_COOLDOWN)
            
            # Update notification settings
            if 'notifications_enabled' in config_data:
                self.config.NOTIFICATIONS_ENABLED = bool(config_data['notifications_enabled'])
            
            if 'email_enabled' in config_data:
                self.config.EMAIL_ENABLED = bool(config_data['email_enabled'])
            
            # Update storage settings
            if 'max_storage_days' in config_data:
                self.config.MAX_STORAGE_DAYS = int(config_data['max_storage_days'])
            
            self.logger.info("Configuration updated successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Error updating configuration: {e}")
            return False
    
    def _calibrate_system(self, calibration_data: Dict) -> bool:
        """Calibrate the detection system."""
        try:
            # This would implement calibration logic
            # For now, just log the calibration attempt
            self.logger.info(f"System calibration requested: {calibration_data}")
            return True
        except Exception as e:
            self.logger.error(f"Error calibrating system: {e}")
            return False
    
    def _format_uptime(self, seconds: float) -> str:
        """Format uptime in human-readable format."""
        days = int(seconds // 86400)
        hours = int((seconds % 86400) // 3600)
        minutes = int((seconds % 3600) // 60)
        seconds = int(seconds % 60)
        
        if days > 0:
            return f"{days}d {hours}h {minutes}m {seconds}s"
        elif hours > 0:
            return f"{hours}h {minutes}m {seconds}s"
        elif minutes > 0:
            return f"{minutes}m {seconds}s"
        else:
            return f"{seconds}s"
    
    def start(self):
        """Start the web interface."""
        try:
            self.logger.info(f"Starting web interface on {self.config.HOST}:{self.config.PORT}")
            self.app.run(
                host=self.config.HOST,
                port=self.config.PORT,
                debug=self.config.DEBUG,
                threaded=True
            )
        except Exception as e:
            self.logger.error(f"Error starting web interface: {e}")
            raise
    
    def update_detection_count(self):
        """Update detection count (called by main application)."""
        self.detection_count += 1
    
    def update_spray_count(self):
        """Update spray count (called by main application)."""
        self.spray_count += 1







































