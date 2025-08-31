#!/bin/bash

# Llanero Docker Helper Script
# This script provides convenient commands for managing the Docker setup

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to display usage
usage() {
    echo "Llanero Docker Helper Script"
    echo ""
    echo "Usage: $0 [command] [options]"
    echo ""
    echo "Commands:"
    echo "  setup              Initial setup (copy env file, build images)"
    echo "  start              Start all services"
    echo "  start-dev          Start in development mode"
    echo "  start-prod         Start in production mode with nginx"
    echo "  stop               Stop all services"
    echo "  restart            Restart all services"
    echo "  logs [service]     Show logs (optionally for specific service)"
    echo "  shell              Open Flask shell in container"
    echo "  bash               Open bash shell in container"
    echo "  backup             Create manual backup"
    echo "  restore [file]     Restore from backup file"
    echo "  reset-db           Reset database (WARNING: Deletes all data!)"
    echo "  clean              Remove all containers and volumes"
    echo "  status             Show status of all services"
    echo "  test               Run tests in container"
    echo ""
}

# Check if Docker and Docker Compose are installed
check_requirements() {
    if ! command -v docker &> /dev/null; then
        echo -e "${RED}Error: Docker is not installed${NC}"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        echo -e "${RED}Error: Docker Compose is not installed${NC}"
        exit 1
    fi
}

# Setup function
setup() {
    echo -e "${GREEN}Setting up Llanero Docker environment...${NC}"
    
    # Copy env file if it doesn't exist
    if [ ! -f .env ]; then
        echo "Creating .env file from template..."
        cp env.docker.example .env
        echo -e "${YELLOW}Please edit .env file with your configuration${NC}"
    fi
    
    # Build images
    echo "Building Docker images..."
    docker-compose build
    
    echo -e "${GREEN}Setup complete!${NC}"
    echo "Run '$0 start' to start the application"
}

# Start services
start() {
    echo -e "${GREEN}Starting Llanero services...${NC}"
    docker-compose up -d
    echo -e "${GREEN}Services started!${NC}"
    echo "Application available at http://localhost:5000"
}

# Start in development mode
start_dev() {
    echo -e "${GREEN}Starting Llanero in development mode...${NC}"
    docker-compose -f docker-compose.yml -f docker-compose.dev.yml up
}

# Start in production mode
start_prod() {
    echo -e "${GREEN}Starting Llanero in production mode...${NC}"
    docker-compose --profile production --profile with-backup up -d
    echo -e "${GREEN}Production services started!${NC}"
    echo "Application available at http://localhost"
}

# Stop services
stop() {
    echo -e "${YELLOW}Stopping Llanero services...${NC}"
    docker-compose down
    echo -e "${GREEN}Services stopped!${NC}"
}

# Restart services
restart() {
    stop
    start
}

# Show logs
logs() {
    if [ -z "$1" ]; then
        docker-compose logs -f
    else
        docker-compose logs -f "$1"
    fi
}

# Open Flask shell
shell() {
    echo -e "${GREEN}Opening Flask shell...${NC}"
    docker-compose exec llanero flask shell
}

# Open bash shell
bash_shell() {
    echo -e "${GREEN}Opening bash shell...${NC}"
    docker-compose exec llanero /bin/bash
}

# Create backup
backup() {
    echo -e "${GREEN}Creating backup...${NC}"
    docker-compose exec llanero python local_backup_cli.py
    echo -e "${GREEN}Backup created!${NC}"
}

# Restore from backup
restore() {
    if [ -z "$1" ]; then
        echo -e "${RED}Error: Please specify backup file${NC}"
        echo "Usage: $0 restore [backup_file]"
        exit 1
    fi
    
    echo -e "${YELLOW}Warning: This will replace current data!${NC}"
    read -p "Are you sure? (y/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        # Copy backup file to container and restore
        docker cp "$1" llanero_app:/tmp/restore.db
        docker-compose exec llanero bash -c "cp /tmp/restore.db /app/instance/llanero.db"
        echo -e "${GREEN}Database restored!${NC}"
        restart
    fi
}

# Reset database
reset_db() {
    echo -e "${RED}Warning: This will delete all data!${NC}"
    read -p "Are you sure? (y/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        docker-compose exec llanero bash -c "rm -f /app/instance/.initialized /app/instance/*.db"
        restart
        echo -e "${GREEN}Database reset complete!${NC}"
    fi
}

# Clean everything
clean() {
    echo -e "${RED}Warning: This will remove all containers and volumes!${NC}"
    read -p "Are you sure? (y/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        docker-compose down -v
        echo -e "${GREEN}Cleanup complete!${NC}"
    fi
}

# Show status
status() {
    echo -e "${GREEN}Llanero service status:${NC}"
    docker-compose ps
    echo ""
    echo -e "${GREEN}Resource usage:${NC}"
    docker stats --no-stream
}

# Run tests
test() {
    echo -e "${GREEN}Running tests...${NC}"
    docker-compose exec llanero python -m pytest tests/
}

# Main script logic
check_requirements

case "$1" in
    setup)
        setup
        ;;
    start)
        start
        ;;
    start-dev)
        start_dev
        ;;
    start-prod)
        start_prod
        ;;
    stop)
        stop
        ;;
    restart)
        restart
        ;;
    logs)
        logs "$2"
        ;;
    shell)
        shell
        ;;
    bash)
        bash_shell
        ;;
    backup)
        backup
        ;;
    restore)
        restore "$2"
        ;;
    reset-db)
        reset_db
        ;;
    clean)
        clean
        ;;
    status)
        status
        ;;
    test)
        test
        ;;
    *)
        usage
        ;;
esac
