#!/bin/bash

# MomTeach AI Platform - Production Deployment Script
# This script handles the complete deployment process including infrastructure and application

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
ENVIRONMENT=${ENVIRONMENT:-production}
AWS_REGION=${AWS_REGION:-us-west-2}
PROJECT_NAME="momteach"

# Functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check required tools
    local tools=("aws" "terraform" "docker" "jq")
    for tool in "${tools[@]}"; do
        if ! command -v $tool &> /dev/null; then
            log_error "$tool is not installed or not in PATH"
            exit 1
        fi
    done
    
    # Check AWS credentials
    if ! aws sts get-caller-identity &> /dev/null; then
        log_error "AWS credentials not configured or invalid"
        exit 1
    fi
    
    # Check required environment variables
    local required_vars=(
        "DATABRICKS_SERVER_HOSTNAME"
        "DATABRICKS_HTTP_PATH"
        "DATABRICKS_ACCESS_TOKEN"
        "LIVEKIT_URL"
        "SSL_CERTIFICATE_ARN"
    )
    
    for var in "${required_vars[@]}"; do
        if [[ -z "${!var}" ]]; then
            log_error "Required environment variable $var is not set"
            exit 1
        fi
    done
    
    log_success "Prerequisites check passed"
}

setup_terraform_backend() {
    log_info "Setting up Terraform backend..."
    
    # Create S3 bucket for Terraform state if it doesn't exist
    local bucket_name="${PROJECT_NAME}-terraform-state"
    
    if ! aws s3 ls "s3://$bucket_name" &> /dev/null; then
        log_info "Creating Terraform state bucket: $bucket_name"
        aws s3 mb "s3://$bucket_name" --region $AWS_REGION
        
        # Enable versioning
        aws s3api put-bucket-versioning \
            --bucket $bucket_name \
            --versioning-configuration Status=Enabled
        
        # Enable encryption
        aws s3api put-bucket-encryption \
            --bucket $bucket_name \
            --server-side-encryption-configuration '{
                "Rules": [{
                    "ApplyServerSideEncryptionByDefault": {
                        "SSEAlgorithm": "AES256"
                    }
                }]
            }'
    fi
    
    # Create DynamoDB table for state locking if it doesn't exist
    local table_name="${PROJECT_NAME}-terraform-locks"
    
    if ! aws dynamodb describe-table --table-name $table_name &> /dev/null; then
        log_info "Creating Terraform lock table: $table_name"
        aws dynamodb create-table \
            --table-name $table_name \
            --attribute-definitions AttributeName=LockID,AttributeType=S \
            --key-schema AttributeName=LockID,KeyType=HASH \
            --provisioned-throughput ReadCapacityUnits=5,WriteCapacityUnits=5 \
            --region $AWS_REGION
        
        # Wait for table to be active
        aws dynamodb wait table-exists --table-name $table_name
    fi
    
    log_success "Terraform backend setup completed"
}

build_and_push_images() {
    log_info "Building and pushing Docker images..."
    
    # Get ECR login
    aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $(aws sts get-caller-identity --query Account --output text).dkr.ecr.$AWS_REGION.amazonaws.com
    
    # Create ECR repositories if they don't exist
    local repositories=("${PROJECT_NAME}/backend" "${PROJECT_NAME}/frontend")
    
    for repo in "${repositories[@]}"; do
        if ! aws ecr describe-repositories --repository-names $repo &> /dev/null; then
            log_info "Creating ECR repository: $repo"
            aws ecr create-repository --repository-name $repo --region $AWS_REGION
        fi
    done
    
    # Build and push backend image
    local account_id=$(aws sts get-caller-identity --query Account --output text)
    local backend_image="$account_id.dkr.ecr.$AWS_REGION.amazonaws.com/${PROJECT_NAME}/backend:latest"
    local frontend_image="$account_id.dkr.ecr.$AWS_REGION.amazonaws.com/${PROJECT_NAME}/frontend:latest"
    
    log_info "Building backend image..."
    docker build -t $backend_image ./backend
    docker push $backend_image
    
    log_info "Building frontend image..."
    docker build -t $frontend_image ./frontend \
        --build-arg VITE_API_URL="https://api.${DOMAIN_NAME:-momteach.ai}" \
        --build-arg VITE_LIVEKIT_URL="$LIVEKIT_URL"
    docker push $frontend_image
    
    # Export image URIs for Terraform
    export TF_VAR_backend_image=$backend_image
    export TF_VAR_frontend_image=$frontend_image
    
    log_success "Docker images built and pushed successfully"
}

deploy_infrastructure() {
    log_info "Deploying infrastructure with Terraform..."
    
    cd terraform
    
    # Initialize Terraform
    terraform init
    
    # Validate configuration
    terraform validate
    
    # Plan deployment
    log_info "Creating Terraform plan..."
    terraform plan \
        -var="environment=$ENVIRONMENT" \
        -var="aws_region=$AWS_REGION" \
        -var="backend_image=$TF_VAR_backend_image" \
        -var="frontend_image=$TF_VAR_frontend_image" \
        -var="databricks_server_hostname=$DATABRICKS_SERVER_HOSTNAME" \
        -var="databricks_http_path=$DATABRICKS_HTTP_PATH" \
        -var="livekit_url=$LIVEKIT_URL" \
        -var="ssl_certificate_arn=$SSL_CERTIFICATE_ARN" \
        -var="domain_name=${DOMAIN_NAME:-}" \
        -out=tfplan
    
    # Apply infrastructure changes
    log_info "Applying Terraform plan..."
    terraform apply -auto-approve tfplan
    
    # Get outputs
    export ALB_DNS_NAME=$(terraform output -raw alb_dns_name)
    export CLOUDFRONT_DOMAIN=$(terraform output -raw cloudfront_domain_name)
    
    cd ..
    
    log_success "Infrastructure deployment completed"
}

update_secrets() {
    log_info "Updating secrets in AWS Secrets Manager..."
    
    local secrets=(
        "databricks-token:$DATABRICKS_ACCESS_TOKEN"
        "gemini-api-key:$GEMINI_API_KEY"
        "livekit-api-key:$LIVEKIT_API_KEY"
        "livekit-api-secret:$LIVEKIT_API_SECRET"
        "deepgram-api-key:$DEEPGRAM_API_KEY"
        "cartesia-api-key:$CARTESIA_API_KEY"
        "hedra-api-key:$HEDRA_API_KEY"
    )
    
    for secret in "${secrets[@]}"; do
        local secret_name="${PROJECT_NAME}-${ENVIRONMENT}-${secret%%:*}"
        local secret_value="${secret#*:}"
        
        if [[ -n "$secret_value" ]]; then
            log_info "Updating secret: $secret_name"
            aws secretsmanager update-secret \
                --secret-id "$secret_name" \
                --secret-string "$secret_value" \
                --region $AWS_REGION || \
            aws secretsmanager create-secret \
                --name "$secret_name" \
                --secret-string "$secret_value" \
                --region $AWS_REGION
        fi
    done
    
    log_success "Secrets updated successfully"
}

setup_databricks() {
    log_info "Setting up Databricks workspace..."
    
    # Install Python dependencies if not already installed
    if ! python -c "import databricks" &> /dev/null; then
        pip install databricks-sql-connector databricks-sdk
    fi
    
    # Run Databricks setup script
    python scripts/setup-databricks-workspace.py
    
    log_success "Databricks workspace setup completed"
}

deploy_application() {
    log_info "Deploying application to ECS..."
    
    # Update ECS service to use new images
    local cluster_name="${PROJECT_NAME}-${ENVIRONMENT}-cluster"
    local service_name="${PROJECT_NAME}-${ENVIRONMENT}-service"
    
    aws ecs update-service \
        --cluster $cluster_name \
        --service $service_name \
        --force-new-deployment \
        --region $AWS_REGION
    
    log_info "Waiting for deployment to complete..."
    aws ecs wait services-stable \
        --cluster $cluster_name \
        --services $service_name \
        --region $AWS_REGION
    
    log_success "Application deployment completed"
}

run_health_checks() {
    log_info "Running health checks..."
    
    local api_url="https://api.${DOMAIN_NAME:-$ALB_DNS_NAME}"
    local frontend_url="https://${DOMAIN_NAME:-$ALB_DNS_NAME}"
    
    # Wait for services to be ready
    sleep 60
    
    # API health check
    log_info "Checking API health..."
    local api_status=$(curl -s -o /dev/null -w "%{http_code}" "$api_url/health" || echo "000")
    
    if [[ "$api_status" == "200" ]]; then
        log_success "API health check passed"
    else
        log_error "API health check failed with status: $api_status"
        return 1
    fi
    
    # Frontend health check
    log_info "Checking frontend health..."
    local frontend_status=$(curl -s -o /dev/null -w "%{http_code}" "$frontend_url" || echo "000")
    
    if [[ "$frontend_status" == "200" ]]; then
        log_success "Frontend health check passed"
    else
        log_error "Frontend health check failed with status: $frontend_status"
        return 1
    fi
    
    log_success "All health checks passed"
}

setup_monitoring() {
    log_info "Setting up monitoring and alerting..."
    
    # Create CloudWatch alarms
    local cluster_name="${PROJECT_NAME}-${ENVIRONMENT}-cluster"
    local service_name="${PROJECT_NAME}-${ENVIRONMENT}-service"
    
    # CPU utilization alarm
    aws cloudwatch put-metric-alarm \
        --alarm-name "${PROJECT_NAME}-${ENVIRONMENT}-high-cpu" \
        --alarm-description "High CPU utilization" \
        --metric-name CPUUtilization \
        --namespace AWS/ECS \
        --statistic Average \
        --period 300 \
        --threshold 80 \
        --comparison-operator GreaterThanThreshold \
        --evaluation-periods 2 \
        --dimensions Name=ServiceName,Value=$service_name Name=ClusterName,Value=$cluster_name \
        --region $AWS_REGION
    
    # Memory utilization alarm
    aws cloudwatch put-metric-alarm \
        --alarm-name "${PROJECT_NAME}-${ENVIRONMENT}-high-memory" \
        --alarm-description "High memory utilization" \
        --metric-name MemoryUtilization \
        --namespace AWS/ECS \
        --statistic Average \
        --period 300 \
        --threshold 80 \
        --comparison-operator GreaterThanThreshold \
        --evaluation-periods 2 \
        --dimensions Name=ServiceName,Value=$service_name Name=ClusterName,Value=$cluster_name \
        --region $AWS_REGION
    
    log_success "Monitoring setup completed"
}

cleanup() {
    log_info "Cleaning up temporary files..."
    rm -f terraform/tfplan
    log_success "Cleanup completed"
}

print_deployment_info() {
    log_success "🎉 Deployment completed successfully!"
    echo
    echo "📋 Deployment Information:"
    echo "  Environment: $ENVIRONMENT"
    echo "  AWS Region: $AWS_REGION"
    echo "  Frontend URL: https://${DOMAIN_NAME:-$ALB_DNS_NAME}"
    echo "  API URL: https://api.${DOMAIN_NAME:-$ALB_DNS_NAME}"
    echo "  CloudFront URL: https://$CLOUDFRONT_DOMAIN"
    echo
    echo "🔧 Next Steps:"
    echo "  1. Configure DNS records if using custom domain"
    echo "  2. Set up monitoring dashboards"
    echo "  3. Configure backup and disaster recovery"
    echo "  4. Run integration tests"
    echo "  5. Update documentation"
    echo
}

# Main deployment flow
main() {
    log_info "🚀 Starting MomTeach AI Platform deployment..."
    
    check_prerequisites
    setup_terraform_backend
    build_and_push_images
    deploy_infrastructure
    update_secrets
    setup_databricks
    deploy_application
    run_health_checks
    setup_monitoring
    cleanup
    print_deployment_info
}

# Handle script interruption
trap cleanup EXIT

# Run main function
main "$@"