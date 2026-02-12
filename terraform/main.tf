# MomTeach AI Platform - Production Infrastructure
# Terraform configuration for AWS deployment with multi-tenant architecture

terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.1"
    }
  }
  
  backend "s3" {
    # Configure this with your actual S3 bucket for Terraform state
    bucket = "momteach-terraform-state"
    key    = "production/terraform.tfstate"
    region = "us-west-2"
    
    # Enable state locking
    dynamodb_table = "momteach-terraform-locks"
    encrypt        = true
  }
}

# Configure AWS Provider
provider "aws" {
  region = var.aws_region
  
  default_tags {
    tags = {
      Project     = "MomTeach AI Platform"
      Environment = var.environment
      ManagedBy   = "Terraform"
    }
  }
}

# Data sources
data "aws_availability_zones" "available" {
  state = "available"
}

data "aws_caller_identity" "current" {}

# Local values
locals {
  name_prefix = "momteach-${var.environment}"
  
  common_tags = {
    Project     = "MomTeach AI Platform"
    Environment = var.environment
    ManagedBy   = "Terraform"
  }
  
  # Multi-AZ setup
  azs = slice(data.aws_availability_zones.available.names, 0, 3)
}

# Random password for RDS (if needed for fallback)
resource "random_password" "rds_password" {
  length  = 32
  special = true
}

# VPC and Networking
module "vpc" {
  source = "./modules/vpc"
  
  name_prefix = local.name_prefix
  cidr_block  = var.vpc_cidr
  azs         = local.azs
  
  tags = local.common_tags
}

# Security Groups
module "security_groups" {
  source = "./modules/security"
  
  name_prefix = local.name_prefix
  vpc_id      = module.vpc.vpc_id
  
  tags = local.common_tags
}

# Application Load Balancer
module "alb" {
  source = "./modules/alb"
  
  name_prefix         = local.name_prefix
  vpc_id              = module.vpc.vpc_id
  public_subnet_ids   = module.vpc.public_subnet_ids
  security_group_ids  = [module.security_groups.alb_security_group_id]
  certificate_arn     = var.ssl_certificate_arn
  
  tags = local.common_tags
}

# ECS Cluster for containerized applications
module "ecs" {
  source = "./modules/ecs"
  
  name_prefix           = local.name_prefix
  vpc_id                = module.vpc.vpc_id
  private_subnet_ids    = module.vpc.private_subnet_ids
  alb_target_group_arn  = module.alb.target_group_arn
  security_group_ids    = [module.security_groups.ecs_security_group_id]
  
  # Application configuration
  backend_image         = var.backend_image
  frontend_image        = var.frontend_image
  
  # Environment variables
  environment_variables = {
    ENVIRONMENT                    = var.environment
    DATABRICKS_SERVER_HOSTNAME     = var.databricks_server_hostname
    DATABRICKS_HTTP_PATH          = var.databricks_http_path
    DATABRICKS_CATALOG            = var.databricks_catalog
    DATABRICKS_SCHEMA             = var.databricks_schema
    REDIS_URL                     = module.redis.redis_url
    AWS_S3_BUCKET                 = module.s3.bucket_name
    LIVEKIT_URL                   = var.livekit_url
  }
  
  # Secrets (stored in AWS Secrets Manager)
  secrets = {
    DATABRICKS_ACCESS_TOKEN = aws_secretsmanager_secret.databricks_token.arn
    GEMINI_API_KEY         = aws_secretsmanager_secret.gemini_api_key.arn
    LIVEKIT_API_KEY        = aws_secretsmanager_secret.livekit_api_key.arn
    LIVEKIT_API_SECRET     = aws_secretsmanager_secret.livekit_api_secret.arn
    DEEPGRAM_API_KEY       = aws_secretsmanager_secret.deepgram_api_key.arn
    CARTESIA_API_KEY       = aws_secretsmanager_secret.cartesia_api_key.arn
    HEDRA_API_KEY          = aws_secretsmanager_secret.hedra_api_key.arn
  }
  
  tags = local.common_tags
}

# Redis for caching and sessions
module "redis" {
  source = "./modules/redis"
  
  name_prefix        = local.name_prefix
  vpc_id             = module.vpc.vpc_id
  private_subnet_ids = module.vpc.private_subnet_ids
  security_group_ids = [module.security_groups.redis_security_group_id]
  
  node_type          = var.redis_node_type
  num_cache_nodes    = var.redis_num_nodes
  
  tags = local.common_tags
}

# S3 for file storage with tenant isolation
module "s3" {
  source = "./modules/s3"
  
  name_prefix = local.name_prefix
  environment = var.environment
  
  tags = local.common_tags
}

# CloudFront CDN for static assets
module "cloudfront" {
  source = "./modules/cloudfront"
  
  name_prefix     = local.name_prefix
  s3_bucket_name  = module.s3.bucket_name
  alb_domain_name = module.alb.dns_name
  
  tags = local.common_tags
}

# Secrets Manager for API keys and sensitive data
resource "aws_secretsmanager_secret" "databricks_token" {
  name        = "${local.name_prefix}-databricks-token"
  description = "Databricks access token for MomTeach platform"
  
  tags = local.common_tags
}

resource "aws_secretsmanager_secret" "gemini_api_key" {
  name        = "${local.name_prefix}-gemini-api-key"
  description = "Google Gemini API key"
  
  tags = local.common_tags
}

resource "aws_secretsmanager_secret" "livekit_api_key" {
  name        = "${local.name_prefix}-livekit-api-key"
  description = "LiveKit API key"
  
  tags = local.common_tags
}

resource "aws_secretsmanager_secret" "livekit_api_secret" {
  name        = "${local.name_prefix}-livekit-api-secret"
  description = "LiveKit API secret"
  
  tags = local.common_tags
}

resource "aws_secretsmanager_secret" "deepgram_api_key" {
  name        = "${local.name_prefix}-deepgram-api-key"
  description = "Deepgram API key"
  
  tags = local.common_tags
}

resource "aws_secretsmanager_secret" "cartesia_api_key" {
  name        = "${local.name_prefix}-cartesia-api-key"
  description = "Cartesia API key"
  
  tags = local.common_tags
}

resource "aws_secretsmanager_secret" "hedra_api_key" {
  name        = "${local.name_prefix}-hedra-api-key"
  description = "Hedra API key"
  
  tags = local.common_tags
}

# CloudWatch for monitoring and logging
module "monitoring" {
  source = "./modules/monitoring"
  
  name_prefix    = local.name_prefix
  ecs_cluster_name = module.ecs.cluster_name
  alb_arn_suffix = module.alb.arn_suffix
  
  tags = local.common_tags
}

# Auto Scaling
module "autoscaling" {
  source = "./modules/autoscaling"
  
  name_prefix      = local.name_prefix
  ecs_cluster_name = module.ecs.cluster_name
  ecs_service_name = module.ecs.service_name
  
  # Scaling configuration
  min_capacity = var.min_capacity
  max_capacity = var.max_capacity
  
  tags = local.common_tags
}

# Route 53 DNS (optional)
module "dns" {
  source = "./modules/dns"
  count  = var.domain_name != "" ? 1 : 0
  
  domain_name     = var.domain_name
  alb_dns_name    = module.alb.dns_name
  alb_zone_id     = module.alb.zone_id
  cloudfront_dns  = module.cloudfront.domain_name
  cloudfront_zone = module.cloudfront.hosted_zone_id
  
  tags = local.common_tags
}