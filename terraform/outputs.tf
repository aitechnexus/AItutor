# Outputs for MomTeach AI Platform Infrastructure

output "vpc_id" {
  description = "ID of the VPC"
  value       = module.vpc.vpc_id
}

output "vpc_cidr_block" {
  description = "CIDR block of the VPC"
  value       = module.vpc.vpc_cidr_block
}

output "public_subnet_ids" {
  description = "IDs of the public subnets"
  value       = module.vpc.public_subnet_ids
}

output "private_subnet_ids" {
  description = "IDs of the private subnets"
  value       = module.vpc.private_subnet_ids
}

# Load Balancer
output "alb_dns_name" {
  description = "DNS name of the Application Load Balancer"
  value       = module.alb.dns_name
}

output "alb_zone_id" {
  description = "Zone ID of the Application Load Balancer"
  value       = module.alb.zone_id
}

output "alb_arn" {
  description = "ARN of the Application Load Balancer"
  value       = module.alb.arn
}

# ECS
output "ecs_cluster_name" {
  description = "Name of the ECS cluster"
  value       = module.ecs.cluster_name
}

output "ecs_cluster_arn" {
  description = "ARN of the ECS cluster"
  value       = module.ecs.cluster_arn
}

output "ecs_service_name" {
  description = "Name of the ECS service"
  value       = module.ecs.service_name
}

# Redis
output "redis_endpoint" {
  description = "Redis cluster endpoint"
  value       = module.redis.redis_endpoint
  sensitive   = true
}

output "redis_port" {
  description = "Redis cluster port"
  value       = module.redis.redis_port
}

# S3
output "s3_bucket_name" {
  description = "Name of the S3 bucket for file storage"
  value       = module.s3.bucket_name
}

output "s3_bucket_arn" {
  description = "ARN of the S3 bucket"
  value       = module.s3.bucket_arn
}

# CloudFront
output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID"
  value       = module.cloudfront.distribution_id
}

output "cloudfront_domain_name" {
  description = "CloudFront distribution domain name"
  value       = module.cloudfront.domain_name
}

# Secrets Manager
output "secrets_manager_arns" {
  description = "ARNs of Secrets Manager secrets"
  value = {
    databricks_token    = aws_secretsmanager_secret.databricks_token.arn
    gemini_api_key     = aws_secretsmanager_secret.gemini_api_key.arn
    livekit_api_key    = aws_secretsmanager_secret.livekit_api_key.arn
    livekit_api_secret = aws_secretsmanager_secret.livekit_api_secret.arn
    deepgram_api_key   = aws_secretsmanager_secret.deepgram_api_key.arn
    cartesia_api_key   = aws_secretsmanager_secret.cartesia_api_key.arn
    hedra_api_key      = aws_secretsmanager_secret.hedra_api_key.arn
  }
  sensitive = true
}

# Monitoring
output "cloudwatch_log_group_name" {
  description = "Name of the CloudWatch log group"
  value       = module.monitoring.log_group_name
}

output "cloudwatch_dashboard_url" {
  description = "URL of the CloudWatch dashboard"
  value       = module.monitoring.dashboard_url
}

# DNS (if configured)
output "domain_name" {
  description = "Domain name of the application"
  value       = var.domain_name != "" ? var.domain_name : module.alb.dns_name
}

output "api_endpoint" {
  description = "API endpoint URL"
  value       = var.domain_name != "" ? "https://${var.domain_name}/api" : "https://${module.alb.dns_name}/api"
}

output "frontend_url" {
  description = "Frontend application URL"
  value       = var.domain_name != "" ? "https://${var.domain_name}" : "https://${module.alb.dns_name}"
}

# Environment Information
output "environment" {
  description = "Environment name"
  value       = var.environment
}

output "aws_region" {
  description = "AWS region"
  value       = var.aws_region
}

# Resource Tags
output "common_tags" {
  description = "Common tags applied to all resources"
  value       = local.common_tags
}

# Security Groups
output "security_group_ids" {
  description = "Security group IDs"
  value = {
    alb   = module.security_groups.alb_security_group_id
    ecs   = module.security_groups.ecs_security_group_id
    redis = module.security_groups.redis_security_group_id
  }
}

# Auto Scaling
output "autoscaling_group_arn" {
  description = "ARN of the Auto Scaling group"
  value       = var.enable_auto_scaling ? module.autoscaling.autoscaling_group_arn : null
}

# Cost Estimation
output "estimated_monthly_cost" {
  description = "Estimated monthly cost (USD) - approximate"
  value = {
    ecs_fargate     = "~$50-200 (depending on usage)"
    redis           = "~$15-50"
    alb             = "~$20"
    s3              = "~$5-50 (depending on storage)"
    cloudfront      = "~$5-20"
    cloudwatch      = "~$10-30"
    secrets_manager = "~$2"
    total_estimate  = "~$107-372 per month (excluding data transfer and AI service costs)"
  }
}

# Deployment Information
output "deployment_info" {
  description = "Deployment information and next steps"
  value = {
    terraform_state_bucket = "momteach-terraform-state"
    terraform_lock_table   = "momteach-terraform-locks"
    next_steps = [
      "1. Configure DNS records if using custom domain",
      "2. Upload SSL certificate to ACM if not done",
      "3. Set up CI/CD pipeline with GitHub Actions",
      "4. Configure monitoring alerts",
      "5. Set up backup and disaster recovery",
      "6. Configure Databricks workspace and Unity Catalog",
      "7. Deploy application containers to ECS"
    ]
  }
}