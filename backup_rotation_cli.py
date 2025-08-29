#!/usr/bin/env python3
"""
Backup Rotation CLI Script for Llanero Library Management App

This script can be run standalone or as a cron job to automatically
backup the database to Google Drive and maintain rotation.

Usage:
    python backup_rotation_cli.py [options]

Options:
    --setup     : Show Google Drive setup instructions
    --test      : Test Google Drive connectivity without creating backup
    --force     : Force backup rotation even if Google Drive isn't configured
    --verbose   : Show detailed logging output
    --env       : Specify environment file (default: .env)

Examples:
    python backup_rotation_cli.py --setup
    python backup_rotation_cli.py --test
    python backup_rotation_cli.py --verbose
    python backup_rotation_cli.py --env env.production
"""

import os
import sys
import argparse
import logging
from pathlib import Path
from dotenv import load_dotenv

# Add current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from app.backup_rotation import BackupRotationManager, setup_google_drive_credentials


def setup_logging(verbose=False):
    """Set up logging configuration"""
    level = logging.DEBUG if verbose else logging.INFO
    format_str = '%(asctime)s - %(levelname)s - %(message)s'
    
    logging.basicConfig(
        level=level,
        format=format_str,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('logs/backup_rotation.log') if os.path.exists('logs') else logging.NullHandler()
        ]
    )


def load_environment(env_file):
    """Load environment variables from file"""
    if env_file:
        env_path = env_file
    else:
        # Try common environment files
        for env_name in ['.env', 'env.development', 'env.production']:
            if os.path.exists(env_name):
                env_path = env_name
                break
        else:
            env_path = '.env'
    
    if os.path.exists(env_path):
        load_dotenv(env_path)
        print(f"✓ Loaded environment from: {env_path}")
        return env_path
    else:
        print(f"⚠ Environment file not found: {env_path}")
        return None


def test_google_drive_connectivity(app):
    """Test Google Drive connectivity without creating backup"""
    print("\n" + "="*60)
    print("Testing Google Drive Connectivity")
    print("="*60)
    
    with app.app_context():
        backup_manager = BackupRotationManager(app)
        
        # Check configuration
        if not backup_manager.folder_id:
            print("❌ Google Drive folder URL not configured")
            print("   Set GOOGLE_DRIVE_BACKUP_FOLDER in your environment file")
            return False
        
        print(f"✓ Google Drive folder ID: {backup_manager.folder_id}")
        print(f"✓ Backup retention count: {backup_manager.retention_count}")
        
        # Check Google Drive service
        if not backup_manager.service:
            print("❌ Google Drive service not authenticated")
            print("   Run --setup to configure Google Drive credentials")
            return False
        
        print("✓ Google Drive service authenticated")
        
        # Test listing backups
        try:
            backups = backup_manager.list_drive_backups()
            print(f"✓ Found {len(backups)} existing backups in Google Drive")
            
            if backups:
                print("\nCurrent backups:")
                for i, backup in enumerate(backups[:3], 1):  # Show first 3
                    created = backup.get('createdTime', 'Unknown')
                    size = backup.get('size', 'Unknown')
                    print(f"  {i}. {backup['name']} ({created}) - {size} bytes")
                
                if len(backups) > 3:
                    print(f"  ... and {len(backups) - 3} more")
            
            return True
            
        except Exception as e:
            print(f"❌ Error accessing Google Drive: {e}")
            return False


def run_backup_rotation(app, force=False):
    """Run the backup rotation process"""
    print("\n" + "="*60)
    print("Running Backup Rotation")
    print("="*60)
    
    with app.app_context():
        backup_manager = BackupRotationManager(app)
        
        # Pre-flight checks
        if not backup_manager.folder_id and not force:
            print("❌ Google Drive folder URL not configured")
            print("   Use --force to create local backup only")
            return False
        
        if not backup_manager.service and not force:
            print("❌ Google Drive service not authenticated")
            print("   Run --setup to configure Google Drive credentials")
            print("   Use --force to create local backup only")
            return False
        
        # Run backup rotation
        print("🔄 Starting backup rotation...")
        success = backup_manager.rotate_backups()
        
        if success:
            print("✅ Backup rotation completed successfully!")
            
            # Show updated backup list
            if backup_manager.service:
                backups = backup_manager.list_drive_backups()
                print(f"📊 Total backups in Google Drive: {len(backups)}")
            
            return True
        else:
            print("❌ Backup rotation failed")
            return False


def show_status(app):
    """Show current backup status"""
    print("\n" + "="*60)
    print("Backup Status")
    print("="*60)
    
    with app.app_context():
        backup_manager = BackupRotationManager(app)
        
        # Configuration status
        print(f"Google Drive Folder ID: {backup_manager.folder_id or 'Not configured'}")
        print(f"Backup Retention Count: {backup_manager.retention_count}")
        print(f"Google Drive Service: {'✓ Authenticated' if backup_manager.service else '❌ Not authenticated'}")
        
        # Current backups
        if backup_manager.service:
            try:
                backups = backup_manager.list_drive_backups()
                print(f"Current Backups: {len(backups)}")
                
                if backups:
                    print("\nRecent backups:")
                    for backup in backups[:5]:  # Show first 5
                        created = backup.get('createdTime', 'Unknown')
                        size_bytes = backup.get('size', 0)
                        
                        # Format size
                        try:
                            size_mb = round(int(size_bytes) / (1024 * 1024), 2)
                            size_str = f"{size_mb} MB"
                        except:
                            size_str = str(size_bytes)
                        
                        print(f"  • {backup['name']} - {created} ({size_str})")
                
            except Exception as e:
                print(f"Error listing backups: {e}")


def main():
    """Main CLI function"""
    parser = argparse.ArgumentParser(
        description='Llanero Library Management App - Backup Rotation CLI',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    parser.add_argument('--setup', action='store_true', 
                       help='Show Google Drive setup instructions')
    parser.add_argument('--test', action='store_true',
                       help='Test Google Drive connectivity')
    parser.add_argument('--force', action='store_true',
                       help='Force backup rotation even if Google Drive not configured')
    parser.add_argument('--verbose', action='store_true',
                       help='Show detailed logging output')
    parser.add_argument('--env', type=str,
                       help='Environment file to load (default: auto-detect)')
    parser.add_argument('--status', action='store_true',
                       help='Show current backup status')
    
    args = parser.parse_args()
    
    # Set up logging
    setup_logging(args.verbose)
    
    # Show setup instructions
    if args.setup:
        setup_google_drive_credentials()
        return 0
    
    # Load environment
    env_file = load_environment(args.env)
    if not env_file and not args.force:
        print("❌ No environment file found. Use --env to specify or --force to continue")
        return 1
    
    try:
        # Create Flask app
        app = create_app()
        
        # Handle different commands
        if args.test:
            success = test_google_drive_connectivity(app)
            return 0 if success else 1
        
        elif args.status:
            show_status(app)
            return 0
        
        else:
            # Default: run backup rotation
            success = run_backup_rotation(app, args.force)
            return 0 if success else 1
            
    except Exception as e:
        logging.error(f"Script execution failed: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
