#!/bin/bash
# Simple startup script - runs everything you need

cd /data/start/ig-automation

echo "=========================================="
echo "Instagram Automation - Starting..."
echo "=========================================="
echo ""

# Step 1: Start API Server
echo "1. Starting API server (port 5555)..."
nohup .venv/bin/python api_server.py > logs/api_server.log 2>&1 &
sleep 2

# Check if API started
if curl -s http://127.0.0.1:5555/health > /dev/null; then
    echo "   ✅ API server running"
else
    echo "   ❌ API server failed to start"
    exit 1
fi

# Step 2: Start n8n
echo ""
echo "2. Starting n8n (port 5678)..."
cd scripts
bash dev_server.sh
