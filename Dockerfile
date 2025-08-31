# Use Python 3.11 slim image as base
FROM python:3.11-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN useradd -m -u 1000 llanero && \
    mkdir -p /app /app/logs /app/backups /app/instance && \
    chown -R llanero:llanero /app

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY --chown=llanero:llanero . .

# Create necessary directories with proper permissions
RUN mkdir -p /app/logs /app/backups /app/instance /app/uploads && \
    chown -R llanero:llanero /app && \
    chmod -R 755 /app/logs /app/backups /app/instance /app/uploads

# Switch to non-root user
USER llanero

# Create volumes for persistent data
VOLUME ["/app/instance", "/app/backups", "/app/logs", "/app/uploads"]

# Expose the application port
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:5000/ || exit 1

# Use the entrypoint script for initialization
COPY docker-entrypoint.sh /usr/local/bin/
USER root
RUN chmod +x /usr/local/bin/docker-entrypoint.sh
USER llanero

ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "--timeout", "120", "run:app"]
