"""
Main FastAPI application for AITutor multi-tenant platform
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import os
from dotenv import load_dotenv

from .api.v1 import auth, users, tenants, aws_config, stripe_admin, courses, avatars, tutoring, ai_services, ai_extended
from .middleware.tenant_middleware import TenantMiddleware
from .core.database import engine, init_db
from .core.exceptions import (
    TenantNotFoundError, 
    UserNotFoundError, 
    AuthenticationError,
    RateLimitExceeded,
    StripeConfigurationError,
    PaymentProcessingError
)

# Load environment variables
load_dotenv()

# Create FastAPI app
app = FastAPI(
    title="AITutor Multi-Tenant Platform",
    description="AI-powered educational platform with multi-tenant support",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add tenant middleware
app.add_middleware(TenantMiddleware)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    await init_db()

# Include API routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["authentication"])
app.include_router(users.router, prefix="/api/v1/users", tags=["users"])
app.include_router(tenants.router, prefix="/api/v1/tenants", tags=["tenants"])
app.include_router(courses.router, prefix="/api/v1", tags=["courses"])
app.include_router(avatars.router, prefix="/api/v1", tags=["avatars"])
app.include_router(tutoring.router, prefix="/api/v1", tags=["tutoring"])
app.include_router(ai_services.router, prefix="/api/v1", tags=["ai-services"])
app.include_router(ai_extended.router, prefix="/api/v1", tags=["ai-extended"])
app.include_router(aws_config.router, prefix="/api/v1", tags=["aws-config"])
app.include_router(stripe_admin.router, prefix="/api/v1", tags=["stripe-admin"])

# Exception handlers
@app.exception_handler(TenantNotFoundError)
async def tenant_not_found_handler(request: Request, exc: TenantNotFoundError):
    return JSONResponse(
        status_code=404,
        content={"error": "Resource not found"}  # Don't reveal tenant existence
    )

@app.exception_handler(UserNotFoundError)
async def user_not_found_handler(request: Request, exc: UserNotFoundError):
    return JSONResponse(
        status_code=404,
        content={"error": "User not found"}
    )

@app.exception_handler(AuthenticationError)
async def authentication_error_handler(request: Request, exc: AuthenticationError):
    return JSONResponse(
        status_code=401,
        content={"error": "Authentication failed"}
    )

@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={
            "error": "Rate limit exceeded",
            "retry_after": exc.retry_after
        },
        headers={"Retry-After": str(exc.retry_after)} if exc.retry_after else {}
    )

@app.exception_handler(StripeConfigurationError)
async def stripe_config_error_handler(request: Request, exc: StripeConfigurationError):
    return JSONResponse(
        status_code=400,
        content={"error": "Stripe configuration error", "detail": str(exc)}
    )

@app.exception_handler(PaymentProcessingError)
async def payment_processing_error_handler(request: Request, exc: PaymentProcessingError):
    return JSONResponse(
        status_code=400,
        content={"error": "Payment processing error", "detail": str(exc)}
    )

# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "aitutor-backend"}

# Public configuration endpoint
@app.get("/config/public")
async def get_public_config():
    return {
        "tenant_slug": None,  # Will be set by middleware based on request
        "livekit_url": os.getenv("LIVEKIT_URL", ""),
        "backend_url": "",  # Will be set by frontend
        "vault_enabled": False
    }

# Root endpoint
@app.get("/")
async def root():
    return {
        "message": "AITutor Multi-Tenant Platform API",
        "version": "1.0.0",
        "docs": "/docs"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )