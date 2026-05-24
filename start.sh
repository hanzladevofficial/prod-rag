#!/bin/bash

# Quick Start Guide for RAG System

echo "🚀 RAG System - Quick Start"
echo "======================================"
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

echo "✅ Docker and Docker Compose are installed"
echo ""

# Check .env file
if [ ! -f ".env" ]; then
    echo "⚠️  .env file not found. Creating from example..."
    cp .env.example .env
    echo "✅ .env file created. You can edit it if needed."
else
    echo "✅ .env file exists"
fi

echo ""
echo "📦 Starting services with Docker Compose..."
echo "This will start:"
echo "  • FastAPI Backend (http://localhost:8000)"
echo "  • Streamlit Frontend (http://localhost:8501)"
echo "  • Inngest Dev (http://localhost:8288)"
echo "  • Qdrant Vector DB (http://localhost:6333)"
echo "  • Ollama LLM Server (http://localhost:11434)"
echo ""

docker-compose up -d

echo ""
echo "⏳ Waiting for services to start..."
sleep 10

# Check if services are running
echo ""
echo "🔍 Checking service status..."
echo ""

# Function to check endpoint
check_endpoint() {
    local url=$1
    local name=$2
    if curl -s "$url" > /dev/null 2>&1; then
        echo "✅ $name is running"
    else
        echo "⏳ $name is starting (may take a few seconds)..."
    fi
}

check_endpoint "http://localhost:8000/docs" "FastAPI Backend"
check_endpoint "http://localhost:8501" "Streamlit Frontend"
check_endpoint "http://localhost:8288" "Inngest Dev"
check_endpoint "http://localhost:6333/health" "Qdrant"
check_endpoint "http://localhost:11434/api/tags" "Ollama"

echo ""
echo "✨ Services are starting!"
echo ""
echo "📋 Access the application:"
echo "  • Frontend: http://localhost:8501"
echo "  • API Docs: http://localhost:8000/docs"
echo "  • Inngest Dev: http://localhost:8288"
echo ""
echo "⏱️  Note: First startup may take 2-5 minutes as Ollama pulls models."
echo ""
echo "📖 View logs with: docker-compose logs -f [service_name]"
echo "🛑 Stop services with: docker-compose down"
echo ""
