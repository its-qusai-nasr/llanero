# Docker Deployment Guide for Llanero Library

## Quick Start

1. **Prerequisites**
   - Docker Desktop installed with WSL2 integration enabled
   - Or Docker Engine installed on Linux

2. **Build and Run**
   ```bash
   # Using docker-compose (recommended)
   docker-compose up --build -d
   
   # Or manually with docker
   docker build -t llanero-library .
   docker run -d -p 8000:8000 -e SECRET_KEY=your-secret-key llanero-library
   ```

3. **Access the Application**
   - Open http://localhost:8000 in your browser

## Configuration

Create a `.env` file with your production settings:
```bash
SECRET_KEY=your-very-secure-secret-key
LIBRARY_NAME=Llanero Library
DEFAULT_TIMEZONE=UTC+3
DEFAULT_HOURLY_RATE=3500
DEFAULT_WEEKLY_SUBSCRIPTION=100000
DEFAULT_MONTHLY_SUBSCRIPTION=350000
DEFAULT_CURRENCY_SYMBOL=SYP
```

## Container Details

- **Base Image**: Python 3.11 slim
- **Web Server**: Gunicorn with 4 workers
- **Port**: 8000
- **Database**: SQLite stored in /app/data volume
- **Persistent Volumes**:
  - `llanero-data`: Database files
  - `llanero-logs`: Application logs
  - `llanero-backups`: Backup files

## Management Commands

```bash
# View logs
docker-compose logs -f

# Stop the application
docker-compose down

# Stop and remove volumes (WARNING: deletes data)
docker-compose down -v

# Execute Flask CLI commands
docker-compose exec llanero flask init-db
docker-compose exec llanero flask sample-data

# Backup database
docker-compose exec llanero cp /app/data/llanero.db /app/backups/llanero-backup.db
```

## Testing

Run the included test script:
```bash
./test_docker.sh
```

Or validate the setup:
```bash
python3 validate_docker_setup.py
```

## Production Considerations

1. **Security**:
   - Always set a strong SECRET_KEY
   - Consider using environment-specific .env files
   - Enable HTTPS with a reverse proxy (nginx/traefik)

2. **Database**:
   - SQLite is suitable for small to medium deployments
   - For larger deployments, consider PostgreSQL
   - Regular backups are essential

3. **Monitoring**:
   - Check container logs regularly
   - Monitor disk space for volumes
   - Set up health check alerts

## Troubleshooting

- **Container won't start**: Check logs with `docker logs llanero-library`
- **Database errors**: Ensure volume permissions are correct
- **Port conflicts**: Change port mapping in docker-compose.yml
