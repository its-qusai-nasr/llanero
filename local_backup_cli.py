#!/usr/bin/env python3
"""
Local Backup CLI Script for Llanero Library Management App

This script can be run standalone or as a cron job to automatically
backup the database locally and maintain rotation of the top 5 backups.

The backups are kept forever (no age-based deletion), only rotated based on count.

Usage:
    python local_backup_cli.py [options]

Options:
    --status    : Show current local backup status
    --stats     : Show detailed backup statistics
    --list      : List all current local backups
    --cleanup   : Clean up old backups (manual cleanup)
    --verbose   : Show detailed logging output
    --env       : Specify environment file (default: auto-detect)
    --backup-dir: Override backup directory from environment

Examples:
    python local_backup_cli.py
    python local_backup_cli.py --status
    python local_backup_cli.py --stats --verbose
    python local_backup_cli.py --list
    python local_backup_cli.py --env env.production
    python local_backup_cli.py --backup-dir /path/to/custom/backup/dir

Cron job example (run every 6 hours):
    0 */6 * * * /path/to/python /path/to/local_backup_cli.py >> /path/to/backup.log 2>&1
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
from app.local_backup_rotation import LocalBackupRotationManager


def setup_logging(verbose=False):
    """Set up logging configuration"""
    level = logging.DEBUG if verbose else logging.INFO
    format_str = '%(asctime)s - %(levelname)s - %(message)s'
    
    # Create logs directory if it doesn't exist
    os.makedirs('logs', exist_ok=True)
    
    logging.basicConfig(
        level=level,
        format=format_str,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('logs/local_backup.log')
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


def show_status(app, backup_dir_override=None):
    """Show current local backup status"""
    print("\n" + "="*60)
    print("Local Backup Status")
    print("="*60)
    
    with app.app_context():
        backup_manager = LocalBackupRotationManager(app)
        
        # Override backup directory if specified
        if backup_dir_override:
            backup_manager.backup_dir = backup_dir_override
            backup_manager._ensure_backup_directory()
        
        # Configuration status
        print(f"Backup Directory: {backup_manager.backup_dir}")
        print(f"Backup Retention Count: {backup_manager.retention_count}")
        print(f"Directory Exists: {'✓ Yes' if os.path.exists(backup_manager.backup_dir) else '❌ No'}")
        
        # Get backup stats
        stats = backup_manager.get_backup_stats()
        print(f"Current Backups: {stats['count']}")
        
        if stats.get('error'):
            print(f"❌ Error: {stats['error']}")
            return
        
        if stats['count'] > 0:
            print(f"Total Size: {stats['total_size_mb']} MB")
            print(f"Latest Backup: {stats['newest_backup']['name']}")
            print(f"Oldest Backup: {stats['oldest_backup']['name']}")
        else:
            print("📭 No backups found")


def show_detailed_stats(app, backup_dir_override=None):
    """Show detailed backup statistics"""
    print("\n" + "="*60)
    print("Detailed Local Backup Statistics")
    print("="*60)
    
    with app.app_context():
        backup_manager = LocalBackupRotationManager(app)
        
        # Override backup directory if specified
        if backup_dir_override:
            backup_manager.backup_dir = backup_dir_override
            backup_manager._ensure_backup_directory()
        
        stats = backup_manager.get_backup_stats()
        
        print(f"📁 Backup Directory: {stats['backup_dir']}")
        print(f"🔄 Retention Policy: Keep {stats['retention_count']} most recent backups")
        print(f"📊 Total Backups: {stats['count']}")
        print(f"💾 Total Size: {stats.get('total_size_mb', 0)} MB ({stats.get('total_size', 0)} bytes)")
        
        if stats.get('error'):
            print(f"❌ Error: {stats['error']}")
            return
        
        if stats['count'] > 0:
            print(f"\n📈 Backup Details:")
            print(f"   Latest: {stats['newest_backup']['name']}")
            print(f"           Created: {stats['newest_backup']['created_time']}")
            print(f"           Size: {stats['newest_backup']['size_mb']} MB")
            print(f"   Oldest: {stats['oldest_backup']['name']}")
            print(f"           Created: {stats['oldest_backup']['created_time']}")
            print(f"           Size: {stats['oldest_backup']['size_mb']} MB")
        else:
            print("\n📭 No backups found in directory")


def list_backups(app, backup_dir_override=None):
    """List all current local backups"""
    print("\n" + "="*60)
    print("Current Local Backups")
    print("="*60)
    
    with app.app_context():
        backup_manager = LocalBackupRotationManager(app)
        
        # Override backup directory if specified
        if backup_dir_override:
            backup_manager.backup_dir = backup_dir_override
            backup_manager._ensure_backup_directory()
        
        backups = backup_manager.list_local_backups()
        
        if not backups:
            print("📭 No backups found")
            return
        
        print(f"Found {len(backups)} backup(s) in {backup_manager.backup_dir}:")
        print()
        
        for i, backup in enumerate(backups, 1):
            created = backup['created_time'].strftime('%Y-%m-%d %H:%M:%S')
            size_mb = round(backup['size'] / (1024 * 1024), 2)
            
            status = ""
            if i <= backup_manager.retention_count:
                status = "✓ Kept"
            else:
                status = "⚠ Will be deleted on next rotation"
            
            print(f"  {i:2d}. {backup['name']}")
            print(f"      Created: {created}")
            print(f"      Size: {size_mb} MB")
            print(f"      Status: {status}")
            print()


def run_backup_rotation(app, backup_dir_override=None):
    """Run the local backup rotation process"""
    print("\n" + "="*60)
    print("Running Local Backup Rotation")
    print("="*60)
    
    with app.app_context():
        backup_manager = LocalBackupRotationManager(app)
        
        # Override backup directory if specified
        if backup_dir_override:
            backup_manager.backup_dir = backup_dir_override
            backup_manager._ensure_backup_directory()
        
        print(f"📁 Backup Directory: {backup_manager.backup_dir}")
        print(f"🔄 Retention Policy: Keep {backup_manager.retention_count} most recent backups")
        
        # Run backup rotation
        print("🔄 Starting local backup rotation...")
        success = backup_manager.rotate_backups()
        
        if success:
            print("✅ Local backup rotation completed successfully!")
            
            # Show updated stats
            stats = backup_manager.get_backup_stats()
            print(f"📊 Total backups: {stats['count']}")
            print(f"💾 Total size: {stats.get('total_size_mb', 0)} MB")
            
            if stats.get('newest_backup'):
                print(f"📦 Latest backup: {stats['newest_backup']['name']}")
            
            return True
        else:
            print("❌ Local backup rotation failed")
            return False


def cleanup_old_backups(app, backup_dir_override=None):
    """Manually clean up old backups"""
    print("\n" + "="*60)
    print("Manual Cleanup of Old Backups")
    print("="*60)
    
    with app.app_context():
        backup_manager = LocalBackupRotationManager(app)
        
        # Override backup directory if specified
        if backup_dir_override:
            backup_manager.backup_dir = backup_dir_override
            backup_manager._ensure_backup_directory()
        
        print(f"📁 Backup Directory: {backup_manager.backup_dir}")
        
        # Show current backups
        backups = backup_manager.list_local_backups()
        print(f"📊 Current backups: {len(backups)}")
        
        if len(backups) <= backup_manager.retention_count:
            print("✓ No cleanup needed - backup count within retention limit")
            return True
        
        excess_count = len(backups) - backup_manager.retention_count
        print(f"🗑️  Will delete {excess_count} old backup(s)")
        
        # Perform cleanup
        try:
            backup_manager.delete_old_backups()
            print("✅ Cleanup completed successfully")
            
            # Show updated stats
            updated_backups = backup_manager.list_local_backups()
            print(f"📊 Remaining backups: {len(updated_backups)}")
            
            return True
        except Exception as e:
            print(f"❌ Cleanup failed: {e}")
            return False


def main():
    """Main CLI function"""
    parser = argparse.ArgumentParser(
        description='Llanero Library Management App - Local Backup CLI',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    parser.add_argument('--status', action='store_true', 
                       help='Show current local backup status')
    parser.add_argument('--stats', action='store_true',
                       help='Show detailed backup statistics')
    parser.add_argument('--list', action='store_true',
                       help='List all current local backups')
    parser.add_argument('--cleanup', action='store_true',
                       help='Manually clean up old backups')
    parser.add_argument('--verbose', action='store_true',
                       help='Show detailed logging output')
    parser.add_argument('--env', type=str,
                       help='Environment file to load (default: auto-detect)')
    parser.add_argument('--backup-dir', type=str,
                       help='Override backup directory from environment')
    
    args = parser.parse_args()
    
    # Set up logging
    setup_logging(args.verbose)
    
    # Load environment
    env_file = load_environment(args.env)
    
    try:
        # Create Flask app
        app = create_app()
        
        # Handle different commands
        if args.status:
            show_status(app, args.backup_dir)
            return 0
        
        elif args.stats:
            show_detailed_stats(app, args.backup_dir)
            return 0
        
        elif args.list:
            list_backups(app, args.backup_dir)
            return 0
        
        elif args.cleanup:
            success = cleanup_old_backups(app, args.backup_dir)
            return 0 if success else 1
        
        else:
            # Default: run backup rotation
            success = run_backup_rotation(app, args.backup_dir)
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
