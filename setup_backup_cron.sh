#!/bin/bash
# =============================================================================
# Local Backup Cron Job Setup Script for Llanero Library Management App
# =============================================================================
# This script sets up automated periodic local backups using cron
# The backups will be rotated to keep only the top 5 most recent ones
# =============================================================================

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKUP_SCRIPT="$SCRIPT_DIR/local_backup_cli.py"
PYTHON_PATH="$(which python3 || which python)"
LOG_FILE="$SCRIPT_DIR/logs/local_backup_cron.log"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}================================================================${NC}"
echo -e "${BLUE}Local Backup Cron Job Setup for Llanero Library Management App${NC}"
echo -e "${BLUE}================================================================${NC}"
echo

# Check if backup script exists
if [ ! -f "$BACKUP_SCRIPT" ]; then
    echo -e "${RED}❌ Error: Backup script not found at $BACKUP_SCRIPT${NC}"
    exit 1
fi

# Check if Python is available
if [ ! -x "$PYTHON_PATH" ]; then
    echo -e "${RED}❌ Error: Python not found in PATH${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Backup script found: $BACKUP_SCRIPT${NC}"
echo -e "${GREEN}✓ Python found: $PYTHON_PATH${NC}"

# Create logs directory if it doesn't exist
mkdir -p "$SCRIPT_DIR/logs"

# Test the backup script
echo
echo -e "${YELLOW}🧪 Testing backup script...${NC}"
if cd "$SCRIPT_DIR" && "$PYTHON_PATH" "$BACKUP_SCRIPT" --status > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Backup script test successful${NC}"
else
    echo -e "${RED}❌ Backup script test failed${NC}"
    echo "   Try running: cd $SCRIPT_DIR && $PYTHON_PATH $BACKUP_SCRIPT --status"
    exit 1
fi

# Cron job options
echo
echo -e "${BLUE}📅 Cron Job Schedule Options:${NC}"
echo "1. Every 6 hours (recommended)"
echo "2. Every 4 hours"
echo "3. Every 12 hours"
echo "4. Daily at 2 AM"
echo "5. Custom schedule"
echo "6. View current cron jobs"
echo "7. Remove existing backup cron job"

read -p "Select an option (1-7): " choice

case $choice in
    1)
        CRON_SCHEDULE="0 */6 * * *"
        CRON_DESCRIPTION="every 6 hours"
        ;;
    2)
        CRON_SCHEDULE="0 */4 * * *"
        CRON_DESCRIPTION="every 4 hours"
        ;;
    3)
        CRON_SCHEDULE="0 */12 * * *"
        CRON_DESCRIPTION="every 12 hours"
        ;;
    4)
        CRON_SCHEDULE="0 2 * * *"
        CRON_DESCRIPTION="daily at 2 AM"
        ;;
    5)
        echo
        echo "Enter custom cron schedule (format: minute hour day month weekday)"
        echo "Examples:"
        echo "  0 */3 * * *  = every 3 hours"
        echo "  30 1 * * *   = daily at 1:30 AM"
        echo "  0 0 */2 * *  = every 2 days at midnight"
        read -p "Enter schedule: " CRON_SCHEDULE
        CRON_DESCRIPTION="custom schedule ($CRON_SCHEDULE)"
        ;;
    6)
        echo
        echo -e "${BLUE}📋 Current cron jobs:${NC}"
        crontab -l 2>/dev/null || echo "No cron jobs found"
        exit 0
        ;;
    7)
        echo
        echo -e "${YELLOW}🗑️  Removing existing backup cron jobs...${NC}"
        # Remove any existing cron jobs containing our backup script
        (crontab -l 2>/dev/null | grep -v "local_backup_cli.py" | crontab -) || true
        echo -e "${GREEN}✓ Backup cron jobs removed${NC}"
        exit 0
        ;;
    *)
        echo -e "${RED}❌ Invalid option${NC}"
        exit 1
        ;;
esac

# Create the cron job command
CRON_COMMAND="cd $SCRIPT_DIR && $PYTHON_PATH $BACKUP_SCRIPT >> $LOG_FILE 2>&1"

echo
echo -e "${BLUE}📝 Cron Job Details:${NC}"
echo "   Schedule: $CRON_SCHEDULE ($CRON_DESCRIPTION)"
echo "   Command: $CRON_COMMAND"
echo "   Log file: $LOG_FILE"

# Confirm before adding
echo
read -p "Add this cron job? (y/N): " confirm
if [[ ! $confirm =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}⏸️  Operation cancelled${NC}"
    exit 0
fi

# Add the cron job
echo
echo -e "${YELLOW}⚙️  Adding cron job...${NC}"

# Remove any existing cron jobs for this script first
(crontab -l 2>/dev/null | grep -v "local_backup_cli.py" | crontab -) || true

# Add the new cron job
(crontab -l 2>/dev/null; echo "$CRON_SCHEDULE $CRON_COMMAND") | crontab -

echo -e "${GREEN}✅ Cron job added successfully!${NC}"

# Show current cron jobs
echo
echo -e "${BLUE}📋 Current cron jobs:${NC}"
crontab -l 2>/dev/null | grep -E "(local_backup|$BACKUP_SCRIPT)" || echo "No backup cron jobs found"

# Final instructions
echo
echo -e "${BLUE}================================================================${NC}"
echo -e "${GREEN}🎉 Local Backup Automation Setup Complete!${NC}"
echo -e "${BLUE}================================================================${NC}"
echo
echo -e "${YELLOW}📋 What happens next:${NC}"
echo "   • Backups will run $CRON_DESCRIPTION"
echo "   • Only the 5 most recent backups will be kept"
echo "   • Backups are stored in: $SCRIPT_DIR/backups/"
echo "   • Logs are written to: $LOG_FILE"
echo
echo -e "${YELLOW}🔧 Useful commands:${NC}"
echo "   • Check backup status: $PYTHON_PATH $BACKUP_SCRIPT --status"
echo "   • List backups: $PYTHON_PATH $BACKUP_SCRIPT --list"
echo "   • View backup stats: $PYTHON_PATH $BACKUP_SCRIPT --stats"
echo "   • View cron log: tail -f $LOG_FILE"
echo "   • Edit cron jobs: crontab -e"
echo
echo -e "${GREEN}✨ Your database is now automatically backed up locally!${NC}"
