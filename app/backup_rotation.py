#!/usr/bin/env python3
"""
Backup Rotation System for Llanero Library Management App

This module handles automated backup creation and rotation to Google Drive.
It maintains the last N backups as specified in the environment configuration.
"""

import os
import sys
import shutil
import tempfile
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import logging

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    GOOGLE_DRIVE_AVAILABLE = True
except ImportError:
    GOOGLE_DRIVE_AVAILABLE = False
    logging.warning("Google Drive API libraries not available. Install google-api-python-client and google-auth-oauthlib.")

from flask import current_app
from app import create_app, db


class BackupRotationManager:
    """Manages backup creation and rotation to Google Drive"""
    
    # Google Drive API scopes
    SCOPES = ['https://www.googleapis.com/auth/drive.file']
    
    def __init__(self, app=None):
        self.app = app
        self.service = None
        self.folder_id = None
        self.retention_count = 5
        
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize with Flask app context"""
        self.app = app
        
        # Get configuration from environment
        drive_folder_url = os.getenv('GOOGLE_DRIVE_BACKUP_FOLDER', '')
        self.retention_count = int(os.getenv('BACKUP_RETENTION_COUNT', 5))
        
        # Extract folder ID from Google Drive URL
        if drive_folder_url:
            self.folder_id = self._extract_folder_id(drive_folder_url)
        
        # Initialize Google Drive service if available
        if GOOGLE_DRIVE_AVAILABLE and self.folder_id:
            self._init_drive_service()
    
    def _extract_folder_id(self, drive_url: str) -> Optional[str]:
        """Extract Google Drive folder ID from URL"""
        try:
            # Handle different Google Drive URL formats
            if '/folders/' in drive_url:
                return drive_url.split('/folders/')[-1].split('?')[0]
            elif 'id=' in drive_url:
                return drive_url.split('id=')[-1].split('&')[0]
            else:
                logging.error(f"Unable to extract folder ID from URL: {drive_url}")
                return None
        except Exception as e:
            logging.error(f"Error extracting folder ID: {e}")
            return None
    
    def _init_drive_service(self):
        """Initialize Google Drive API service"""
        try:
            creds = None
            token_path = os.path.join(self.app.instance_path, 'google_drive_token.json')
            credentials_path = os.path.join(self.app.instance_path, 'google_drive_credentials.json')
            
            # Load existing token
            if os.path.exists(token_path):
                creds = Credentials.from_authorized_user_file(token_path, self.SCOPES)
            
            # If there are no valid credentials, let the user log in
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    if not os.path.exists(credentials_path):
                        logging.error(f"Google Drive credentials file not found: {credentials_path}")
                        logging.error("Please download OAuth2 credentials from Google Cloud Console and save as google_drive_credentials.json")
                        return
                    
                    flow = InstalledAppFlow.from_client_secrets_file(credentials_path, self.SCOPES)
                    creds = flow.run_local_server(port=0)
                
                # Save credentials for next run
                with open(token_path, 'w') as token:
                    token.write(creds.to_json())
            
            self.service = build('drive', 'v3', credentials=creds)
            logging.info("Google Drive service initialized successfully")
            
        except Exception as e:
            logging.error(f"Failed to initialize Google Drive service: {e}")
            self.service = None
    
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
            raise ValueError('Backup functionality only supports SQLite databases')
        
        return db_path

    def create_backup(self) -> Optional[str]:
        """Create a database backup file"""
        try:
            # Get database path
            db_path = self.get_database_path()
            if not os.path.exists(db_path):
                logging.error("Database file not found")
                return None
            
            # Create timestamped backup filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_filename = f'llanero_backup_{timestamp}.db'
            
            # Create backup in temp directory
            temp_dir = tempfile.gettempdir()
            backup_path = os.path.join(temp_dir, backup_filename)
            
            # Copy database to backup location
            shutil.copy2(db_path, backup_path)
            
            logging.info(f"Backup created: {backup_path}")
            return backup_path
            
        except Exception as e:
            logging.error(f"Failed to create backup: {e}")
            return None
    
    def upload_to_drive(self, backup_path: str) -> Optional[str]:
        """Upload backup file to Google Drive"""
        if not self.service or not self.folder_id:
            logging.error("Google Drive service not available or folder ID missing")
            return None
        
        try:
            filename = os.path.basename(backup_path)
            
            # File metadata
            file_metadata = {
                'name': filename,
                'parents': [self.folder_id]
            }
            
            # Upload file
            media = MediaFileUpload(backup_path, mimetype='application/x-sqlite3')
            file = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id'
            ).execute()
            
            file_id = file.get('id')
            logging.info(f"File uploaded to Google Drive: {filename} (ID: {file_id})")
            return file_id
            
        except Exception as e:
            logging.error(f"Failed to upload to Google Drive: {e}")
            return None
    
    def list_drive_backups(self) -> List[Dict]:
        """List backup files in Google Drive folder"""
        if not self.service or not self.folder_id:
            return []
        
        try:
            # Query for .db files in the backup folder
            query = f"'{self.folder_id}' in parents and name contains 'llanero_backup_' and name contains '.db'"
            
            results = self.service.files().list(
                q=query,
                orderBy='createdTime desc',
                fields="nextPageToken, files(id, name, createdTime, size)"
            ).execute()
            
            files = results.get('files', [])
            logging.info(f"Found {len(files)} backup files in Google Drive")
            return files
            
        except Exception as e:
            logging.error(f"Failed to list Google Drive backups: {e}")
            return []
    
    def delete_old_backups(self):
        """Delete old backups beyond retention limit"""
        if not self.service:
            logging.warning("Google Drive service not available for cleanup")
            return
        
        try:
            backups = self.list_drive_backups()
            
            if len(backups) <= self.retention_count:
                logging.info(f"Only {len(backups)} backups found, no cleanup needed")
                return
            
            # Delete old backups (keep the most recent ones)
            old_backups = backups[self.retention_count:]
            
            for backup in old_backups:
                file_id = backup['id']
                filename = backup['name']
                
                self.service.files().delete(fileId=file_id).execute()
                logging.info(f"Deleted old backup: {filename}")
            
            logging.info(f"Cleanup completed. Deleted {len(old_backups)} old backups")
            
        except Exception as e:
            logging.error(f"Failed to cleanup old backups: {e}")
    
    def rotate_backups(self) -> bool:
        """Perform complete backup rotation process"""
        try:
            logging.info("Starting backup rotation process...")
            
            # Create new backup
            backup_path = self.create_backup()
            if not backup_path:
                return False
            
            # Upload to Google Drive
            file_id = self.upload_to_drive(backup_path)
            
            # Clean up local temp file
            try:
                os.remove(backup_path)
            except Exception as e:
                logging.warning(f"Failed to clean up temp backup file: {e}")
            
            if not file_id:
                return False
            
            # Clean up old backups
            self.delete_old_backups()
            
            logging.info("Backup rotation completed successfully")
            return True
            
        except Exception as e:
            logging.error(f"Backup rotation failed: {e}")
            return False


def setup_google_drive_credentials():
    """Helper function to set up Google Drive credentials"""
    print("\n" + "="*60)
    print("Google Drive Backup Setup")
    print("="*60)
    print("\nTo enable Google Drive backups, you need to:")
    print("1. Go to Google Cloud Console (console.cloud.google.com)")
    print("2. Create a project or select existing project")
    print("3. Enable Google Drive API")
    print("4. Create OAuth2 credentials (Desktop application)")
    print("5. Download the credentials JSON file")
    print("6. Save it as 'instance/google_drive_credentials.json'")
    print("\nAfter setup, run the backup rotation to authenticate.")
    print("="*60)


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
            # Initialize backup manager
            backup_manager = BackupRotationManager(app)
            
            if not GOOGLE_DRIVE_AVAILABLE:
                print("Google Drive libraries not installed.")
                print("Install with: pip install google-api-python-client google-auth-oauthlib")
                return False
            
            if not backup_manager.folder_id:
                print("Google Drive folder URL not configured in environment variables.")
                return False
            
            if not backup_manager.service:
                setup_google_drive_credentials()
                return False
            
            # Perform backup rotation
            success = backup_manager.rotate_backups()
            return success
            
    except Exception as e:
        logging.error(f"Main execution failed: {e}")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
