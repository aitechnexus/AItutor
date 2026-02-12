#!/bin/bash

# MomTeach AI Platform - Service Stop Script

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_status "🛑 Stopping MomTeach AI Platform services..."

# Stop frontend
if [ -f "frontend.pid" ]; then
    FRONTEND_PID=$(cat frontend.pid)
    if kill -0 $FRONTEND_PID 2>/dev/null; then
        kill $FRONTEND_PID
        print_success "Frontend stopped (PID: $FRONTEND_PID)"
    fi
    rm -f frontend.pid
fi

# Stop backend
if [ -f "backend.pid" ]; then
    BACKEND_PID=$(cat backend.pid)
    if kill -0 $BACKEND_PID 2>/dev/null; then
        kill $BACKEND_PID
        print_success "Backend API stopped (PID: $BACKEND_PID)"
    fi
    rm -f backend.pid
fi

# Stop agent
if [ -f "agent.pid" ]; then
    AGENT_PID=$(cat agent.pid)
    if kill -0 $AGENT_PID 2>/dev/null; then
        kill $AGENT_PID
        print_success "LiveKit agent stopped (PID: $AGENT_PID)"
    fi
    rm -f agent.pid
fi

# Kill any remaining processes on our ports
for port in 3000 5173 8000; do
    pids=$(lsof -ti :$port 2>/dev/null || true)
    if [ -n "$pids" ]; then
        echo "Killing processes on port $port: $pids"
        echo $pids | xargs kill -9 2>/dev/null || true
    fi
done

print_success "🎯 All MomTeach AI Platform services stopped!"
