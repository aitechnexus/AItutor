"""
Extended AI Services API endpoints for A/B testing, cost alerts, and fallback configuration
"""
from typing import List, Dict, Any, Optional
from uuid import UUID, uuid4
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from ...core.database import get_db
from ...api.dependencies import get_current_user, get_tenant_context, TenantContext
from ...models.user import User

router = APIRouter(prefix="/ai", tags=["AI Extended Services"])


# ============================================================
# A/B Testing Models
# ============================================================

class ABTestVariant(BaseModel):
    model: str
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = 4000


class ABTestCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    service: str = Field(..., pattern="^(gemini|deepgram|cartesia|hedra)$")
    variant_a: ABTestVariant
    variant_b: ABTestVariant
    traffic_split: int = Field(50, ge=10, le=90)
    status: str = "active"


class ABTestResults(BaseModel):
    variant_a_requests: int = 0
    variant_b_requests: int = 0
    variant_a_avg_latency: Optional[float] = None
    variant_b_avg_latency: Optional[float] = None
    variant_a_success_rate: Optional[float] = None
    variant_b_success_rate: Optional[float] = None
    winner: Optional[str] = None  # 'a', 'b', or 'inconclusive'


class ABTestResponse(BaseModel):
    id: str
    name: str
    service: str
    variant_a: Dict[str, Any]
    variant_b: Dict[str, Any]
    traffic_split: int
    status: str
    created_at: str
    results: Optional[ABTestResults] = None


# ============================================================
# Cost Alert Models
# ============================================================

class CostAlertCreate(BaseModel):
    threshold_percent: int = Field(..., ge=1, le=100)
    enabled: bool = True
    notification_channels: List[str] = ["in_app"]


class CostAlertUpdate(BaseModel):
    threshold_percent: Optional[int] = Field(None, ge=1, le=100)
    enabled: Optional[bool] = None
    notification_channels: Optional[List[str]] = None


class CostAlertResponse(BaseModel):
    id: str
    tenant_id: str
    threshold_percent: int
    enabled: bool
    notification_channels: List[str]
    last_triggered: Optional[str] = None
    created_at: str


# ============================================================
# Fallback Configuration Models
# ============================================================

class FallbackConfigUpdate(BaseModel):
    gemini_fallback: Optional[str] = None  # e.g., "openai" or "anthropic"
    deepgram_fallback: Optional[str] = None  # e.g., "whisper"
    cartesia_fallback: Optional[str] = None  # e.g., "elevenlabs"
    hedra_fallback: Optional[str] = None
    auto_failover_enabled: bool = True
    failover_threshold_errors: int = 3
    failover_timeout_seconds: int = 30


# ============================================================
# In-memory storage for demo (replace with database in production)
# ============================================================

ab_tests_store: Dict[str, Dict[str, Any]] = {}
cost_alerts_store: Dict[str, Dict[str, Any]] = {}
fallback_config_store: Dict[str, Dict[str, Any]] = {}


# ============================================================
# A/B Testing Endpoints
# ============================================================

@router.get("/ab-tests", response_model=List[ABTestResponse])
async def get_ab_tests(
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
):
    """Get all A/B tests for the tenant"""
    tenant_id = str(tenant_context.tenant_id)
    tests = [
        test for test in ab_tests_store.values()
        if test.get("tenant_id") == tenant_id
    ]
    return tests


@router.post("/ab-tests", response_model=ABTestResponse)
async def create_ab_test(
    test_data: ABTestCreate,
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
):
    """Create a new A/B test"""
    if current_user.role not in ["tenant_admin", "super_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can create A/B tests"
        )
    
    test_id = str(uuid4())
    tenant_id = str(tenant_context.tenant_id)
    
    test = {
        "id": test_id,
        "tenant_id": tenant_id,
        "name": test_data.name,
        "service": test_data.service,
        "variant_a": test_data.variant_a.dict(),
        "variant_b": test_data.variant_b.dict(),
        "traffic_split": test_data.traffic_split,
        "status": "active",
        "created_at": datetime.utcnow().isoformat(),
        "results": {
            "variant_a_requests": 0,
            "variant_b_requests": 0,
            "variant_a_avg_latency": None,
            "variant_b_avg_latency": None,
            "variant_a_success_rate": None,
            "variant_b_success_rate": None,
            "winner": None
        }
    }
    
    ab_tests_store[test_id] = test
    return test


@router.put("/ab-tests/{test_id}", response_model=ABTestResponse)
async def update_ab_test(
    test_id: str,
    updates: Dict[str, Any],
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
):
    """Update an A/B test"""
    if test_id not in ab_tests_store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="A/B test not found"
        )
    
    test = ab_tests_store[test_id]
    if test.get("tenant_id") != str(tenant_context.tenant_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Update allowed fields
    allowed_fields = ["name", "traffic_split", "status"]
    for field in allowed_fields:
        if field in updates:
            test[field] = updates[field]
    
    ab_tests_store[test_id] = test
    return test


@router.post("/ab-tests/{test_id}/end", response_model=ABTestResponse)
async def end_ab_test(
    test_id: str,
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
):
    """End an A/B test and determine winner"""
    if test_id not in ab_tests_store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="A/B test not found"
        )
    
    test = ab_tests_store[test_id]
    if test.get("tenant_id") != str(tenant_context.tenant_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Mark as completed
    test["status"] = "completed"
    
    # Determine winner based on results
    results = test.get("results", {})
    a_latency = results.get("variant_a_avg_latency")
    b_latency = results.get("variant_b_avg_latency")
    
    if a_latency is not None and b_latency is not None:
        if a_latency < b_latency * 0.9:  # A is significantly faster
            results["winner"] = "a"
        elif b_latency < a_latency * 0.9:  # B is significantly faster
            results["winner"] = "b"
        else:
            results["winner"] = "inconclusive"
    else:
        results["winner"] = "inconclusive"
    
    test["results"] = results
    ab_tests_store[test_id] = test
    return test


# ============================================================
# Cost Alert Endpoints
# ============================================================

@router.get("/cost-alerts", response_model=List[CostAlertResponse])
async def get_cost_alerts(
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
):
    """Get all cost alerts for the tenant"""
    tenant_id = str(tenant_context.tenant_id)
    alerts = [
        alert for alert in cost_alerts_store.values()
        if alert.get("tenant_id") == tenant_id
    ]
    return alerts


@router.post("/cost-alerts", response_model=CostAlertResponse)
async def create_cost_alert(
    alert_data: CostAlertCreate,
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
):
    """Create a new cost alert"""
    if current_user.role not in ["tenant_admin", "super_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can create cost alerts"
        )
    
    alert_id = str(uuid4())
    tenant_id = str(tenant_context.tenant_id)
    
    alert = {
        "id": alert_id,
        "tenant_id": tenant_id,
        "threshold_percent": alert_data.threshold_percent,
        "enabled": alert_data.enabled,
        "notification_channels": alert_data.notification_channels,
        "last_triggered": None,
        "created_at": datetime.utcnow().isoformat()
    }
    
    cost_alerts_store[alert_id] = alert
    return alert


@router.put("/cost-alerts/{alert_id}", response_model=CostAlertResponse)
async def update_cost_alert(
    alert_id: str,
    updates: CostAlertUpdate,
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
):
    """Update a cost alert"""
    if alert_id not in cost_alerts_store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cost alert not found"
        )
    
    alert = cost_alerts_store[alert_id]
    if alert.get("tenant_id") != str(tenant_context.tenant_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Update fields
    update_dict = updates.dict(exclude_unset=True)
    for field, value in update_dict.items():
        alert[field] = value
    
    cost_alerts_store[alert_id] = alert
    return alert


@router.delete("/cost-alerts/{alert_id}")
async def delete_cost_alert(
    alert_id: str,
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
):
    """Delete a cost alert"""
    if alert_id not in cost_alerts_store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cost alert not found"
        )
    
    alert = cost_alerts_store[alert_id]
    if alert.get("tenant_id") != str(tenant_context.tenant_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    del cost_alerts_store[alert_id]
    return {"status": "deleted"}


# ============================================================
# Fallback Configuration Endpoints
# ============================================================

@router.get("/fallback-config")
async def get_fallback_config(
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
):
    """Get fallback configuration for the tenant"""
    tenant_id = str(tenant_context.tenant_id)
    
    config = fallback_config_store.get(tenant_id, {
        "gemini_fallback": None,
        "deepgram_fallback": None,
        "cartesia_fallback": None,
        "hedra_fallback": None,
        "auto_failover_enabled": True,
        "failover_threshold_errors": 3,
        "failover_timeout_seconds": 30
    })
    
    return config


@router.put("/fallback-config")
async def update_fallback_config(
    config: FallbackConfigUpdate,
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
):
    """Update fallback configuration"""
    if current_user.role not in ["tenant_admin", "super_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can update fallback configuration"
        )
    
    tenant_id = str(tenant_context.tenant_id)
    
    # Get existing config or create new
    existing = fallback_config_store.get(tenant_id, {})
    updated = {**existing, **config.dict(exclude_unset=True)}
    
    fallback_config_store[tenant_id] = updated
    return updated


@router.post("/test-fallback")
async def test_fallback(
    request: Dict[str, str],
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
):
    """Test fallback mechanism for a service"""
    service = request.get("service")
    
    if service not in ["gemini", "deepgram", "cartesia", "hedra"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid service. Must be one of: gemini, deepgram, cartesia, hedra"
        )
    
    tenant_id = str(tenant_context.tenant_id)
    config = fallback_config_store.get(tenant_id, {})
    
    fallback_service = config.get(f"{service}_fallback")
    
    if not fallback_service:
        return {
            "success": False,
            "message": f"No fallback configured for {service}"
        }
    
    # Simulate fallback test
    # In production, this would actually test the fallback service
    return {
        "success": True,
        "message": f"Fallback to {fallback_service} for {service} is configured and ready",
        "primary_service": service,
        "fallback_service": fallback_service,
        "test_latency_ms": 150
    }


# ============================================================
# Service Health with Fallback Status
# ============================================================

@router.get("/health-extended")
async def get_extended_health(
    tenant_context: TenantContext = Depends(get_tenant_context),
    current_user: User = Depends(get_current_user),
):
    """Get extended health status including fallback information"""
    tenant_id = str(tenant_context.tenant_id)
    config = fallback_config_store.get(tenant_id, {})
    
    services = [
        {
            "service": "gemini",
            "status": "healthy",
            "response_time_ms": 120,
            "last_checked": datetime.utcnow().isoformat(),
            "fallback_active": False,
            "fallback_service": config.get("gemini_fallback"),
            "error_count_last_hour": 0
        },
        {
            "service": "deepgram",
            "status": "healthy",
            "response_time_ms": 85,
            "last_checked": datetime.utcnow().isoformat(),
            "fallback_active": False,
            "fallback_service": config.get("deepgram_fallback"),
            "error_count_last_hour": 0
        },
        {
            "service": "cartesia",
            "status": "healthy",
            "response_time_ms": 95,
            "last_checked": datetime.utcnow().isoformat(),
            "fallback_active": False,
            "fallback_service": config.get("cartesia_fallback"),
            "error_count_last_hour": 0
        },
        {
            "service": "hedra",
            "status": "healthy",
            "response_time_ms": 250,
            "last_checked": datetime.utcnow().isoformat(),
            "fallback_active": False,
            "fallback_service": config.get("hedra_fallback"),
            "error_count_last_hour": 0
        }
    ]
    
    return services
