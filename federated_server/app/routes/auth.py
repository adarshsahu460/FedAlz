"""
Authentication Routes
=====================

Endpoints for hospital registration, login, and token management.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.database import Hospital, get_db
from ..models.schemas import (
    HospitalRegistration,
    HospitalLogin,
    Token,
    TokenRefresh,
    HospitalProfile
)
from ..services.auth_service import AuthService
from ..utils.security import get_current_hospital

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=HospitalProfile,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new hospital",
    description="""
    Register a new hospital for federated learning participation.
    
    The hospital will be created with:
    - A unique ID (UUID)
    - Hashed password storage
    - Initial verification status: unverified
    
    After registration, hospitals can login to receive JWT tokens.
    """
)
async def register_hospital(
    registration: HospitalRegistration,
    db: AsyncSession = Depends(get_db)
):
    """Register a new hospital."""
    auth_service = AuthService(db)
    
    try:
        hospital, message = await auth_service.register_hospital(registration)
        await db.commit()
        return hospital
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post(
    "/login",
    response_model=Token,
    summary="Hospital login",
    description="""
    Authenticate a hospital and receive JWT tokens.
    
    Returns:
    - access_token: Short-lived token for API access (30 min)
    - refresh_token: Long-lived token for obtaining new access tokens (7 days)
    
    Use the access_token in the Authorization header:
    `Authorization: Bearer <access_token>`
    """
)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db)
):
    """Authenticate hospital and return tokens."""
    auth_service = AuthService(db)
    
    token = await auth_service.authenticate(
        email=form_data.username,  # OAuth2 spec uses 'username' field
        password=form_data.password
    )
    
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    await db.commit()
    return token


@router.post(
    "/login/json",
    response_model=Token,
    summary="Hospital login (JSON)",
    description="Alternative login endpoint accepting JSON body instead of form data."
)
async def login_json(
    credentials: HospitalLogin,
    db: AsyncSession = Depends(get_db)
):
    """Authenticate hospital using JSON body."""
    auth_service = AuthService(db)
    
    token = await auth_service.authenticate(
        email=credentials.email,
        password=credentials.password
    )
    
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    await db.commit()
    return token


@router.post(
    "/refresh",
    response_model=Token,
    summary="Refresh access token",
    description="""
    Get a new access token using a valid refresh token.
    
    Use this when your access token expires to avoid re-authentication.
    """
)
async def refresh_token(
    refresh_request: TokenRefresh,
    db: AsyncSession = Depends(get_db)
):
    """Refresh access token."""
    auth_service = AuthService(db)
    
    token = await auth_service.refresh_tokens(refresh_request.refresh_token)
    
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return token


@router.get(
    "/me",
    response_model=HospitalProfile,
    summary="Get current hospital profile",
    description="Get the profile of the currently authenticated hospital."
)
async def get_current_hospital_profile(
    current_hospital: Hospital = Depends(get_current_hospital)
):
    """Get current hospital's profile."""
    return current_hospital


@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
    summary="Logout",
    description="""
    Logout the current hospital.
    
    Note: JWT tokens are stateless, so this endpoint is mainly for
    client-side token cleanup. Consider implementing token blacklisting
    for production use.
    """
)
async def logout(
    current_hospital: Hospital = Depends(get_current_hospital)
):
    """Logout (client should discard tokens)."""
    return {"message": "Successfully logged out", "hospital_id": current_hospital.id}
