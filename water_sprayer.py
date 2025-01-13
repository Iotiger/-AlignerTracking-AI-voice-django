"""
Water Sprayer Control Module
Controls the motion-activated water sprayer system using GPIO.
"""

import time
import logging
import threading
from datetime import datetime
from typing import Optional

try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except ImportError:
    GPIO_AVAILABLE = False
    # Mock GPIO for development/testing
    class MockGPIO:
        BCM = 'BCM'
        OUT = 'OUT'
        HIGH = True
        LOW = False
        
        @staticmethod
        def setmode(mode):
            pass
        
        @staticmethod
        def setup(pin, mode):
            pass
        
        @staticmethod
        def output(pin, value):
            pass
        
        @staticmethod
        def cleanup():
            pass
    
    GPIO = MockGPIO()

class WaterSprayer:
    """Controls the water sprayer system using GPIO."""
    
    def __init__(self, config):
        """Initialize the water sprayer."""
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.gpio_initialized = False
        self.last_spray_time = 0
        self.spray_lock = threading.Lock()
        
    def initialize(self):
        """Initialize the GPIO and water sprayer system."""
        try:
            if not GPIO_AVAILABLE:
                self.logger.warning("GPIO not available - running in simulation mode")
                return
            
            # Setup GPIO
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(self.config.WATER_SPRAYER_PIN, GPIO.OUT)
            GPIO.output(self.config.WATER_SPRAYER_PIN, GPIO.LOW)
            
            self.gpio_initialized = True
            self.logger.info(f"Water sprayer initialized on GPIO pin {self.config.WATER_SPRAYER_PIN}")
            
        except Exception as e:
            self.logger.error(f"Error initializing water sprayer: {e}")
            raise
    
    def activate(self) -> bool:
        """
        Activate the water sprayer for the configured duration.
        
        Returns:
            bool: True if spray was activated, False if on cooldown
        """
        with self.spray_lock:
            current_time = time.time()
            
            # Check cooldown
            if current_time - self.last_spray_time < self.config.SPRAY_COOLDOWN:
                remaining_cooldown = self.config.SPRAY_COOLDOWN - (current_time - self.last_spray_time)
                self.logger.info(f"Water sprayer on cooldown for {remaining_cooldown:.1f} more seconds")
                return False
            
            # Activate sprayer
            self.logger.info("Activating water sprayer...")
            
            try:
                if self.gpio_initialized and GPIO_AVAILABLE:
                    # Turn on water sprayer
                    GPIO.output(self.config.WATER_SPRAYER_PIN, GPIO.HIGH)
                    
                    # Wait for spray duration
                    time.sleep(self.config.SPRAY_DURATION)
                    
                    # Turn off water sprayer
                    GPIO.output(self.config.WATER_SPRAYER_PIN, GPIO.LOW)
                else:
                    # Simulation mode
                    self.logger.info(f"Simulating water spray for {self.config.SPRAY_DURATION} seconds")
                    time.sleep(self.config.SPRAY_DURATION)
                
                self.last_spray_time = current_time
                self.logger.info("Water sprayer activated successfully")
                return True
                
            except Exception as e:
                self.logger.error(f"Error activating water sprayer: {e}")
                return False
    
    def test_sprayer(self) -> bool:
        """
        Test the water sprayer system.
        
        Returns:
            bool: True if test successful, False otherwise
        """
        try:
            self.logger.info("Testing water sprayer system...")
            
            if not self.gpio_initialized and GPIO_AVAILABLE:
                self.logger.warning("GPIO not initialized - cannot test sprayer")
                return False
            
            # Test activation
            success = self.activate()
            
            if success:
                self.logger.info("Water sprayer test successful")
            else:
                self.logger.warning("Water sprayer test failed or on cooldown")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error testing water sprayer: {e}")
            return False
    
    def get_status(self) -> dict:
        """
        Get the current status of the water sprayer.
        
        Returns:
            dict: Status information
        """
        current_time = time.time()
        time_since_last_spray = current_time - self.last_spray_time
        cooldown_remaining = max(0, self.config.SPRAY_COOLDOWN - time_since_last_spray)
        
        return {
            'enabled': self.config.WATER_SPRAYER_ENABLED,
            'gpio_initialized': self.gpio_initialized,
            'last_spray_time': datetime.fromtimestamp(self.last_spray_time).isoformat() if self.last_spray_time > 0 else None,
            'cooldown_remaining': cooldown_remaining,
            'can_spray': cooldown_remaining <= 0,
            'spray_duration': self.config.SPRAY_DURATION,
            'spray_cooldown': self.config.SPRAY_COOLDOWN,
            'gpio_pin': self.config.WATER_SPRAYER_PIN
        }
    
    def set_spray_duration(self, duration: float):
        """
        Set the spray duration.
        
        Args:
            duration: Duration in seconds
        """
        if duration <= 0:
            raise ValueError("Spray duration must be positive")
        
        self.config.SPRAY_DURATION = duration
        self.logger.info(f"Spray duration set to {duration} seconds")
    
    def set_spray_cooldown(self, cooldown: float):
        """
        Set the spray cooldown period.
        
        Args:
            cooldown: Cooldown period in seconds
        """
        if cooldown < 0:
            raise ValueError("Spray cooldown must be non-negative")
        
        self.config.SPRAY_COOLDOWN = cooldown
        self.logger.info(f"Spray cooldown set to {cooldown} seconds")
    
    def emergency_stop(self):
        """Emergency stop - immediately turn off water sprayer."""
        try:
            if self.gpio_initialized and GPIO_AVAILABLE:
                GPIO.output(self.config.WATER_SPRAYER_PIN, GPIO.LOW)
                self.logger.warning("Emergency stop activated - water sprayer turned off")
            else:
                self.logger.warning("Emergency stop called but GPIO not available")
        except Exception as e:
            self.logger.error(f"Error in emergency stop: {e}")
    
    def cleanup(self):
        """Cleanup GPIO resources."""
        try:
            if self.gpio_initialized and GPIO_AVAILABLE:
                GPIO.output(self.config.WATER_SPRAYER_PIN, GPIO.LOW)
                GPIO.cleanup()
                self.gpio_initialized = False
                self.logger.info("Water sprayer GPIO cleaned up")
        except Exception as e:
            self.logger.error(f"Error cleaning up water sprayer: {e}")







































