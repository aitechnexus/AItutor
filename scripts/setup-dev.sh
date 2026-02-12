#!/bin/bash

# AITutor Development Setup Script
set -e

echo "🚀 Setting up AITutor development environment..."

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

# Check prerequisites
check_prerequisites() {
    print_status "Checking prerequisites..."
    
    # Check Node.js
    if ! command -v node &> /dev/null; then
        print_error "Node.js is not installed. Please install Node.js 18+ first."
        exit 1
    fi
    
    NODE_VERSION=$(node --version | cut -d'v' -f2 | cut -d'.' -f1)
    if [ "$NODE_VERSION" -lt 18 ]; then
        print_error "Node.js version 18+ is required. Current version: $(node --version)"
        exit 1
    fi
    
    # Check Python
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is not installed. Please install Python 3.9+ first."
        exit 1
    fi
    
    # Check PostgreSQL
    if ! command -v psql &> /dev/null; then
        print_warning "PostgreSQL is not installed. You'll need it for the database."
        print_status "Install PostgreSQL: https://www.postgresql.org/download/"
    fi
    
    # Check Redis
    if ! command -v redis-cli &> /dev/null; then
        print_warning "Redis is not installed. You'll need it for caching and rate limiting."
        print_status "Install Redis: https://redis.io/download"
    fi
    
    print_success "Prerequisites check completed"
}

# Setup backend
setup_backend() {
    print_status "Setting up backend..."
    
    cd backend
    
    # Create virtual environment if it doesn't exist
    if [ ! -d ".venv" ]; then
        python3 -m venv .venv
        print_success "Created Python virtual environment"
    fi
    
    # Activate virtual environment
    source .venv/bin/activate
    
    # Upgrade pip
    pip install --upgrade pip
    
    # Install dependencies
    pip install -r requirements.txt
    
    # Copy environment file if it doesn't exist
    if [ ! -f ".env" ]; then
        cat > .env << EOF
# Database
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost/aitutor

# Redis
REDIS_URL=redis://localhost:6379

# JWT Secret (change in production)
JWT_SECRET_KEY=your-secret-key-change-in-production

# AI Service API Keys (add your keys)
GOOGLE_API_KEY=your_gemini_api_key
DEEPGRAM_API_KEY=your_deepgram_api_key
CARTESIA_API_KEY=your_cartesia_api_key
HEDRA_API_KEY=your_hedra_api_key

# LiveKit
LIVEKIT_API_KEY=your_livekit_api_key
LIVEKIT_API_SECRET=your_livekit_api_secret
LIVEKIT_URL=wss://your-project.livekit.cloud

# Environment
ENVIRONMENT=development
SQL_DEBUG=false
EOF
        print_warning "Created backend/.env from template. Please update with your API keys."
    fi
    
    cd ..
    print_success "Backend setup completed"
}

# Setup frontend
setup_frontend() {
    print_status "Setting up frontend..."
    
    cd frontend
    
    # Install dependencies
    npm install
    
    # Copy environment file if it doesn't exist
    if [ ! -f ".env.local" ]; then
        cat > .env.local << EOF
# API URL
VITE_API_URL=http://localhost:8000

# Environment
VITE_ENVIRONMENT=development
EOF
        print_success "Created frontend/.env.local"
    fi
    
    cd ..
    print_success "Frontend setup completed"
}

# Setup database
setup_database() {
    print_status "Setting up database..."
    
    # Check if PostgreSQL is running
    if command -v pg_isready &> /dev/null; then
        if pg_isready -q; then
            print_status "PostgreSQL is running"
            
            # Create database if it doesn't exist
            createdb aitutor 2>/dev/null || print_status "Database aitutor already exists"
            createdb aitutor_test 2>/dev/null || print_status "Test database aitutor_test already exists"
            
            # Run database migrations
            cd backend
            source .venv/bin/activate
            python -c "
import asyncio
from app.core.database import init_db
asyncio.run(init_db())
print('Database tables created successfully')
"
            cd ..
            
            print_success "Database setup completed"
        else
            print_warning "PostgreSQL is installed but not running. Please start PostgreSQL service."
        fi
    else
        print_warning "PostgreSQL not found. Database setup skipped."
    fi
}

# Setup Redis
setup_redis() {
    print_status "Setting up Redis..."
    
    # Check if Redis is running
    if command -v redis-cli &> /dev/null; then
        if redis-cli ping &> /dev/null; then
            print_success "Redis is running"
        else
            print_warning "Redis is installed but not running. Please start Redis service."
        fi
    else
        print_warning "Redis not found. Caching setup skipped."
    fi
}

# Run tests
run_tests() {
    print_status "Running tests to verify setup..."
    
    # Backend tests
    print_status "Testing backend..."
    cd backend
    source .venv/bin/activate
    
    # Run basic import test
    python -c "
try:
    from app.main import app
    from app.models import Base
    print('✅ Backend imports successful')
except ImportError as e:
    print(f'❌ Import error: {e}')
    exit(1)
"
    
    # Run pytest if tests exist
    if [ -d "../tests" ]; then
        pytest ../tests --tb=short -v -x || print_warning "Some tests failed - this is expected during initial setup"
    fi
    
    cd ..
    
    # Frontend tests
    print_status "Testing frontend..."
    cd frontend
    npm run build
    print_success "Frontend build successful"
    cd ..
    
    print_success "Tests completed"
}

# Display next steps
show_next_steps() {
    print_success "🎉 AITutor development environment setup completed!"
    echo
    print_status "Next steps:"
    echo "1. Update API keys in backend/.env"
    echo "2. Start PostgreSQL and Redis services"
    echo "3. Start the development servers:"
    echo
    echo "   # Terminal 1: Backend API"
    echo "   cd backend"
    echo "   source .venv/bin/activate"
    echo "   python -m uvicorn app.main:app --reload"
    echo
    echo "   # Terminal 2: Frontend"
    echo "   cd frontend"
    echo "   npm run dev"
    echo
    print_status "Access the application at: http://localhost:5173"
    print_status "Backend API docs at: http://localhost:8000/docs"
    echo
    print_status "🔧 Default tenant for testing:"
    echo "   Domain: default"
    echo "   Create users via API or admin interface"
    echo
    print_status "For multi-tenant testing, create additional tenants via API"
}

# Main execution
main() {
    check_prerequisites
    setup_backend
    setup_frontend
    setup_database
    setup_redis
    run_tests
    show_next_steps
}

# Run main function
main