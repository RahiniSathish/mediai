#!/bin/bash
# Start script for Medical AI Platform

echo "🚀 Starting Medical AI Platform..."
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found!"
    echo "Run: python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt"
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Check if backend is running
if ! curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo "⚠️  Backend not running on port 8000"
    echo "Starting backend in background..."
    uvicorn backend.main:app --reload > backend.log 2>&1 &
    BACKEND_PID=$!
    echo "Backend started (PID: $BACKEND_PID)"
    sleep 3
else
    echo "✅ Backend is already running"
fi

# Start Streamlit frontend
echo ""
echo "Starting Streamlit frontend..."
echo "Frontend will be available at: http://localhost:8501"
echo ""
echo "Press Ctrl+C to stop"
echo ""

streamlit run frontend/app.py --server.port 8501

