#!/bin/bash
# Stop all services

echo "Stopping all services..."

# Kill API server
pkill -f api_server.py
echo "✅ API server stopped"

# Kill n8n
pkill -f n8n
echo "✅ n8n stopped"

echo "All services stopped."
