#!/usr/bin/env python3
"""
Local Backup Rotation System for Llanero Library Management App

This module handles automated local backup creation and rotation.
It maintains the last N backups as specified in the environment configuration,
keeping them forever (no age-based deletion, only count-based rotation).
"""

import os
import sys
import shutil
import glob
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import logging

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import current_app
from app import create_app, db


class LocalBackupRotationManager:
    """Manages local backup creation and rotation"""
    
    def __init__(self, app=None):
        self.app = app
        self.backup_dir = None
        self.retention_count = 5
        
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize with Flask app context"""
        self.app = app
        
        # Get configuration from environment
        self.backup_dir = os.getenv('LOCAL_BACKUP_DIR', 'backups')
        self.retention_count = int(os.getenv('LOCAL_BACKUP_RETENTION_COUNT', 5))
        
        # Ensure backup directory is absolute path
        if not os.path.isabs(self.backup_dir):
            # Make it relative to the project root (parent of app directory)
            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self.backup_dir = os.path.join(project_root, self.backup_dir)
        
        # Create backup directory if it doesn't exist
        self._ensure_backup_directory()
    
    def _ensure_backup_directory(self):
        """Create backup directory if it doesn't exist"""
        try:
            os.makedirs(self.backup_dir, exist_ok=True)
            logging.info(f"Backup directory ready: {self.backup_dir}")
        except Exception as e:
            logging.error(f"Failed to create backup directory: {e}")
            raise
    
    def get_database_path(self):
        """Get the current database file path"""
        database_uri = current_app.config['SQLALCHEMY_DATABASE_URI']
        if database_uri.startswith('sqlite:///'):
            # Remove 'sqlite:///' prefix and get absolute path
            db_filename = database_uri[10:]  # Remove 'sqlite:///'
            if not os.path.isabs(db_filename):
                # Relative path - join with instance folder
                db_path = os.path.join(current_app.instance_path, db_filename)
            else:
                db_path = db_filename
        else:
            raise ValueError('Local backup functionality only supports SQLite databases')
        
        return db_path

    def create_backup(self) -> Optional[str]:
        """Create a local database backup file"""
        try:
            # Get database path
            db_path = self.get_database_path()
            if not os.path.exists(db_path):
                logging.error("Database file not found")
                return None
            
            # Create timestamped backup filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_filename = f'llanero_backup_{timestamp}.db'
            backup_path = os.path.join(self.backup_dir, backup_filename)
            
            # Copy database to backup location
            shutil.copy2(db_path, backup_path)
            
            logging.info(f"Local backup created: {backup_path}")
            return backup_path
            
        except Exception as e:
            logging.error(f"Failed to create local backup: {e}")
            return None
    
    def list_local_backups(self) -> List[Dict]:
        """List existing local backup files, sorted by creation time (newest first)"""
        try:
            backup_pattern = os.path.join(self.backup_dir, 'llanero_backup_*.db')
            backup_files = glob.glob(backup_pattern)
            
            backups = []
            for file_path in backup_files:
                try:
                    stat = os.stat(file_path)
                    backups.append({
                        'path': file_path,
                        'name': os.path.basename(file_path),
                        'created_time': datetime.fromtimestamp(stat.st_ctime),
                        'modified_time': datetime.fromtimestamp(stat.st_mtime),
                        'size': stat.st_size
                    })
                except Exception as e:
                    logging.warning(f"Error reading backup file stats {file_path}: {e}")
            
            # Sort by creation time (newest first)
            backups.sort(key=lambda x: x['created_time'], reverse=True)
            
            logging.info(f"Found {len(backups)} local backup files")
            return backups
            
        except Exception as e:
            logging.error(f"Failed to list local backups: {e}")
            return []
    
    def delete_old_backups(self):
        """Delete old backups beyond retention limit (keep most recent N backups)"""
        try:
            backups = self.list_local_backups()
            
            if len(backups) <= self.retention_count:
                logging.info(f"Only {len(backups)} backups found, no cleanup needed")
                return
            
            # Delete old backups (keep the most recent ones)
            old_backups = backups[self.retention_count:]
            
            for backup in old_backups:
                file_path = backup['path']
                filename = backup['name']
                
                try:
                    os.remove(file_path)
                    logging.info(f"Deleted old local backup: {filename}")
                except Exception as e:
                    logging.error(f"Failed to delete old backup {filename}: {e}")
            
            logging.info(f"Local cleanup completed. Deleted {len(old_backups)} old backups")
            
        except Exception as e:
            logging.error(f"Failed to cleanup old local backups: {e}")
    
    def rotate_backups(self) -> bool:
        """Perform complete local backup rotation process"""
        try:
            logging.info("Starting local backup rotation process...")
            
            # Ensure backup directory exists
            self._ensure_backup_directory()
            
            # Create new backup
            backup_path = self.create_backup()
            if not backup_path:
                return False
            
            # Clean up old backups (maintain rotation)
            self.delete_old_backups()
            
            logging.info("Local backup rotation completed successfully")
            return True
            
        except Exception as e:
            logging.error(f"Local backup rotation failed: {e}")
            return False

    def get_backup_stats(self) -> Dict:
        """Get statistics about local backups"""
        try:
            backups = self.list_local_backups()
            
            if not backups:
                return {
                    'count': 0,
                    'total_size': 0,
                    'oldest_backup': None,
                    'newest_backup': None,
                    'backup_dir': self.backup_dir
                }
            
            total_size = sum(backup['size'] for backup in backups)
            oldest = min(backups, key=lambda x: x['created_time'])
            newest = max(backups, key=lambda x: x['created_time'])
            
            return {
                'count': len(backups),
                'total_size': total_size,
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'oldest_backup': {
                    'name': oldest['name'],
                    'created_time': oldest['created_time'].isoformat(),
                    'size_mb': round(oldest['size'] / (1024 * 1024), 2)
                },
                'newest_backup': {
                    'name': newest['name'],
                    'created_time': newest['created_time'].isoformat(),
                    'size_mb': round(newest['size'] / (1024 * 1024), 2)
                },
                'backup_dir': self.backup_dir,
                'retention_count': self.retention_count
            }
            
        except Exception as e:
            logging.error(f"Failed to get backup stats: {e}")
            return {
                'count': 0,
                'total_size': 0,
                'error': str(e),
                'backup_dir': self.backup_dir
            }


def main():
    """Main function for standalone execution"""
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    try:
        # Create Flask app instance
        app = create_app()
        
        with app.app_context():
            # Initialize local backup manager
            backup_manager = LocalBackupRotationManager(app)
            
            # Perform backup rotation
            success = backup_manager.rotate_backups()
            
            if success:
                # Show backup statistics
                stats = backup_manager.get_backup_stats()
                print(f"\n✅ Local backup rotation completed successfully!")
                print(f"📊 Backup Statistics:")
                print(f"   • Total backups: {stats['count']}")
                print(f"   • Total size: {stats.get('total_size_mb', 0)} MB")
                print(f"   • Backup directory: {stats['backup_dir']}")
                print(f"   • Retention count: {stats['retention_count']}")
                
                if stats.get('newest_backup'):
                    print(f"   • Latest backup: {stats['newest_backup']['name']}")
            
            return success
            
    except Exception as e:
        logging.error(f"Main execution failed: {e}")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
