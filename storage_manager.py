"""
Storage Management Module
Handles data storage, logging, and retrieval for the Smart Garden Protector.
"""

import json
import logging
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional
import threading

class StorageManager:
    """Manages data storage and retrieval for the system."""
    
    def __init__(self, config):
        """Initialize the storage manager."""
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.db_path = self.config.DATA_DIR / "smart_garden_protector.db"
        self.lock = threading.Lock()
        
    def initialize(self):
        """Initialize the storage system."""
        try:
            # Create database tables
            self._create_tables()
            self.logger.info("Storage manager initialized successfully")
        except Exception as e:
            self.logger.error(f"Error initializing storage manager: {e}")
            raise
    
    def _create_tables(self):
        """Create database tables if they don't exist."""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            try:
                # Detection events table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS detection_events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        pest_count INTEGER NOT NULL,
                        confidence REAL NOT NULL,
                        image_paths TEXT,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Spray events table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS spray_events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        pest_count INTEGER NOT NULL,
                        confidence REAL NOT NULL,
                        spray_duration REAL NOT NULL,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # System logs table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS system_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        level TEXT NOT NULL,
                        component TEXT NOT NULL,
                        message TEXT NOT NULL,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Configuration history table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS config_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        config_data TEXT NOT NULL,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                conn.commit()
                
            except Exception as e:
                conn.rollback()
                raise
            finally:
                conn.close()
    
    def log_detection_event(self, timestamp: datetime, pest_count: int, 
                           confidence: float, image_paths: List[str]):
        """Log a detection event."""
        try:
            with self.lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO detection_events 
                    (timestamp, pest_count, confidence, image_paths)
                    VALUES (?, ?, ?, ?)
                ''', (
                    timestamp.isoformat(),
                    pest_count,
                    confidence,
                    json.dumps(image_paths)
                ))
                
                conn.commit()
                conn.close()
                
                self.logger.info(f"Logged detection event: {pest_count} pests, confidence {confidence:.2f}")
                
        except Exception as e:
            self.logger.error(f"Error logging detection event: {e}")
    
    def log_spray_event(self, timestamp: datetime, pest_count: int, 
                       confidence: float):
        """Log a spray event."""
        try:
            with self.lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO spray_events 
                    (timestamp, pest_count, confidence, spray_duration)
                    VALUES (?, ?, ?, ?)
                ''', (
                    timestamp.isoformat(),
                    pest_count,
                    confidence,
                    self.config.SPRAY_DURATION
                ))
                
                conn.commit()
                conn.close()
                
                self.logger.info(f"Logged spray event: {pest_count} pests triggered spray")
                
        except Exception as e:
            self.logger.error(f"Error logging spray event: {e}")
    
    def log_system_event(self, timestamp: datetime, level: str, 
                        component: str, message: str):
        """Log a system event."""
        try:
            with self.lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO system_logs 
                    (timestamp, level, component, message)
                    VALUES (?, ?, ?, ?)
                ''', (
                    timestamp.isoformat(),
                    level,
                    component,
                    message
                ))
                
                conn.commit()
                conn.close()
                
        except Exception as e:
            self.logger.error(f"Error logging system event: {e}")
    
    def get_recent_detections(self, limit: int = 10) -> List[Dict]:
        """Get recent detection events."""
        try:
            with self.lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT timestamp, pest_count, confidence, image_paths
                    FROM detection_events
                    ORDER BY timestamp DESC
                    LIMIT ?
                ''', (limit,))
                
                rows = cursor.fetchall()
                conn.close()
                
                detections = []
                for row in rows:
                    detections.append({
                        'timestamp': row[0],
                        'pest_count': row[1],
                        'confidence': row[2],
                        'image_paths': json.loads(row[3]) if row[3] else []
                    })
                
                return detections
                
        except Exception as e:
            self.logger.error(f"Error getting recent detections: {e}")
            return []
    
    def get_recent_spray_events(self, limit: int = 10) -> List[Dict]:
        """Get recent spray events."""
        try:
            with self.lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT timestamp, pest_count, confidence, spray_duration
                    FROM spray_events
                    ORDER BY timestamp DESC
                    LIMIT ?
                ''', (limit,))
                
                rows = cursor.fetchall()
                conn.close()
                
                spray_events = []
                for row in rows:
                    spray_events.append({
                        'timestamp': row[0],
                        'pest_count': row[1],
                        'confidence': row[2],
                        'spray_duration': row[3]
                    })
                
                return spray_events
                
        except Exception as e:
            self.logger.error(f"Error getting recent spray events: {e}")
            return []
    
    def get_detection_stats(self, days: int = 7) -> Dict:
        """Get detection statistics for the specified number of days."""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            
            with self.lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                # Get total detections
                cursor.execute('''
                    SELECT COUNT(*) FROM detection_events
                    WHERE timestamp >= ?
                ''', (cutoff_date.isoformat(),))
                total_detections = cursor.fetchone()[0]
                
                # Get total pests detected
                cursor.execute('''
                    SELECT SUM(pest_count) FROM detection_events
                    WHERE timestamp >= ?
                ''', (cutoff_date.isoformat(),))
                total_pests = cursor.fetchone()[0] or 0
                
                # Get average confidence
                cursor.execute('''
                    SELECT AVG(confidence) FROM detection_events
                    WHERE timestamp >= ?
                ''', (cutoff_date.isoformat(),))
                avg_confidence = cursor.fetchone()[0] or 0
                
                # Get detections by day
                cursor.execute('''
                    SELECT DATE(timestamp) as date, COUNT(*) as count
                    FROM detection_events
                    WHERE timestamp >= ?
                    GROUP BY DATE(timestamp)
                    ORDER BY date
                ''', (cutoff_date.isoformat(),))
                daily_detections = cursor.fetchall()
                
                conn.close()
                
                return {
                    'total_detections': total_detections,
                    'total_pests': total_pests,
                    'average_confidence': round(avg_confidence, 2),
                    'daily_detections': [{'date': row[0], 'count': row[1]} for row in daily_detections],
                    'period_days': days
                }
                
        except Exception as e:
            self.logger.error(f"Error getting detection stats: {e}")
            return {}
    
    def get_spray_stats(self, days: int = 7) -> Dict:
        """Get spray statistics for the specified number of days."""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            
            with self.lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                # Get total sprays
                cursor.execute('''
                    SELECT COUNT(*) FROM spray_events
                    WHERE timestamp >= ?
                ''', (cutoff_date.isoformat(),))
                total_sprays = cursor.fetchone()[0]
                
                # Get total spray duration
                cursor.execute('''
                    SELECT SUM(spray_duration) FROM spray_events
                    WHERE timestamp >= ?
                ''', (cutoff_date.isoformat(),))
                total_duration = cursor.fetchone()[0] or 0
                
                # Get sprays by day
                cursor.execute('''
                    SELECT DATE(timestamp) as date, COUNT(*) as count
                    FROM spray_events
                    WHERE timestamp >= ?
                    GROUP BY DATE(timestamp)
                    ORDER BY date
                ''', (cutoff_date.isoformat(),))
                daily_sprays = cursor.fetchall()
                
                conn.close()
                
                return {
                    'total_sprays': total_sprays,
                    'total_duration': round(total_duration, 2),
                    'daily_sprays': [{'date': row[0], 'count': row[1]} for row in daily_sprays],
                    'period_days': days
                }
                
        except Exception as e:
            self.logger.error(f"Error getting spray stats: {e}")
            return {}
    
    def cleanup_old_data(self, days: int = None):
        """Clean up old data from the database."""
        try:
            if days is None:
                days = self.config.MAX_STORAGE_DAYS
            
            cutoff_date = datetime.now() - timedelta(days=days)
            
            with self.lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                # Clean up old detection events
                cursor.execute('''
                    DELETE FROM detection_events
                    WHERE timestamp < ?
                ''', (cutoff_date.isoformat(),))
                deleted_detections = cursor.rowcount
                
                # Clean up old spray events
                cursor.execute('''
                    DELETE FROM spray_events
                    WHERE timestamp < ?
                ''', (cutoff_date.isoformat(),))
                deleted_sprays = cursor.rowcount
                
                # Clean up old system logs (keep more recent ones)
                log_cutoff = datetime.now() - timedelta(days=days//2)
                cursor.execute('''
                    DELETE FROM system_logs
                    WHERE timestamp < ?
                ''', (log_cutoff.isoformat(),))
                deleted_logs = cursor.rowcount
                
                conn.commit()
                conn.close()
                
                self.logger.info(f"Cleaned up old data: {deleted_detections} detections, "
                               f"{deleted_sprays} sprays, {deleted_logs} logs")
                
        except Exception as e:
            self.logger.error(f"Error cleaning up old data: {e}")
    
    def export_data(self, start_date: datetime, end_date: datetime, 
                   output_path: Path) -> bool:
        """Export data to JSON file."""
        try:
            with self.lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                # Get detection events
                cursor.execute('''
                    SELECT * FROM detection_events
                    WHERE timestamp >= ? AND timestamp <= ?
                    ORDER BY timestamp
                ''', (start_date.isoformat(), end_date.isoformat()))
                detections = cursor.fetchall()
                
                # Get spray events
                cursor.execute('''
                    SELECT * FROM spray_events
                    WHERE timestamp >= ? AND timestamp <= ?
                    ORDER BY timestamp
                ''', (start_date.isoformat(), end_date.isoformat()))
                sprays = cursor.fetchall()
                
                # Get system logs
                cursor.execute('''
                    SELECT * FROM system_logs
                    WHERE timestamp >= ? AND timestamp <= ?
                    ORDER BY timestamp
                ''', (start_date.isoformat(), end_date.isoformat()))
                logs = cursor.fetchall()
                
                conn.close()
                
                # Create export data
                export_data = {
                    'export_info': {
                        'start_date': start_date.isoformat(),
                        'end_date': end_date.isoformat(),
                        'export_timestamp': datetime.now().isoformat()
                    },
                    'detection_events': detections,
                    'spray_events': sprays,
                    'system_logs': logs
                }
                
                # Write to file
                with open(output_path, 'w') as f:
                    json.dump(export_data, f, indent=2)
                
                self.logger.info(f"Data exported to {output_path}")
                return True
                
        except Exception as e:
            self.logger.error(f"Error exporting data: {e}")
            return False
    
    def get_database_stats(self) -> Dict:
        """Get database statistics."""
        try:
            with self.lock:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                # Get table counts
                cursor.execute('SELECT COUNT(*) FROM detection_events')
                detection_count = cursor.fetchone()[0]
                
                cursor.execute('SELECT COUNT(*) FROM spray_events')
                spray_count = cursor.fetchone()[0]
                
                cursor.execute('SELECT COUNT(*) FROM system_logs')
                log_count = cursor.fetchone()[0]
                
                # Get database size
                db_size = self.db_path.stat().st_size
                
                conn.close()
                
                return {
                    'detection_events': detection_count,
                    'spray_events': spray_count,
                    'system_logs': log_count,
                    'database_size_mb': round(db_size / (1024 * 1024), 2)
                }
                
        except Exception as e:
            self.logger.error(f"Error getting database stats: {e}")
            return {}







































