#!/bin/bash
# Test script for Llanero Library Docker container

echo "=== Llanero Library Docker Test Script ==="
echo

# Check if Docker is available
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not available. Please install Docker or enable WSL integration."
    echo "Visit: https://docs.docker.com/desktop/wsl/"
    exit 1
fi

echo "1. Building Docker image..."
docker build -t llanero-library . || { echo "Build failed"; exit 1; }

echo
echo "2. Creating test container..."
# Run container with test environment variables
docker run -d \
    --name llanero-test \
    -p 8000:8000 \
    -e SECRET_KEY=test-secret-key \
    -e FLASK_ENV=production \
    llanero-library || { echo "Container start failed"; exit 1; }

echo
echo "3. Waiting for container to start..."
sleep 5

echo
echo "4. Checking container health..."
docker ps | grep llanero-test || { echo "Container not running"; docker logs llanero-test; exit 1; }

echo
echo "5. Testing HTTP endpoint..."
curl -f http://localhost:8000/ || { 
    echo "HTTP test failed. Container logs:"; 
    docker logs llanero-test; 
    docker stop llanero-test; 
    docker rm llanero-test; 
    exit 1; 
}

echo
echo "6. Container logs:"
docker logs llanero-test

echo
echo "=== Test successful! ==="
echo "The app is running at http://localhost:8000"
echo
echo "To stop the test container:"
echo "  docker stop llanero-test && docker rm llanero-test"
echo
echo "To run with docker-compose:"
echo "  docker-compose up -d"
