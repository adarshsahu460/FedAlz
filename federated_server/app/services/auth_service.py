"""
Authentication Service
======================

Handles hospital registration, login, and token management.
"""

from datetime import datetime
from typing import Optional, Tuple
import logging

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..models.database import Hospital
from ..models.schemas import HospitalRegistration, Token
from ..utils.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token
)

logger = logging.getLogger(__name__)


class AuthService:
    """Service for handling hospital authentication."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def register_hospital(
        self,
        registration: HospitalRegistration
    ) -> Tuple[Hospital, str]:
        """
        Register a new hospital.
        
        Args:
            registration: Hospital registration data
            
        Returns:
            Tuple of (Hospital object, success message)
            
        Raises:
            ValueError: If email already exists
        """
        # Check if email already exists
        existing = await self.db.execute(
            select(Hospital).where(Hospital.email == registration.email)
        )
        if existing.scalar_one_or_none():
            raise ValueError("Email already registered")
        
        # Create new hospital
        hospital = Hospital(
            name=registration.name,
            email=registration.email,
            hashed_password=hash_password(registration.password),
            location=registration.location,
            is_active=True,
            is_verified=False  # Require manual verification in production
        )
        
        self.db.add(hospital)
        await self.db.flush()  # Get the ID without committing
        
        logger.info(f"New hospital registered: {hospital.name} (ID: {hospital.id})")
        
        return hospital, "Hospital registered successfully"
    
    async def authenticate(
        self,
        email: str,
        password: str
    ) -> Optional[Token]:
        """
        Authenticate a hospital and return tokens.
        
        Args:
            email: Hospital email
            password: Plain text password
            
        Returns:
            Token object if successful, None otherwise
        """
        # Find hospital by email
        result = await self.db.execute(
            select(Hospital).where(Hospital.email == email)
        )
        hospital = result.scalar_one_or_none()
        
        if not hospital:
            logger.warning(f"Login attempt for non-existent email: {email}")
            return None
        
        if not verify_password(password, hospital.hashed_password):
            logger.warning(f"Failed login attempt for: {email}")
            return None
        
        if not hospital.is_active:
            logger.warning(f"Login attempt for inactive hospital: {email}")
            return None
        
        # Update last login
        hospital.last_login = datetime.utcnow()
        
        # Generate tokens
        token_data = {"sub": hospital.id}
        access_token = create_access_token(token_data)
        refresh_token = create_refresh_token(token_data)
        
        logger.info(f"Successful login for hospital: {hospital.name}")
        
        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer"
        )
    
    async def refresh_tokens(self, refresh_token: str) -> Optional[Token]:
        """
        Refresh access token using refresh token.
        
        Args:
            refresh_token: Valid refresh token
            
        Returns:
            New Token object if successful, None otherwise
        """
        payload = decode_token(refresh_token)
        
        if not payload:
            return None
        
        if payload.get("type") != "refresh":
            return None
        
        hospital_id = payload.get("sub")
        if not hospital_id:
            return None
        
        # Verify hospital still exists and is active
        result = await self.db.execute(
            select(Hospital).where(Hospital.id == hospital_id)
        )
        hospital = result.scalar_one_or_none()
        
        if not hospital or not hospital.is_active:
            return None
        
        # Generate new tokens
        token_data = {"sub": hospital.id}
        new_access_token = create_access_token(token_data)
        new_refresh_token = create_refresh_token(token_data)
        
        return Token(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            token_type="bearer"
        )
    
    async def get_hospital_by_id(self, hospital_id: str) -> Optional[Hospital]:
        """Get a hospital by ID."""
        result = await self.db.execute(
            select(Hospital).where(Hospital.id == hospital_id)
        )
        return result.scalar_one_or_none()
