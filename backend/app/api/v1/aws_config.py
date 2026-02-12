"""
AWS Configuration API endpoints for super admin
"""
from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db
from ...services.aws_credentials_service import AWSCredentialsService, AWSCredentialsError
from ...schemas.aws_config import (
    AWSCredentialsCreate,
    AWSCredentialsUpdate,
    AWSCredentialsResponse,
    AWSCredentialsTest,
    AWSCredentialsTestResult
)
from ...api.dependencies import require_super_admin, get_current_user
from ...models.user import User

router = APIRouter(prefix="/aws-config", tags=["aws-config"])

@router.post("/credentials", response_model=AWSCredentialsResponse, status_code=status.HTTP_201_CREATED)
async def create_aws_credentials(
    credentials_data: AWSCredentialsCreate,
    current_user: User = Depends(require_super_admin),
    db: AsyncSession = Depends(get_db)
):
    """Create new AWS credentials (super admin only)"""
    service = AWSCredentialsService(db)
    
    try:
        credentials = await service.create_credentials(credentials_data, current_user.id)
        return credentials
    except AWSCredentialsError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.get("/credentials", response_model=List[AWSCredentialsResponse])
async def list_aws_credentials(
    current_user: User = Depends(require_super_admin),
    db: AsyncSession = Depends(get_db)
):
    """List all AWS credentials (super admin only)"""
    service = AWSCredentialsService(db)
    
    try:
        credentials = await service.list_credentials()
        return credentials
    except AWSCredentialsError as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.get("/credentials/{credentials_id}", response_model=AWSCredentialsResponse)
async def get_aws_credentials(
    credentials_id: UUID,
    current_user: User = Depends(require_super_admin),
    db: AsyncSession = Depends(get_db)
):
    """Get AWS credentials by ID (super admin only)"""
    service = AWSCredentialsService(db)
    
    try:
        credentials = await service.get_credentials(credentials_id)
        if not credentials:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Credentials not found")
        return credentials
    except AWSCredentialsError as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.put("/credentials/{credentials_id}", response_model=AWSCredentialsResponse)
async def update_aws_credentials(
    credentials_id: UUID,
    updates: AWSCredentialsUpdate,
    current_user: User = Depends(require_super_admin),
    db: AsyncSession = Depends(get_db)
):
    """Update AWS credentials (super admin only)"""
    service = AWSCredentialsService(db)
    
    try:
        credentials = await service.update_credentials(credentials_id, updates)
        return credentials
    except AWSCredentialsError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.delete("/credentials/{credentials_id}")
async def delete_aws_credentials(
    credentials_id: UUID,
    current_user: User = Depends(require_super_admin),
    db: AsyncSession = Depends(get_db)
):
    """Delete AWS credentials (super admin only)"""
    service = AWSCredentialsService(db)
    
    try:
        deleted = await service.delete_credentials(credentials_id)
        if not deleted:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Credentials not found")
        return {"message": "Credentials deleted successfully"}
    except AWSCredentialsError as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.post("/credentials/test", response_model=AWSCredentialsTestResult)
async def test_aws_credentials(
    test_data: AWSCredentialsTest,
    current_user: User = Depends(require_super_admin),
    db: AsyncSession = Depends(get_db)
):
    """Test AWS credentials validity (super admin only)"""
    service = AWSCredentialsService(db)
    
    try:
        result = await service.test_credentials(test_data)
        return result
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@router.get("/credentials/active/current")
async def get_active_credentials_status(
    current_user: User = Depends(require_super_admin),
    db: AsyncSession = Depends(get_db)
):
    """Get status of active AWS credentials (super admin only)"""
    service = AWSCredentialsService(db)
    
    try:
        active_creds = await service.get_active_credentials()
        return {
            "has_active_credentials": active_creds is not None,
            "message": "Active credentials found" if active_creds else "No active credentials configured"
        }
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))