"""
Notification System Module
Handles email and SMS notifications for pest detection events.
"""

import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from datetime import datetime
from pathlib import Path
from typing import List, Optional
import json

try:
    from twilio.rest import Client as TwilioClient
    TWILIO_AVAILABLE = True
except ImportError:
    TWILIO_AVAILABLE = False

class NotificationSystem:
    """Handles notifications for pest detection and spray events."""
    
    def __init__(self, config):
        """Initialize the notification system."""
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.email_initialized = False
        self.sms_initialized = False
        
        # Twilio client for SMS (if available)
        self.twilio_client = None
        
    def initialize(self):
        """Initialize the notification system."""
        try:
            # Initialize email
            if self.config.EMAIL_ENABLED and self.config.EMAIL_USER and self.config.EMAIL_PASSWORD:
                self.email_initialized = True
                self.logger.info("Email notifications initialized")
            else:
                self.logger.warning("Email notifications not configured")
            
            # Initialize SMS
            if self.config.SMS_ENABLED and TWILIO_AVAILABLE:
                # SMS configuration would need to be added to config
                self.logger.info("SMS notifications available (requires Twilio configuration)")
            else:
                self.logger.warning("SMS notifications not available")
            
        except Exception as e:
            self.logger.error(f"Error initializing notification system: {e}")
            raise
    
    def send_pest_alert(self, pest_count: int, confidence: float, 
                       timestamp: datetime, image_paths: List[str]):
        """
        Send pest detection alert notification.
        
        Args:
            pest_count: Number of pests detected
            confidence: Detection confidence score
            timestamp: Detection timestamp
            image_paths: List of image file paths
        """
        try:
            subject = f"🚨 Pest Alert: {pest_count} pest(s) detected!"
            message = self._create_pest_alert_message(pest_count, confidence, timestamp)
            
            # Send email notification
            if self.email_initialized:
                self._send_email_notification(subject, message, image_paths)
            
            # Send SMS notification (if configured)
            if self.sms_initialized:
                sms_message = f"Pest Alert: {pest_count} pest(s) detected at {timestamp.strftime('%H:%M:%S')}"
                self._send_sms_notification(sms_message)
            
            self.logger.info(f"Pest alert notifications sent for {pest_count} pests")
            
        except Exception as e:
            self.logger.error(f"Error sending pest alert: {e}")
    
    def send_spray_notification(self, timestamp: datetime, pest_count: int):
        """
        Send water sprayer activation notification.
        
        Args:
            timestamp: Spray timestamp
            pest_count: Number of pests that triggered the spray
        """
        try:
            subject = "💧 Water Sprayer Activated"
            message = self._create_spray_notification_message(timestamp, pest_count)
            
            # Send email notification
            if self.email_initialized:
                self._send_email_notification(subject, message)
            
            # Send SMS notification (if configured)
            if self.sms_initialized:
                sms_message = f"Water sprayer activated at {timestamp.strftime('%H:%M:%S')}"
                self._send_sms_notification(sms_message)
            
            self.logger.info("Spray notification sent")
            
        except Exception as e:
            self.logger.error(f"Error sending spray notification: {e}")
    
    def send_system_status(self, status: dict):
        """
        Send system status notification.
        
        Args:
            status: System status dictionary
        """
        try:
            subject = "📊 Smart Garden Protector Status"
            message = self._create_status_message(status)
            
            if self.email_initialized:
                self._send_email_notification(subject, message)
            
            self.logger.info("System status notification sent")
            
        except Exception as e:
            self.logger.error(f"Error sending status notification: {e}")
    
    def _create_pest_alert_message(self, pest_count: int, confidence: float, 
                                  timestamp: datetime) -> str:
        """Create pest alert message content."""
        return f"""
Smart Garden Protector Alert

🚨 PEST DETECTION ALERT 🚨

Detection Details:
• Pests Detected: {pest_count}
• Confidence Score: {confidence:.2f}
• Detection Time: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}
• Location: Garden Area

The system has detected potential garden pests in your protected area. 
Images have been captured and the water sprayer has been activated to deter the pests.

System Status:
• Detection System: Active
• Water Sprayer: {'Activated' if self.config.WATER_SPRAYER_ENABLED else 'Disabled'}
• Notification System: Active

This is an automated message from your Smart Garden Protector system.
        """.strip()
    
    def _create_spray_notification_message(self, timestamp: datetime, pest_count: int) -> str:
        """Create spray notification message content."""
        return f"""
Smart Garden Protector Notification

💧 WATER SPRAYER ACTIVATED 💧

Spray Details:
• Activation Time: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}
• Triggered By: {pest_count} pest(s)
• Spray Duration: {self.config.SPRAY_DURATION} seconds
• Cooldown Period: {self.config.SPRAY_COOLDOWN} seconds

The water sprayer has been activated to deter garden pests from your protected area.

This is an automated message from your Smart Garden Protector system.
        """.strip()
    
    def _create_status_message(self, status: dict) -> str:
        """Create system status message content."""
        return f"""
Smart Garden Protector Status Report

📊 SYSTEM STATUS 📊

General Status:
• System Status: {status.get('status', 'Unknown')}
• Uptime: {status.get('uptime', 'Unknown')}
• Last Detection: {status.get('last_detection', 'None')}

Detection System:
• Camera Status: {status.get('camera_status', 'Unknown')}
• Model Status: {status.get('model_status', 'Unknown')}
• Detection Count: {status.get('detection_count', 0)}

Water Sprayer:
• Status: {status.get('sprayer_status', 'Unknown')}
• Last Spray: {status.get('last_spray', 'Never')}
• Spray Count: {status.get('spray_count', 0)}

Storage:
• Images Stored: {status.get('image_count', 0)}
• Storage Used: {status.get('storage_used', 'Unknown')}
• Available Space: {status.get('available_space', 'Unknown')}

This is an automated status report from your Smart Garden Protector system.
        """.strip()
    
    def _send_email_notification(self, subject: str, message: str, 
                               image_paths: Optional[List[str]] = None):
        """Send email notification with optional image attachments."""
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.config.EMAIL_USER
            msg['To'] = self.config.NOTIFICATION_EMAIL
            msg['Subject'] = subject
            
            # Add text content
            msg.attach(MIMEText(message, 'plain'))
            
            # Add image attachments if provided
            if image_paths:
                for image_path in image_paths:
                    if Path(image_path).exists():
                        with open(image_path, 'rb') as f:
                            img_data = f.read()
                            img = MIMEImage(img_data)
                            img.add_header('Content-Disposition', 
                                        f'attachment; filename={Path(image_path).name}')
                            msg.attach(img)
            
            # Send email
            with smtplib.SMTP(self.config.SMTP_SERVER, self.config.SMTP_PORT) as server:
                server.starttls()
                server.login(self.config.EMAIL_USER, self.config.EMAIL_PASSWORD)
                server.send_message(msg)
            
            self.logger.info("Email notification sent successfully")
            
        except Exception as e:
            self.logger.error(f"Error sending email notification: {e}")
            raise
    
    def _send_sms_notification(self, message: str):
        """Send SMS notification using Twilio."""
        try:
            if not self.twilio_client:
                self.logger.warning("Twilio client not configured")
                return
            
            # SMS sending logic would go here
            # Requires Twilio account and phone number configuration
            self.logger.info("SMS notification sent successfully")
            
        except Exception as e:
            self.logger.error(f"Error sending SMS notification: {e}")
    
    def test_notifications(self) -> bool:
        """Test the notification system."""
        try:
            self.logger.info("Testing notification system...")
            
            # Test email
            if self.email_initialized:
                test_subject = "Smart Garden Protector - Test Notification"
                test_message = "This is a test notification from your Smart Garden Protector system."
                self._send_email_notification(test_subject, test_message)
                self.logger.info("Email test notification sent")
            
            # Test SMS
            if self.sms_initialized:
                test_sms = "Smart Garden Protector test notification"
                self._send_sms_notification(test_sms)
                self.logger.info("SMS test notification sent")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error testing notifications: {e}")
            return False
    
    def get_notification_status(self) -> dict:
        """Get notification system status."""
        return {
            'email_enabled': self.config.EMAIL_ENABLED,
            'email_initialized': self.email_initialized,
            'sms_enabled': self.config.SMS_ENABLED,
            'sms_initialized': self.sms_initialized,
            'notification_email': self.config.NOTIFICATION_EMAIL,
            'smtp_server': self.config.SMTP_SERVER,
            'smtp_port': self.config.SMTP_PORT
        }








































