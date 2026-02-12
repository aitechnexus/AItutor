#!/bin/bash

# AWS Credentials Migration Script
# This script runs the AWS credentials table migration

set -e

echo "🚀 Running AWS Credentials Migration..."

# Change to the project root directory
cd "$(dirname "$0")/.."

# Activate virtual environment if it exists
if [ -d "backend/.venv" ]; then
    echo "📦 Activating virtual environment..."
    source backend/.venv/bin/activate
fi

# Set PYTHONPATH to include the backend directory
export PYTHONPATH="${PYTHONPATH}:$(pwd)/backend"

# Run the migration
echo "🔄 Creating AWS credentials table..."
cd database/migrations
python 002_aws_credentials.py

echo "✅ AWS credentials migration completed successfully!"
echo ""
echo "🔐 Security Notes:"
echo "- AWS credentials are encrypted using Fernet encryption"
echo "- Set AWS_CREDENTIALS_ENCRYPTION_KEY environment variable for production"
echo "- Only super admin users can access AWS credentials management"
echo ""
echo "🎯 Next Steps:"
echo "1. Start the backend server: cd backend && uvicorn app.main:app --reload"
echo "2. Start the frontend: cd frontend && npm run dev"
echo "3. Login as super admin and navigate to /super-admin"
echo "4. Add your AWS credentials through the secure interface"