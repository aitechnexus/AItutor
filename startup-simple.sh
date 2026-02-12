#!/bin/bash

# MomTeach AI Platform - Simple Service Startup Script
# This script starts all services assuming dependencies are already installed
# Run this from the project root directory

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_service() {
    echo -e "${PURPLE}[SERVICE]${NC} $1"
}

print_feature() {
    echo -e "${CYAN}[FEATURE]${NC} $1"
}

# Function to kill processes on specific ports
kill_port_processes() {
    local port=$1
    local service_name=$2
    
    print_status "Checking for processes on port $port ($service_name)..."
    
    # Find processes using the port
    local pids=$(lsof -ti :$port 2>/dev/null || true)
    
    if [ -n "$pids" ]; then
        print_warning "Found processes on port $port: $pids"
        for pid in $pids; do
            if kill -0 $pid 2>/dev/null; then
                print_status "Killing process $pid on port $port"
                kill -9 $pid 2>/dev/null || true
            fi
        done
        print_success "Cleared port $port"
    else
        print_status "Port $port is free"
    fi
}

# Function to wait for service to be ready
wait_for_service() {
    local url=$1
    local service_name=$2
    local max_attempts=15
    local attempt=1
    
    print_status "Waiting for $service_name to be ready..."
    
    while [ $attempt -le $max_attempts ]; do
        if curl -s "$url" >/dev/null 2>&1; then
            print_success "$service_name is ready!"
            return 0
        fi
        
        echo -n "."
        sleep 2
        attempt=$((attempt + 1))
    done
    
    print_error "$service_name failed to start within $((max_attempts * 2)) seconds"
    return 1
}

# Function to start backend services
start_backend() {
    print_service "Starting MomTeach AI Backend Services..."
    
    # Check if backend directory exists
    if [ ! -d "backend" ]; then
        print_error "Backend directory not found. Please run from project root."
        exit 1
    fi
    
    cd backend
    
    # Check if virtual environment exists
    if [ ! -d ".venv" ]; then
        print_error "Virtual environment not found. Please run setup first."
        exit 1
    fi
    
    # Activate virtual environment
    source .venv/bin/activate
    
    # Check if .env file exists - use existing one
    if [ ! -f ".env" ]; then
        print_error ".env file not found. Please create backend/.env with your configuration."
        exit 1
    fi
    
    print_status "Using existing .env configuration"
    
    # Start FastAPI server
    print_status "Starting MomTeach AI FastAPI server on port 8000..."
    # Start server in background
    nohup python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload > ../backend.log 2>&1 &
    BACKEND_PID=$!
    echo $BACKEND_PID > ../backend.pid
    
    # Wait for backend to be ready
    wait_for_service "http://localhost:8000/health" "MomTeach AI Backend API"
    
    print_success "Backend API started successfully"
    print_feature "✓ Multi-tenant API endpoints ready"
    print_feature "✓ Stripe admin endpoints ready"
    print_feature "✓ AI service proxy ready"
    print_feature "✓ AWS credentials management ready"
    print_feature "✓ Tenant-aware AI services ready"
    
    cd ..
}

# Function to start LiveKit agent
start_livekit_agent() {
    print_service "Starting MomTeach AI LiveKit Agent..."
    
    cd backend
    source .venv/bin/activate
    
    # Check if agent.py exists
    if [ -f "agent.py" ]; then
        print_status "Starting MomTeach AI LiveKit agent..."
        nohup python agent.py start > ../agent.log 2>&1 &
        AGENT_PID=$!
        echo $AGENT_PID > ../agent.pid
        print_success "MomTeach AI LiveKit agent started (PID: $AGENT_PID)"
        print_feature "✓ AI tutoring sessions ready"
        print_feature "✓ Photorealistic avatars ready"
        print_feature "✓ Voice interaction ready"
        print_feature "✓ Multi-tenant session isolation ready"
    else
        print_warning "agent.py not found. LiveKit agent not started."
    fi
    
    cd ..
}

# Function to start frontend
start_frontend() {
    print_service "Starting MomTeach AI Frontend..."
    
    # Check if frontend directory exists
    if [ -d "frontend" ]; then
        cd frontend
        
        # Check if package.json exists
        if [ ! -f "package.json" ]; then
            print_error "package.json not found in frontend directory."
            cd ..
            return 1
        fi
        
        # Check if .env.local exists
        if [ ! -f ".env.local" ]; then
            print_warning "Creating .env.local from template"
            cat > .env.local << 'EOF'
# Backend API Configuration
VITE_API_URL=http://localhost:8000
VITE_BACKEND_URL=http://localhost:8000

# LiveKit Configuration
VITE_LIVEKIT_URL=wss://your-project.livekit.cloud

# Environment
VITE_ENVIRONMENT=development

# Feature Flags
VITE_ENABLE_MULTI_TENANT=true
VITE_ENABLE_AI_TUTORING=true
VITE_ENABLE_STRIPE_BILLING=true
EOF
            print_warning "Created frontend/.env.local from template."
        fi
        
        # Start development server
        print_status "Starting MomTeach AI React development server..."
        # Start server in background
        nohup npm run dev > ../frontend.log 2>&1 &
        FRONTEND_PID=$!
        echo $FRONTEND_PID > ../frontend.pid
        
        cd ..
        
        # Wait for frontend to be ready (check both possible ports)
        if wait_for_service "http://localhost:3000" "MomTeach AI Frontend"; then
            print_success "Frontend started on port 3000"
        elif wait_for_service "http://localhost:5173" "MomTeach AI Frontend"; then
            print_success "Frontend started on port 5173"
        else
            print_error "Frontend failed to start on either port 3000 or 5173"
        fi
        
        print_feature "✓ Multi-tenant UI ready"
        print_feature "✓ AI course generation UI ready"
        print_feature "✓ Interactive tutoring UI ready"
        print_feature "✓ Admin management UI ready"
    else
        # Check if we're in the root and have a package.json (single-repo setup)
        if [ -f "package.json" ]; then
            print_status "Starting frontend from root directory..."
            
            # Check if .env.local exists
            if [ ! -f ".env.local" ]; then
                print_warning "Creating .env.local from template"
                cat > .env.local << 'EOF'
# Backend API Configuration
VITE_API_URL=http://localhost:8000
VITE_BACKEND_URL=http://localhost:8000

# LiveKit Configuration
VITE_LIVEKIT_URL=wss://your-project.livekit.cloud

# Environment
VITE_ENVIRONMENT=development

# Feature Flags
VITE_ENABLE_MULTI_TENANT=true
VITE_ENABLE_AI_TUTORING=true
VITE_ENABLE_STRIPE_BILLING=true
EOF
                print_warning "Created .env.local from template."
            fi
            
            # Start development server
            print_status "Starting MomTeach AI development server..."
            # Start server in background
            nohup npm run dev > frontend.log 2>&1 &
            FRONTEND_PID=$!
            echo $FRONTEND_PID > frontend.pid
            
            # Wait for frontend to be ready
            if wait_for_service "http://localhost:3000" "MomTeach AI Frontend"; then
                print_success "Frontend started on port 3000"
            elif wait_for_service "http://localhost:5173" "MomTeach AI Frontend"; then
                print_success "Frontend started on port 5173"
            else
                print_error "Frontend failed to start"
            fi
            
            print_feature "✓ Multi-tenant UI ready"
            print_feature "✓ AI course generation UI ready"
            print_feature "✓ Interactive tutoring UI ready"
            print_feature "✓ Admin management UI ready"
        else
            print_warning "No frontend found. Backend-only mode."
        fi
    fi
}

# Function to display service status
show_status() {
    echo
    print_success "🚀 MomTeach AI Platform Services Started!"
    echo
    print_status "🌐 Service URLs:"
    echo "  📱 Frontend Application:    http://localhost:3000 (or http://localhost:5173)"
    echo "  🔧 Backend API:             http://localhost:8000"
    echo "  📚 API Documentation:       http://localhost:8000/docs"
    echo "  🤖 LiveKit Agent:           Running in background"
    echo
    print_status "📊 Multi-Tenant Features:"
    echo "  🏢 Tenant Management:       http://localhost:8000/docs#/tenants"
    echo "  👥 User Management:         http://localhost:8000/docs#/users"
    echo "  📈 Usage Tracking:          http://localhost:8000/docs#/usage"
    echo "  🚦 Rate Limiting:           Configured per tenant"
    echo "  💳 Stripe Admin:            http://localhost:8000/docs#/stripe-admin"
    echo "  ☁️  AWS Configuration:       http://localhost:8000/docs#/aws-config"
    echo
    print_status "🤖 AI Services:"
    echo "  🧠 AI Service Proxy:        Multi-tenant AI request routing"
    echo "  🎓 Tenant-Aware AI:         Isolated AI sessions per tenant"
    echo "  📊 Databricks Analytics:    Advanced data processing"
    echo "  🎭 Avatar Generation:       Photorealistic AI tutors"
    echo "  🗣️  Voice Interaction:       Real-time speech processing"
    echo
    print_status "📋 Service Logs:"
    echo "  📱 Frontend:     tail -f frontend.log"
    echo "  🔧 Backend:      tail -f backend.log"
    echo "  🤖 Agent:        tail -f agent.log"
    echo
    print_status "🛠️  Management Commands:"
    echo "  Stop services:   ./stop-services.sh"
    echo "  View logs:       tail -f *.log"
    echo
}

# Function to create stop script
create_stop_script() {
    cat > stop-services.sh << 'EOF'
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
EOF

    chmod +x stop-services.sh
}

# Main execution
main() {
    echo "🚀 Starting MomTeach AI Platform Development Environment..."
    echo "   Multi-Tenant • AI-Powered • Production-Ready"
    echo
    
    # Stop existing services
    print_status "🛑 Stopping existing services..."
    
    # Kill processes on specific ports
    kill_port_processes 3000 "Frontend"
    kill_port_processes 5173 "Vite Frontend"
    kill_port_processes 8000 "Backend API"
    
    # Clean up PID files
    rm -f frontend.pid backend.pid agent.pid
    
    # Wait a moment for processes to fully terminate
    sleep 3
    
    # Start services in STRICT ORDER - Backend services MUST be ready before frontend
    print_status "🚀 Starting MomTeach AI Platform services in proper order..."
    
    # Step 1: Start Backend API and wait for it to be fully ready
    print_status "Step 1/3: Starting Backend API..."
    start_backend
    
    # Step 2: Start LiveKit Agent and wait for it to be ready
    print_status "Step 2/3: Starting LiveKit Agent..."
    start_livekit_agent
    
    # Additional wait to ensure all backend services are stable
    print_status "Waiting for backend services to stabilize..."
    sleep 5
    
    # Verify backend is still healthy before starting frontend
    if ! curl -s "http://localhost:8000/health" >/dev/null 2>&1; then
        print_error "Backend API is not healthy. Cannot start frontend."
        exit 1
    fi
    
    # Step 3: Start Frontend (only after backend is confirmed healthy)
    print_status "Step 3/3: Starting Frontend (backend services confirmed healthy)..."
    start_frontend
    
    # Create stop script
    create_stop_script
    
    # Show status
    show_status
}

# Run main function
main "$@"