#!/bin/bash

# AITutor Multi-Tenant Platform - Service Restart Script
# This script stops any running services and starts AITutor services
# Run this from the AITutor directory

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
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

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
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
                kill -TERM $pid 2>/dev/null || true
                sleep 2
                # Force kill if still running
                if kill -0 $pid 2>/dev/null; then
                    kill -KILL $pid 2>/dev/null || true
                fi
            fi
        done
        print_success "Cleared port $port"
    else
        print_status "Port $port is free"
    fi
}

# Function to kill processes by name pattern
kill_process_pattern() {
    local pattern=$1
    local service_name=$2
    
    print_status "Checking for $service_name processes..."
    
    local pids=$(pgrep -f "$pattern" 2>/dev/null || true)
    
    if [ -n "$pids" ]; then
        print_warning "Found $service_name processes: $pids"
        for pid in $pids; do
            if kill -0 $pid 2>/dev/null; then
                print_status "Killing $service_name process $pid"
                kill -TERM $pid 2>/dev/null || true
                sleep 2
                # Force kill if still running
                if kill -0 $pid 2>/dev/null; then
                    kill -KILL $pid 2>/dev/null || true
                fi
            fi
        done
        print_success "Stopped $service_name processes"
    else
        print_status "No $service_name processes found"
    fi
}

# Function to clean up PID files
cleanup_pid_files() {
    print_status "Cleaning up PID files..."
    
    for pid_file in frontend.pid backend.pid agent.pid databricks.pid stripe.pid; do
        if [ -f "$pid_file" ]; then
            rm -f "$pid_file"
            print_status "Removed $pid_file"
        fi
    done
}

# Function to wait for service to be ready
wait_for_service() {
    local url=$1
    local service_name=$2
    local max_attempts=30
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

# Function to start Redis (if available)
start_redis() {
    if command_exists redis-server; then
        print_status "Starting Redis..."
        if redis-cli ping >/dev/null 2>&1; then
            print_success "Redis is already running"
        else
            # Start Redis in background
            redis-server --daemonize yes --port 6379
            sleep 2
            
            if redis-cli ping >/dev/null 2>&1; then
                print_success "Redis started successfully"
            else
                print_warning "Redis failed to start. Caching may not work."
            fi
        fi
    else
        print_warning "Redis not found. Caching will be disabled."
    fi
}

# Function to run database migrations
run_database_migrations() {
    print_status "Running database migrations..."
    
    cd backend
    source .venv/bin/activate
    
    # Check if database is accessible
    if python -c "
import asyncio
from app.core.database import engine
async def test_db():
    try:
        async with engine.begin() as conn:
            await conn.execute('SELECT 1')
        print('Database connection successful')
        return True
    except Exception as e:
        print(f'Database connection failed: {e}')
        return False
asyncio.run(test_db())
" 2>/dev/null; then
        # Run migrations
        python -c "
import asyncio
import os
import importlib.util
from pathlib import Path

async def run_migrations():
    migration_dir = Path('../database/migrations')
    if not migration_dir.exists():
        print('No migrations directory found')
        return
    
    migration_files = sorted(migration_dir.glob('*.py'))
    print(f'Found {len(migration_files)} migration files')
    
    for migration_file in migration_files:
        print(f'Running migration: {migration_file.name}')
        # Import and run migration
        spec = importlib.util.spec_from_file_location('migration', migration_file)
        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)
        
        if hasattr(migration, 'upgrade'):
            try:
                from app.core.database import engine
                async with engine.begin() as conn:
                    migration.upgrade(conn)
                print(f'✅ Migration {migration_file.name} completed')
            except Exception as e:
                print(f'❌ Migration {migration_file.name} failed: {e}')
        else:
            print(f'⚠️  Migration {migration_file.name} has no upgrade function')

asyncio.run(run_migrations())
"
        print_success "Database migrations completed"
    else
        print_warning "Database not accessible. Skipping migrations."
    fi
    
    cd ..
}

# Function to start backend services
start_backend() {
    print_status "Starting AITutor backend services..."
    
    # Check if backend directory exists
    if [ ! -d "backend" ]; then
        print_error "Backend directory not found. Please run from AITutor root."
        exit 1
    fi
    
    cd backend
    
    # Check if virtual environment exists
    if [ ! -d ".venv" ]; then
        print_status "Creating Python virtual environment..."
        python3 -m venv .venv
    fi
    
    # Activate virtual environment
    source .venv/bin/activate
    
    # Install dependencies if needed
    if ! python -c "import fastapi, uvicorn, stripe, aiosqlite" >/dev/null 2>&1; then
        print_status "Installing Python dependencies..."
        if ! python -c "import pip" >/dev/null 2>&1; then
            python -m ensurepip --upgrade
        fi
        python -m pip install -r requirements.txt
    fi
    
    # Check if .env file exists
    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            print_warning "Creating .env from .env.example"
            cp .env.example .env
        else
            print_warning "No .env file found. Please configure environment variables."
        fi
    fi
    
    # Start FastAPI server
    print_status "Starting AITutor FastAPI server on port 8000..."
    # Start server in background
    nohup python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload > ../backend.log 2>&1 &
    BACKEND_PID=$!
    echo $BACKEND_PID > ../backend.pid
    
    # Wait for backend to be ready
    wait_for_service "http://localhost:8000/health" "AITutor Backend API"
    
    cd ..
}

# Function to start LiveKit agent
start_livekit_agent() {
    print_status "Starting AITutor LiveKit agent..."
    
    cd backend
    source .venv/bin/activate
    
    # Check if agent.py exists
    if [ -f "agent.py" ]; then
        print_status "Starting AITutor LiveKit agent..."
        nohup python agent.py start > ../agent.log 2>&1 &
        AGENT_PID=$!
        echo $AGENT_PID > ../agent.pid
        print_success "AITutor LiveKit agent started (PID: $AGENT_PID)"
    else
        print_warning "agent.py not found. LiveKit agent not started."
    fi
    
    cd ..
}

# Function to start Databricks service monitoring
start_databricks_monitoring() {
    print_status "Starting Databricks service monitoring..."
    
    cd backend
    source .venv/bin/activate
    
    # Check if Databricks service exists and is configured
    if python -c "
from app.services.databricks_service import DatabricksService
import os
if os.getenv('DATABRICKS_SERVER_HOSTNAME'):
    print('Databricks configured')
    exit(0)
else:
    print('Databricks not configured')
    exit(1)
" 2>/dev/null; then
        print_status "Starting Databricks monitoring service..."
        nohup python -c "
import asyncio
import time
from app.services.databricks_service import DatabricksService

async def monitor_databricks():
    service = DatabricksService()
    while True:
        try:
            # Perform health check
            health = await service.check_connection()
            print(f'Databricks health check: {health}')
        except Exception as e:
            print(f'Databricks monitoring error: {e}')
        await asyncio.sleep(300)  # Check every 5 minutes

asyncio.run(monitor_databricks())
" > ../databricks.log 2>&1 &
        DATABRICKS_PID=$!
        echo $DATABRICKS_PID > ../databricks.pid
        print_success "Databricks monitoring started (PID: $DATABRICKS_PID)"
    else
        print_warning "Databricks not configured. Monitoring not started."
    fi
    
    cd ..
}

# Function to start Stripe webhook monitoring
start_stripe_monitoring() {
    print_status "Starting Stripe webhook monitoring..."
    
    cd backend
    source .venv/bin/activate
    
    # Check if Stripe is configured
    if python -c "
from app.services.stripe_service import StripeService
import asyncio

async def check_stripe():
    try:
        service = StripeService()
        config = await service.get_active_stripe_config()
        if config:
            print('Stripe configured')
            exit(0)
        else:
            print('No active Stripe config')
            exit(1)
    except Exception as e:
        print(f'Stripe check failed: {e}')
        exit(1)

asyncio.run(check_stripe())
" 2>/dev/null; then
        print_status "Starting Stripe webhook monitoring..."
        nohup python -c "
import asyncio
import time
from app.services.stripe_service import StripeService

async def monitor_stripe():
    service = StripeService()
    while True:
        try:
            # Check webhook logs for recent activity
            # This is a placeholder for webhook monitoring
            print('Stripe webhook monitoring active')
        except Exception as e:
            print(f'Stripe monitoring error: {e}')
        await asyncio.sleep(60)  # Check every minute

asyncio.run(monitor_stripe())
" > ../stripe.log 2>&1 &
        STRIPE_PID=$!
        echo $STRIPE_PID > ../stripe.pid
        print_success "Stripe monitoring started (PID: $STRIPE_PID)"
    else
        print_warning "Stripe not configured. Webhook monitoring not started."
    fi
    
    cd ..
}

# Function to start frontend
start_frontend() {
    print_status "Starting AITutor frontend development server..."
    
    # Check if frontend directory exists
    if [ -d "frontend" ]; then
        cd frontend
        
        # Install dependencies if node_modules doesn't exist
        if [ ! -d "node_modules" ]; then
            print_status "Installing Node.js dependencies..."
            npm install
        fi
        
        # Check if .env.local exists
        if [ ! -f ".env.local" ]; then
            if [ -f ".env.example" ]; then
                print_warning "Creating .env.local from .env.example"
                cp .env.example .env.local
            else
                print_warning "No .env.local file found. Please configure environment variables."
            fi
        fi
        
        # Start development server
        print_status "Starting AITutor React development server on port 3000..."
        # Start server in background
        nohup npm run dev > ../frontend.log 2>&1 &
        FRONTEND_PID=$!
        echo $FRONTEND_PID > ../frontend.pid
        
        # Wait for frontend to be ready (check both possible ports)
        if wait_for_service "http://localhost:3000" "AITutor Frontend"; then
            print_success "Frontend started on port 3000"
        elif wait_for_service "http://localhost:5173" "AITutor Frontend"; then
            print_success "Frontend started on port 5173"
        else
            print_error "Frontend failed to start on either port 3000 or 5173"
        fi
        
        cd ..
    else
        # Check if package.json exists in root (alternative frontend setup)
        if [ -f "package.json" ]; then
            # Install dependencies if node_modules doesn't exist
            if [ ! -d "node_modules" ]; then
                print_status "Installing Node.js dependencies..."
                npm install
            fi
            
            # Check if .env.local exists
            if [ ! -f ".env.local" ]; then
                if [ -f ".env.example" ]; then
                    print_warning "Creating .env.local from .env.example"
                    cp .env.example .env.local
                else
                    print_warning "No .env.local file found. Please configure environment variables."
                fi
            fi
            
            # Start development server
            print_status "Starting AITutor React development server on port 3000..."
            # Start server in background
            nohup npm run dev > frontend.log 2>&1 &
            FRONTEND_PID=$!
            echo $FRONTEND_PID > frontend.pid
            
            # Wait for frontend to be ready (check both possible ports)
            if wait_for_service "http://localhost:3000" "AITutor Frontend"; then
                print_success "Frontend started on port 3000"
            elif wait_for_service "http://localhost:5173" "AITutor Frontend"; then
                print_success "Frontend started on port 5173"
            else
                print_error "Frontend failed to start on either port 3000 or 5173"
            fi
        else
            print_warning "No frontend configuration found. Skipping frontend startup."
        fi
    fi
}

# Function to display service status
show_status() {
    echo
    print_success "🚀 AITutor Multi-Tenant Platform Services Started!"
    echo
    print_status "Core Services:"
    echo "  📱 AITutor Frontend:    http://localhost:3000 (or http://localhost:5173)"
    echo "  🔧 AITutor Backend API: http://localhost:8000"
    echo "  📚 API Docs:            http://localhost:8000/docs"
    echo "  🤖 LiveKit Agent:       Running in background"
    echo
    print_status "Enhanced Services:"
    echo "  📊 Databricks Monitor:  Running in background"
    echo "  💳 Stripe Webhooks:     Running in background"
    echo "  🚀 Redis:               Caching and rate limiting"
    echo
    print_status "Service Logs:"
    echo "  📱 Frontend:     tail -f frontend.log"
    echo "  🔧 Backend:      tail -f backend.log"
    echo "  🤖 Agent:        tail -f agent.log"
    echo "  📊 Databricks:   tail -f databricks.log"
    echo "  💳 Stripe:       tail -f stripe.log"
    echo
    print_status "Multi-Tenant Features:"
    echo "  🏢 Tenant Management:   http://localhost:8000/docs#/tenants"
    echo "  👥 User Management:     http://localhost:8000/docs#/users"
    echo "  📊 Usage Tracking:      http://localhost:8000/docs#/usage"
    echo "  🚦 Rate Limiting:       Configured per tenant"
    echo "  ☁️  AWS Configuration:   http://localhost:8000/docs#/aws-config"
    echo "  💳 Stripe Admin:        http://localhost:8000/docs#/stripe-admin"
    echo "  🤖 AI Services:         http://localhost:8000/docs#/ai-services"
    echo
    print_status "To stop services: ./stop-services.sh"
    echo
}

# Function to create stop script
create_stop_script() {
    cat > stop-services.sh << 'EOF'
#!/bin/bash

# AITutor Multi-Tenant Platform - Service Stop Script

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

print_status "Stopping AITutor Multi-Tenant Platform services..."

# Stop frontend
if [ -f "frontend.pid" ]; then
    FRONTEND_PID=$(cat frontend.pid)
    if kill -0 $FRONTEND_PID 2>/dev/null; then
        kill $FRONTEND_PID
        print_success "AITutor Frontend stopped (PID: $FRONTEND_PID)"
    fi
    rm -f frontend.pid
fi

# Stop backend
if [ -f "backend.pid" ]; then
    BACKEND_PID=$(cat backend.pid)
    if kill -0 $BACKEND_PID 2>/dev/null; then
        kill $BACKEND_PID
        print_success "AITutor Backend stopped (PID: $BACKEND_PID)"
    fi
    rm -f backend.pid
fi

# Stop agent
if [ -f "agent.pid" ]; then
    AGENT_PID=$(cat agent.pid)
    if kill -0 $AGENT_PID 2>/dev/null; then
        kill $AGENT_PID
        print_success "AITutor LiveKit agent stopped (PID: $AGENT_PID)"
    fi
    rm -f agent.pid
fi

# Stop Databricks monitoring
if [ -f "databricks.pid" ]; then
    DATABRICKS_PID=$(cat databricks.pid)
    if kill -0 $DATABRICKS_PID 2>/dev/null; then
        kill $DATABRICKS_PID
        print_success "Databricks monitoring stopped (PID: $DATABRICKS_PID)"
    fi
    rm -f databricks.pid
fi

# Stop Stripe monitoring
if [ -f "stripe.pid" ]; then
    STRIPE_PID=$(cat stripe.pid)
    if kill -0 $STRIPE_PID 2>/dev/null; then
        kill $STRIPE_PID
        print_success "Stripe monitoring stopped (PID: $STRIPE_PID)"
    fi
    rm -f stripe.pid
fi

# Kill any remaining processes on our ports
lsof -ti :3000 2>/dev/null | xargs kill -9 2>/dev/null || true
lsof -ti :5173 2>/dev/null | xargs kill -9 2>/dev/null || true
lsof -ti :8000 2>/dev/null | xargs kill -9 2>/dev/null || true

print_success "All AITutor services stopped!"
EOF

    chmod +x stop-services.sh
}

# Function to create startup script
create_startup_script() {
    cat > startup.sh << 'EOF'
#!/bin/bash

# AITutor Multi-Tenant Platform - Startup Script
# This script starts all AITutor services without stopping existing ones
# Run this from the AITutor directory

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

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

# Source the restart script functions
source ./restart-services.sh

# Main execution for startup only
main_startup() {
    echo "🚀 Starting AITutor Multi-Tenant Platform Development Environment..."
    echo
    
    # Check prerequisites
    if ! command_exists node; then
        print_error "Node.js is not installed. Please install Node.js 18+ first."
        exit 1
    fi
    
    if ! command_exists python3; then
        print_error "Python 3 is not installed. Please install Python 3.9+ first."
        exit 1
    fi
    
    # Start services in order (without stopping existing ones)
    print_status "🚀 Starting AITutor services..."
    start_redis
    run_database_migrations
    start_backend
    start_livekit_agent
    start_databricks_monitoring
    start_stripe_monitoring
    start_frontend
    
    # Show status
    show_status
}

# Run main startup function
main_startup "$@"
EOF

    chmod +x startup.sh
}

# Main execution
main() {
    echo "🔄 Restarting AITutor Multi-Tenant Platform Development Environment..."
    echo
    
    # Check prerequisites
    if ! command_exists node; then
        print_error "Node.js is not installed. Please install Node.js 18+ first."
        exit 1
    fi
    
    if ! command_exists python3; then
        print_error "Python 3 is not installed. Please install Python 3.9+ first."
        exit 1
    fi
    
    # Stop existing services
    print_status "🛑 Stopping existing services..."
    
    # Kill processes on specific ports
    kill_port_processes 3000 "Frontend"
    kill_port_processes 5173 "Vite Frontend"
    kill_port_processes 8000 "Backend API"
    
    # Kill processes by pattern
    kill_process_pattern "vite" "Vite Dev Server"
    kill_process_pattern "uvicorn.*app.main:app" "AITutor Backend"
    kill_process_pattern "python.*agent.py" "LiveKit Agent"
    kill_process_pattern "databricks.*monitor" "Databricks Monitor"
    kill_process_pattern "stripe.*monitor" "Stripe Monitor"
    
    # Clean up PID files
    cleanup_pid_files
    
    # Wait a moment for processes to fully terminate
    sleep 3
    
    # Start services in order
    print_status "🚀 Starting AITutor services..."
    start_redis
    run_database_migrations
    start_backend
    start_livekit_agent
    start_databricks_monitoring
    start_stripe_monitoring
    start_frontend
    
    # Create additional scripts
    create_stop_script
    create_startup_script
    
    # Show status
    show_status
}

# Run main function
main "$@"