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
