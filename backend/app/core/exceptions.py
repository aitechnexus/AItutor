"""
Custom exceptions for the AITutor platform
"""

class AITutorException(Exception):
    """Base exception for AITutor platform"""
    pass

class TenantNotFoundError(AITutorException):
    """Raised when a tenant is not found"""
    pass

class TenantAlreadyExistsError(AITutorException):
    """Raised when trying to create a tenant that already exists"""
    pass

class UserNotFoundError(AITutorException):
    """Raised when a user is not found"""
    pass

class UserAlreadyExistsError(AITutorException):
    """Raised when trying to create a user that already exists"""
    pass

class TenantIsolationViolationError(AITutorException):
    """Raised when tenant isolation is violated"""
    pass

class AuthenticationError(AITutorException):
    """Raised when authentication fails"""
    pass

class AuthorizationError(AITutorException):
    """Raised when authorization fails"""
    pass

class RateLimitExceeded(AITutorException):
    """Raised when rate limit is exceeded"""
    def __init__(self, message: str, retry_after: int = None):
        super().__init__(message)
        self.retry_after = retry_after

class AWSCredentialsError(AITutorException):
    """Raised when AWS credentials operations fail"""
    pass

class AIServiceError(AITutorException):
    """Raised when AI service operations fail"""
    def __init__(self, message: str, service: str = None, tenant_id: str = None, error_code: str = None):
        self.service = service
        self.tenant_id = tenant_id
        self.error_code = error_code
        self.message = message
        super().__init__(message)

class UsageTrackingError(AITutorException):
    """Raised when usage tracking operations fail"""
    pass

class BillingError(AITutorException):
    """Raised when billing operations fail"""
    pass

class CacheError(AITutorException):
    """Raised when cache operations fail"""
    pass

class StorageError(AITutorException):
    """Raised when storage operations fail"""
    pass

class StripeConfigurationError(AITutorException):
    """Raised when Stripe configuration operations fail"""
    pass

class PaymentProcessingError(AITutorException):
    """Raised when payment processing operations fail"""
    pass

class SubscriptionError(AITutorException):
    """Raised when subscription operations fail"""
    pass

class WebhookProcessingError(AITutorException):
    """Raised when webhook processing fails"""
    pass


# MCP-specific exceptions
class MCPError(AITutorException):
    """Base exception for MCP operations"""
    pass


class TenantGuardError(MCPError):
    """Raised when Tenant Guard blocks a request"""
    pass


class QuotaExceededError(MCPError):
    """Raised when tenant quota is exceeded"""
    def __init__(self, resource_type: str, required: int, available: int):
        self.resource_type = resource_type
        self.required = required
        self.available = available
        super().__init__(
            f"Insufficient {resource_type}. Required: {required}, Available: {available}"
        )


class PermissionDenied(MCPError):
    """Raised when user lacks permission for an operation"""
    pass


class ToolExecutionError(MCPError):
    """Raised when tool execution fails"""
    pass


class ToolNotFoundError(MCPError):
    """Raised when requested tool is not found"""
    pass


class SecurityError(MCPError):
    """Raised when a security violation is detected"""
    pass