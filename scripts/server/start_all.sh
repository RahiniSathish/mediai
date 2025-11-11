#!/bin/bash
# Complete startup script for Medical AI Platform

echo "🚀 Starting Medical AI Platform..."
echo ""

cd "$(dirname "$0")/.."

# Check virtual environment
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found!"
    echo "Please run: python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt"
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Function to check if port is in use
check_port() {
    lsof -i :$1 > /dev/null 2>&1
}

# Start Backend
echo "📡 Starting Backend API..."
if check_port 8000; then
    echo "   ✅ Backend already running on port 8000"
else
    echo "   🚀 Starting backend..."
    uvicorn backend.main:app --reload > backend.log 2>&1 &
    BACKEND_PID=$!
    echo "   ✅ Backend started (PID: $BACKEND_PID)"
    echo "   📝 Logs: backend.log"
    sleep 3
    
    # Verify backend started
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo "   ✅ Backend is responding!"
    else
        echo "   ⚠️  Backend may still be starting... check backend.log"
    fi
fi

echo ""
echo "🌐 Starting Frontend..."
if check_port 8501; then
    echo "   ⚠️  Port 8501 already in use"
    echo "   💡 Streamlit may already be running"
    echo "   📍 Try: http://localhost:8501"
else
    echo "   🚀 Starting Streamlit..."
    streamlit run frontend/app.py --server.port 8501 > frontend.log 2>&1 &
    FRONTEND_PID=$!
    echo "   ✅ Frontend started (PID: $FRONTEND_PID)"
    echo "   📝 Logs: frontend.log"
    sleep 2
fi

echo ""
echo "=" * 60
echo "✅ Setup Complete!"
echo "=" * 60
echo ""
echo "📍 URLs:"
echo "   Backend API:  http://localhost:8000"
echo "   Frontend UI:  http://localhost:8501"
echo "   API Docs:     http://localhost:8000/docs"
echo ""
echo "📝 Logs:"
echo "   Backend:  tail -f backend.log"
echo "   Frontend: tail -f frontend.log"
echo ""
echo "🛑 To stop:"
echo "   pkill -f 'uvicorn backend.main'"
echo "   pkill -f 'streamlit run'"
echo ""

