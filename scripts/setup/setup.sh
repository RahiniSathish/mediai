#!/bin/bash
# Quick start script for Day 1

echo "🚀 Setting up Medical AI Platform..."

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
echo "📦 Installing dependencies..."
pip install -r requirements.txt

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file..."
    cp .env.example .env
    echo "⚠️  Please edit .env and add your OPENAI_API_KEY"
fi

echo "✅ Setup complete!"
echo ""
echo "To start the backend:"
echo "  source venv/bin/activate"
echo "  uvicorn backend.main:app --reload"
echo ""
echo "To start the frontend (in another terminal):"
echo "  source venv/bin/activate"
echo "  streamlit run frontend/app.py"

