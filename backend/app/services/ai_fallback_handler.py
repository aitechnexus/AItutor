"""
AI Service Fallback Handler
Handles automatic failover between primary and backup AI services
"""
import asyncio
import logging
import time
from typing import Dict, Any, Optional, Callable, TypeVar, Generic
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from uuid import UUID

logger = logging.getLogger(__name__)

T = TypeVar('T')


class ServiceStatus(Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    DOWN = "down"


@dataclass
class ServiceHealth:
    """Health status of a service"""
    service: str
    status: ServiceStatus
    response_time_ms: float = 0.0
    error_count: int = 0
    last_error: Optional[str] = None
    last_checked: datetime = field(default_factory=datetime.utcnow)
    fallback_active: bool = False
    

@dataclass
class FallbackConfig:
    """Configuration for service fallback behavior"""
    primary_service: str
    fallback_service: Optional[str] = None
    error_threshold: int = 3  # Number of errors before failover
    recovery_time_seconds: int = 300  # Time before attempting primary again
    timeout_seconds: float = 30.0
    circuit_breaker_enabled: bool = True


class CircuitBreaker:
    """
    Circuit breaker pattern for service failover
    States: CLOSED (normal) -> OPEN (failed) -> HALF_OPEN (testing recovery)
    """
    
    def __init__(
        self,
        failure_threshold: int = 3,
        recovery_timeout: int = 300,
        success_threshold: int = 2
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.success_threshold = success_threshold
        
        self.failure_count = 0
        self.success_count = 0
        self.state = "CLOSED"
        self.last_failure_time: Optional[datetime] = None
        
    def record_success(self):
        """Record a successful call"""
        if self.state == "HALF_OPEN":
            self.success_count += 1
            if self.success_count >= self.success_threshold:
                self._close()
        elif self.state == "CLOSED":
            self.failure_count = 0
            
    def record_failure(self):
        """Record a failed call"""
        self.failure_count += 1
        self.last_failure_time = datetime.utcnow()
        
        if self.state == "HALF_OPEN":
            self._open()
        elif self.state == "CLOSED" and self.failure_count >= self.failure_threshold:
            self._open()
            
    def can_execute(self) -> bool:
        """Check if we can execute against the primary service"""
        if self.state == "CLOSED":
            return True
        elif self.state == "OPEN":
            # Check if recovery timeout has passed
            if self.last_failure_time:
                elapsed = (datetime.utcnow() - self.last_failure_time).total_seconds()
                if elapsed >= self.recovery_timeout:
                    self._half_open()
                    return True
            return False
        else:  # HALF_OPEN
            return True
            
    def _open(self):
        """Open the circuit (block primary service)"""
        self.state = "OPEN"
        self.success_count = 0
        logger.warning(f"Circuit breaker OPENED after {self.failure_count} failures")
        
    def _half_open(self):
        """Set circuit to half-open (test primary service)"""
        self.state = "HALF_OPEN"
        self.success_count = 0
        logger.info("Circuit breaker HALF_OPEN - testing primary service")
        
    def _close(self):
        """Close the circuit (resume normal operation)"""
        self.state = "CLOSED"
        self.failure_count = 0
        self.success_count = 0
        logger.info("Circuit breaker CLOSED - resumed normal operation")


class AIServiceFallbackHandler:
    """
    Manages fallback between primary and backup AI services
    """
    
    def __init__(self):
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.service_health: Dict[str, ServiceHealth] = {}
        self.fallback_configs: Dict[str, FallbackConfig] = {}
        
        # Initialize default configurations
        self._initialize_defaults()
        
    def _initialize_defaults(self):
        """Initialize default fallback configurations"""
        default_services = [
            ("gemini", "openai"),
            ("deepgram", "whisper"),
            ("cartesia", "elevenlabs"),
            ("hedra", None),
        ]
        
        for primary, fallback in default_services:
            self.fallback_configs[primary] = FallbackConfig(
                primary_service=primary,
                fallback_service=fallback
            )
            self.circuit_breakers[primary] = CircuitBreaker()
            self.service_health[primary] = ServiceHealth(
                service=primary,
                status=ServiceStatus.HEALTHY
            )
    
    def configure_fallback(
        self,
        tenant_id: UUID,
        service: str,
        fallback_service: Optional[str],
        error_threshold: int = 3,
        recovery_time_seconds: int = 300
    ):
        """Configure fallback for a specific service"""
        config_key = f"{tenant_id}:{service}"
        
        self.fallback_configs[config_key] = FallbackConfig(
            primary_service=service,
            fallback_service=fallback_service,
            error_threshold=error_threshold,
            recovery_time_seconds=recovery_time_seconds
        )
        
        self.circuit_breakers[config_key] = CircuitBreaker(
            failure_threshold=error_threshold,
            recovery_timeout=recovery_time_seconds
        )
        
    async def execute_with_fallback(
        self,
        service: str,
        tenant_id: UUID,
        primary_fn: Callable,
        fallback_fn: Optional[Callable] = None,
        *args,
        **kwargs
    ) -> Any:
        """
        Execute a service call with automatic fallback
        
        Args:
            service: Name of the service (e.g., 'gemini', 'deepgram')
            tenant_id: Tenant ID for tenant-specific configuration
            primary_fn: Primary service function to call
            fallback_fn: Optional fallback function if primary fails
            *args, **kwargs: Arguments to pass to the functions
            
        Returns:
            Result from either primary or fallback service
        """
        config_key = f"{tenant_id}:{service}"
        
        # Get or create circuit breaker
        circuit_breaker = self.circuit_breakers.get(
            config_key,
            self.circuit_breakers.get(service)
        )
        
        if not circuit_breaker:
            circuit_breaker = CircuitBreaker()
            self.circuit_breakers[config_key] = circuit_breaker
            
        # Check if we should try primary
        use_primary = circuit_breaker.can_execute()
        
        if use_primary:
            try:
                start_time = time.time()
                result = await self._execute_with_timeout(
                    primary_fn, *args, **kwargs
                )
                duration_ms = (time.time() - start_time) * 1000
                
                # Record success
                circuit_breaker.record_success()
                self._update_health(service, ServiceStatus.HEALTHY, duration_ms)
                
                return result
                
            except Exception as e:
                logger.error(f"Primary service {service} failed: {e}")
                circuit_breaker.record_failure()
                self._update_health(
                    service, 
                    ServiceStatus.DEGRADED, 
                    error=str(e)
                )
                
                # Fall through to fallback
                if not fallback_fn:
                    raise
        
        # Use fallback if available
        if fallback_fn:
            logger.info(f"Using fallback for {service}")
            self._update_health(service, fallback_active=True)
            
            try:
                start_time = time.time()
                result = await self._execute_with_timeout(
                    fallback_fn, *args, **kwargs
                )
                duration_ms = (time.time() - start_time) * 1000
                
                logger.info(f"Fallback for {service} succeeded in {duration_ms:.0f}ms")
                return result
                
            except Exception as e:
                logger.error(f"Fallback for {service} also failed: {e}")
                self._update_health(service, ServiceStatus.DOWN, error=str(e))
                raise
        else:
            # No fallback available
            raise RuntimeError(f"Service {service} is unavailable and no fallback configured")
    
    async def _execute_with_timeout(
        self,
        fn: Callable,
        *args,
        timeout: float = 30.0,
        **kwargs
    ) -> Any:
        """Execute a function with timeout"""
        try:
            if asyncio.iscoroutinefunction(fn):
                return await asyncio.wait_for(
                    fn(*args, **kwargs),
                    timeout=timeout
                )
            else:
                return await asyncio.wait_for(
                    asyncio.get_event_loop().run_in_executor(
                        None, lambda: fn(*args, **kwargs)
                    ),
                    timeout=timeout
                )
        except asyncio.TimeoutError:
            raise TimeoutError(f"Service call timed out after {timeout}s")
            
    def _update_health(
        self,
        service: str,
        status: Optional[ServiceStatus] = None,
        response_time_ms: float = 0.0,
        error: Optional[str] = None,
        fallback_active: bool = False
    ):
        """Update service health status"""
        health = self.service_health.get(service)
        
        if not health:
            health = ServiceHealth(service=service, status=ServiceStatus.HEALTHY)
            self.service_health[service] = health
            
        if status:
            health.status = status
        if response_time_ms:
            health.response_time_ms = response_time_ms
        if error:
            health.error_count += 1
            health.last_error = error
        if fallback_active:
            health.fallback_active = fallback_active
            
        health.last_checked = datetime.utcnow()
        
    def get_health_status(self, service: str) -> ServiceHealth:
        """Get health status for a service"""
        return self.service_health.get(
            service,
            ServiceHealth(service=service, status=ServiceStatus.HEALTHY)
        )
        
    def get_all_health(self) -> Dict[str, ServiceHealth]:
        """Get health status for all services"""
        return self.service_health.copy()
        
    def force_failover(self, service: str, tenant_id: UUID):
        """Force failover to backup service"""
        config_key = f"{tenant_id}:{service}"
        
        if config_key in self.circuit_breakers:
            cb = self.circuit_breakers[config_key]
            cb.failure_count = cb.failure_threshold  # Trigger open state
            cb.record_failure()
            logger.info(f"Forced failover for {service} on tenant {tenant_id}")
        elif service in self.circuit_breakers:
            cb = self.circuit_breakers[service]
            cb.failure_count = cb.failure_threshold
            cb.record_failure()
            logger.info(f"Forced failover for {service}")
            
    def reset_circuit(self, service: str, tenant_id: Optional[UUID] = None):
        """Reset circuit breaker to normal state"""
        if tenant_id:
            config_key = f"{tenant_id}:{service}"
            if config_key in self.circuit_breakers:
                self.circuit_breakers[config_key]._close()
                logger.info(f"Reset circuit for {service} on tenant {tenant_id}")
                return
                
        if service in self.circuit_breakers:
            self.circuit_breakers[service]._close()
            logger.info(f"Reset circuit for {service}")


# Global fallback handler instance
fallback_handler = AIServiceFallbackHandler()


# ============================================================
# Fallback Implementation Functions
# ============================================================

async def gemini_primary(prompt: str, **kwargs) -> Dict[str, Any]:
    """Primary Gemini API call"""
    # This would be the actual Gemini API call
    import google.generativeai as genai
    
    model = genai.GenerativeModel(kwargs.get('model', 'gemini-2.0-flash'))
    response = await model.generate_content_async(prompt)
    
    return {
        "content": response.text,
        "usage": {"total_tokens": len(prompt.split()) * 2}
    }


async def openai_fallback(prompt: str, **kwargs) -> Dict[str, Any]:
    """Fallback to OpenAI API"""
    # This would be the actual OpenAI API call
    # Simulated for now
    logger.info("Using OpenAI as fallback for Gemini")
    
    return {
        "content": f"[OpenAI Fallback] Response for: {prompt[:50]}...",
        "usage": {"total_tokens": len(prompt.split()) * 2},
        "fallback_used": True
    }


async def deepgram_primary(audio_data: bytes, **kwargs) -> Dict[str, Any]:
    """Primary Deepgram API call"""
    # This would be the actual Deepgram API call
    return {
        "transcript": "Transcribed audio content",
        "metadata": {"duration": 10.5}
    }


async def whisper_fallback(audio_data: bytes, **kwargs) -> Dict[str, Any]:
    """Fallback to Whisper API"""
    logger.info("Using Whisper as fallback for Deepgram")
    
    return {
        "transcript": "[Whisper Fallback] Transcribed audio content",
        "metadata": {"duration": 10.5},
        "fallback_used": True
    }
