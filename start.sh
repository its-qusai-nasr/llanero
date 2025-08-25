#!/bin/bash
# Llanero Library Management App - Startup Script

echo "🚀 Starting Llanero Library Management App..."

# Activate virtual environment
source venv/bin/activate

# Set environment variables
export FLASK_APP=run.py
export FLASK_ENV=development
export SECRET_KEY=llanero-dev-secret-2024
export DATABASE_URL=sqlite:///llanero.db

# Check if database exists, if not create it
if [ ! -f "llanero.db" ]; then
    echo "📚 Database not found. Initializing..."
    flask init-db
    flask sample-data
    echo "✅ Database initialized with sample data"
fi

echo "🌐 Starting Flask development server..."
echo "📱 Access your app at: http://localhost:5000"
echo "📱 Or at: http://127.0.0.1:5000"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Start the Flask development server
python run.py
