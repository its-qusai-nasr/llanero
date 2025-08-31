#!/bin/bash

echo "🚀 Starting Llanero Library Management App with Docker"
echo "=================================================="

# Create local directories with full permissions (no sudo needed)
echo "📁 Creating local directories..."
mkdir -p instance backups logs uploads
chmod -R 777 instance backups logs uploads

# Copy environment file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp env.docker.example .env
    echo "✅ Created .env file - you can edit it later if needed"
fi

# Build the Docker image
echo ""
echo "🔨 Building Docker image..."
docker-compose build --no-cache

# Start the container
echo ""
echo "🏃 Starting container..."
docker-compose up -d

# Wait for the app to be ready
echo ""
echo "⏳ Waiting for app to be ready..."
sleep 5

# Check if it's running
if docker-compose ps | grep -q "Up"; then
    echo ""
    echo "✅ SUCCESS! Llanero is running!"
    echo ""
    echo "🌐 Access the app at: http://localhost:5000"
    echo ""
    echo "📊 To view logs: docker-compose logs -f"
    echo "🛑 To stop: docker-compose down"
else
    echo ""
    echo "❌ ERROR: Container failed to start!"
    echo "Check logs with: docker-compose logs"
    exit 1
fi
