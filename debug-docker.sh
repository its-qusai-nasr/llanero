#!/bin/bash

echo "🔍 Docker Debug Information"
echo "=========================="

echo ""
echo "📋 Docker version:"
docker --version
docker-compose --version

echo ""
echo "📦 Container status:"
docker-compose ps

echo ""
echo "📁 Local directories:"
ls -la instance/ backups/ logs/ uploads/ 2>/dev/null || echo "Directories not created yet"

echo ""
echo "🗄️  Database files:"
ls -la instance/*.db 2>/dev/null || echo "No database files found"

echo ""
echo "📜 Recent logs:"
docker-compose logs --tail=20

echo ""
echo "🔧 To get a shell inside the container:"
echo "   docker-compose exec llanero /bin/bash"

echo ""
echo "🗄️  To check database directly:"
echo "   docker-compose exec llanero sqlite3 /app/instance/llanero.db '.tables'"
