#!/usr/bin/env python3
"""
Automated Backup Manager for Llanero Library Management App
Handles database backups, rotation, and optional cloud sync
"""
import os
import sys
import shutil
import sqlite3
import logging
import json
from datetime import datetime, timedelta
from pathlib import Path
import zipfile
import hashlib

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Configure logging
log_dir = project_root / 'logs'
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_dir / 'backup.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

class BackupManager:
    def __init__(self, config_path=None):
        """Initialize backup manager with configuration"""
        self.project_root = project_root
        self.config = self.load_config(config_path)
        self.backup_dir = Path(self.config.get('backup_path', 'C:/llanero/backups'))
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
    def load_config(self, config_path=None):
        """Load backup configuration"""
        default_config = {
            'backup_path': 'C:/llanero/backups',
            'retention_days': 30,
            'compression': True,
            'include_logs': False,
            'include_uploads': True,
            'database_path': str(self.project_root / 'instance' / 'llanero.db'),
            'backup_time': '02:00',  # 2 AM
            'max_backup_size_mb': 1000,
            'cloud_backup': {
                'enabled': False,
                'provider': 'google_drive',
                'folder_id': ''
            }
        }
        
        if config_path and Path(config_path).exists():
            with open(config_path, 'r') as f:
                user_config = json.load(f)
                default_config.update(user_config)
        
        return default_config
    
    def create_backup(self):
        """Create a new backup"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_name = f"llanero_backup_{timestamp}"
        backup_path = self.backup_dir / backup_name
        
        try:
            logger.info(f"Starting backup: {backup_name}")
            
            # Create temporary directory for backup contents
            temp_dir = self.backup_dir / f"temp_{timestamp}"
            temp_dir.mkdir(exist_ok=True)
            
            # Backup database
            self._backup_database(temp_dir)
            
            # Backup additional files if configured
            if self.config.get('include_logs'):
                self._backup_logs(temp_dir)
            
            if self.config.get('include_uploads'):
                self._backup_uploads(temp_dir)
            
            # Create backup metadata
            self._create_metadata(temp_dir)
            
            # Compress backup if configured
            if self.config.get('compression'):
                backup_file = f"{backup_path}.zip"
                self._compress_backup(temp_dir, backup_file)
                shutil.rmtree(temp_dir)
                logger.info(f"Backup compressed: {backup_file}")
            else:
                shutil.move(str(temp_dir), str(backup_path))
                backup_file = backup_path
            
            # Verify backup
            if self._verify_backup(backup_file):
                logger.info(f"Backup verified successfully: {backup_file}")
                
                # Upload to cloud if configured
                if self.config['cloud_backup']['enabled']:
                    self._upload_to_cloud(backup_file)
                
                return backup_file
            else:
                logger.error(f"Backup verification failed: {backup_file}")
                os.remove(backup_file)
                return None
                
        except Exception as e:
            logger.error(f"Backup failed: {str(e)}", exc_info=True)
            # Cleanup on failure
            if temp_dir.exists():
                shutil.rmtree(temp_dir)
            return None
    
    def _backup_database(self, backup_dir):
        """Create database backup with integrity check"""
        db_path = Path(self.config['database_path'])
        if not db_path.exists():
            raise FileNotFoundError(f"Database not found: {db_path}")
        
        backup_db_path = backup_dir / 'database' / 'llanero.db'
        backup_db_path.parent.mkdir(exist_ok=True)
        
        # Use SQLite backup API for consistency
        source = sqlite3.connect(str(db_path))
        dest = sqlite3.connect(str(backup_db_path))
        
        with dest:
            source.backup(dest)
        
        source.close()
        dest.close()
        
        # Verify backup
        conn = sqlite3.connect(str(backup_db_path))
        conn.execute("PRAGMA integrity_check")
        conn.close()
        
        logger.info(f"Database backed up: {backup_db_path}")
    
    def _backup_logs(self, backup_dir):
        """Backup log files"""
        logs_dir = self.project_root / 'logs'
        if logs_dir.exists():
            backup_logs_dir = backup_dir / 'logs'
            shutil.copytree(logs_dir, backup_logs_dir)
            logger.info("Logs backed up")
    
    def _backup_uploads(self, backup_dir):
        """Backup uploaded files"""
        uploads_dir = self.project_root / 'app' / 'static' / 'uploads'
        if uploads_dir.exists():
            backup_uploads_dir = backup_dir / 'uploads'
            shutil.copytree(uploads_dir, backup_uploads_dir)
            logger.info("Uploads backed up")
    
    def _create_metadata(self, backup_dir):
        """Create backup metadata file"""
        metadata = {
            'backup_time': datetime.now().isoformat(),
            'app_version': '1.0.0',
            'backup_version': '1.0',
            'system_info': {
                'platform': sys.platform,
                'python_version': sys.version,
                'hostname': os.environ.get('COMPUTERNAME', 'unknown')
            },
            'contents': {
                'database': True,
                'logs': self.config.get('include_logs', False),
                'uploads': self.config.get('include_uploads', False)
            }
        }
        
        metadata_path = backup_dir / 'metadata.json'
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        logger.info("Backup metadata created")
    
    def _compress_backup(self, source_dir, dest_file):
        """Compress backup directory to ZIP file"""
        with zipfile.ZipFile(dest_file, 'w', zipfile.ZIP_DEFLATED) as zf:
            for root, dirs, files in os.walk(source_dir):
                for file in files:
                    file_path = Path(root) / file
                    arcname = file_path.relative_to(source_dir)
                    zf.write(file_path, arcname)
    
    def _verify_backup(self, backup_path):
        """Verify backup integrity"""
        try:
            if str(backup_path).endswith('.zip'):
                # Verify ZIP file
                with zipfile.ZipFile(backup_path, 'r') as zf:
                    corrupt = zf.testzip()
                    if corrupt:
                        logger.error(f"Corrupt file in backup: {corrupt}")
                        return False
                    
                    # Check for required files
                    namelist = zf.namelist()
                    if 'database/llanero.db' not in namelist:
                        logger.error("Database not found in backup")
                        return False
                    
                    if 'metadata.json' not in namelist:
                        logger.error("Metadata not found in backup")
                        return False
            
            return True
            
        except Exception as e:
            logger.error(f"Backup verification failed: {str(e)}")
            return False
    
    def cleanup_old_backups(self):
        """Remove backups older than retention period"""
        retention_days = self.config.get('retention_days', 30)
        cutoff_date = datetime.now() - timedelta(days=retention_days)
        
        removed_count = 0
        total_size = 0
        
        for backup_file in self.backup_dir.glob('llanero_backup_*'):
            try:
                # Parse timestamp from filename
                timestamp_str = backup_file.stem.split('_', 2)[2]
                file_date = datetime.strptime(timestamp_str, '%Y%m%d_%H%M%S')
                
                if file_date < cutoff_date:
                    size = backup_file.stat().st_size
                    backup_file.unlink()
                    removed_count += 1
                    total_size += size
                    logger.info(f"Removed old backup: {backup_file.name}")
                    
            except Exception as e:
                logger.warning(f"Failed to process backup file {backup_file}: {str(e)}")
        
        if removed_count > 0:
            logger.info(f"Cleanup complete: removed {removed_count} backups, freed {total_size / 1024 / 1024:.2f} MB")
    
    def restore_backup(self, backup_path, restore_path=None):
        """Restore from backup file"""
        if not Path(backup_path).exists():
            raise FileNotFoundError(f"Backup not found: {backup_path}")
        
        if restore_path is None:
            restore_path = self.project_root
        
        try:
            logger.info(f"Starting restore from: {backup_path}")
            
            # Create temporary extraction directory
            temp_dir = self.backup_dir / f"restore_temp_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            temp_dir.mkdir(exist_ok=True)
            
            # Extract backup
            if str(backup_path).endswith('.zip'):
                with zipfile.ZipFile(backup_path, 'r') as zf:
                    zf.extractall(temp_dir)
            else:
                shutil.copytree(backup_path, temp_dir)
            
            # Read metadata
            metadata_path = temp_dir / 'metadata.json'
            with open(metadata_path, 'r') as f:
                metadata = json.load(f)
            
            logger.info(f"Restoring backup from: {metadata['backup_time']}")
            
            # Restore database
            source_db = temp_dir / 'database' / 'llanero.db'
            dest_db = Path(restore_path) / 'instance' / 'llanero.db'
            
            # Backup current database before restore
            if dest_db.exists():
                backup_current = dest_db.with_suffix('.db.pre_restore')
                shutil.copy2(dest_db, backup_current)
                logger.info(f"Current database backed up to: {backup_current}")
            
            # Restore database
            dest_db.parent.mkdir(exist_ok=True)
            shutil.copy2(source_db, dest_db)
            logger.info("Database restored")
            
            # Restore other files if present
            if metadata['contents'].get('uploads') and (temp_dir / 'uploads').exists():
                dest_uploads = Path(restore_path) / 'app' / 'static' / 'uploads'
                if dest_uploads.exists():
                    shutil.rmtree(dest_uploads)
                shutil.copytree(temp_dir / 'uploads', dest_uploads)
                logger.info("Uploads restored")
            
            # Cleanup
            shutil.rmtree(temp_dir)
            
            logger.info("Restore completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Restore failed: {str(e)}", exc_info=True)
            if temp_dir.exists():
                shutil.rmtree(temp_dir)
            return False
    
    def list_backups(self):
        """List all available backups"""
        backups = []
        
        for backup_file in sorted(self.backup_dir.glob('llanero_backup_*'), reverse=True):
            try:
                # Parse timestamp
                timestamp_str = backup_file.stem.split('_', 2)[2]
                file_date = datetime.strptime(timestamp_str, '%Y%m%d_%H%M%S')
                
                # Get file info
                stat = backup_file.stat()
                
                backup_info = {
                    'filename': backup_file.name,
                    'path': str(backup_file),
                    'date': file_date.isoformat(),
                    'size_mb': round(stat.st_size / 1024 / 1024, 2),
                    'compressed': backup_file.suffix == '.zip'
                }
                
                backups.append(backup_info)
                
            except Exception as e:
                logger.warning(f"Failed to parse backup file {backup_file}: {str(e)}")
        
        return backups
    
    def _upload_to_cloud(self, backup_file):
        """Upload backup to cloud storage (placeholder for future implementation)"""
        logger.info(f"Cloud backup not implemented yet. Would upload: {backup_file}")
        # TODO: Implement Google Drive, AWS S3, or other cloud storage

def main():
    """Command-line interface for backup manager"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Llanero Backup Manager')
    parser.add_argument('action', choices=['backup', 'restore', 'list', 'cleanup'],
                       help='Action to perform')
    parser.add_argument('--backup-file', help='Backup file for restore operation')
    parser.add_argument('--config', help='Configuration file path')
    
    args = parser.parse_args()
    
    manager = BackupManager(args.config)
    
    if args.action == 'backup':
        backup_file = manager.create_backup()
        if backup_file:
            print(f"Backup created: {backup_file}")
            manager.cleanup_old_backups()
        else:
            print("Backup failed!")
            sys.exit(1)
            
    elif args.action == 'restore':
        if not args.backup_file:
            print("Error: --backup-file required for restore")
            sys.exit(1)
        
        if manager.restore_backup(args.backup_file):
            print("Restore completed successfully")
        else:
            print("Restore failed!")
            sys.exit(1)
            
    elif args.action == 'list':
        backups = manager.list_backups()
        if backups:
            print(f"\nFound {len(backups)} backup(s):\n")
            for backup in backups:
                print(f"  {backup['filename']}")
                print(f"    Date: {backup['date']}")
                print(f"    Size: {backup['size_mb']} MB")
                print(f"    Path: {backup['path']}")
                print()
        else:
            print("No backups found")
            
    elif args.action == 'cleanup':
        manager.cleanup_old_backups()
        print("Cleanup completed")

if __name__ == '__main__':
    main()
