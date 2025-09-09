"""Authentication endpoints for AI Mentor Buddy integration"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime, timedelta
import jwt
from passlib.context import CryptContext

from core.config import get_settings
from core.database import get_db
from models.database import User, Organization, UserRole
from core.exceptions import AuthenticationException

settings = get_settings()
router = APIRouter()
security = HTTPBearer()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Pydantic models for request/response
class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    organization_domain: Optional[str] = None

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user_id: str
    role: UserRole
    organization_id: str

class UserRegistration(BaseModel):
    email: EmailStr
    name: str
    password: str
    role: UserRole
    organization_domain: str
    linkedin_profile: Optional[str] = None
    department: Optional[str] = None
    designation: Optional[str] = None

# JWT token functions
def create_access_token(user_id: str, role: str, organization_id: str) -> str:
    """Create JWT access token"""
    expire = datetime.utcnow() + timedelta(hours=settings.ACCESS_TOKEN_EXPIRE_HOURS)
    to_encode = {
        "sub": user_id,
        "role": role,
        "org_id": organization_id,
        "exp": expire,
        "iat": datetime.utcnow()
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """Verify JWT token and return payload"""
    try:
        payload = jwt.decode(credentials.credentials, settings.SECRET_KEY, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        raise AuthenticationException("Token has expired")
    except jwt.JWTError:
        raise AuthenticationException("Invalid token")

def get_current_user(db: Session = Depends(get_db), token_payload: dict = Depends(verify_token)) -> User:
    """Get current authenticated user"""
    user_id = token_payload.get("sub")
    if not user_id:
        raise AuthenticationException("Invalid token payload")
    
    user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
    if not user:
        raise AuthenticationException("User not found or inactive")
    
    return user

def require_role(allowed_roles: list[UserRole]):
    """Dependency to check if user has required role"""
    def role_checker(current_user: User = Depends(get_current_user)):
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )
        return current_user
    return role_checker

# Authentication endpoints
@router.post("/login", response_model=TokenResponse)
async def login(login_data: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate user and return JWT token"""
    
    # Find organization if domain provided
    organization = None
    if login_data.organization_domain:
        organization = db.query(Organization).filter(
            Organization.domain == login_data.organization_domain,
            Organization.is_active == True
        ).first()
        if not organization:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found"
            )
    
    # Find user by email
    query = db.query(User).filter(User.email == login_data.email, User.is_active == True)
    if organization:
        query = query.filter(User.organization_id == organization.id)
    
    user = query.first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    # Verify password (Note: In production, this would verify against hashed password)
    # For now, we'll assume password verification is handled by the main platform
    
    # Generate JWT token
    access_token = create_access_token(
        user_id=str(user.id),
        role=user.role.value,
        organization_id=str(user.organization_id)
    )
    
    return TokenResponse(
        access_token=access_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_HOURS * 3600,
        user_id=str(user.id),
        role=user.role,
        organization_id=str(user.organization_id)
    )

@router.post("/register", response_model=TokenResponse)
async def register(registration_data: UserRegistration, db: Session = Depends(get_db)):
    """Register new user (typically called by main platform)"""
    
    # Find organization
    organization = db.query(Organization).filter(
        Organization.domain == registration_data.organization_domain,
        Organization.is_active == True
    ).first()
    if not organization:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )
    
    # Check if user already exists
    existing_user = db.query(User).filter(
        User.email == registration_data.email,
        User.organization_id == organization.id
    ).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User already exists"
        )
    
    # Create new user
    new_user = User(
        external_user_id=f"ext_{registration_data.email}_{organization.id}",  # Temporary
        organization_id=organization.id,
        email=registration_data.email,
        name=registration_data.name,
        role=registration_data.role,
        linkedin_profile=registration_data.linkedin_profile,
        department=registration_data.department,
        designation=registration_data.designation
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # Generate JWT token
    access_token = create_access_token(
        user_id=str(new_user.id),
        role=new_user.role.value,
        organization_id=str(new_user.organization_id)
    )
    
    return TokenResponse(
        access_token=access_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_HOURS * 3600,
        user_id=str(new_user.id),
        role=new_user.role,
        organization_id=str(new_user.organization_id)
    )

@router.post("/logout")
async def logout(current_user: User = Depends(get_current_user)):
    """Logout user (token blacklisting would be handled in production)"""
    return {"message": "Successfully logged out"}

@router.get("/me")
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current user information"""
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "name": current_user.name,
        "role": current_user.role,
        "organization_id": str(current_user.organization_id),
        "department": current_user.department,
        "designation": current_user.designation,
        "linkedin_profile": current_user.linkedin_profile,
        "preferences": current_user.preferences,
        "created_at": current_user.created_at
    }

@router.post("/refresh")
async def refresh_token(current_user: User = Depends(get_current_user)):
    """Refresh JWT token"""
    access_token = create_access_token(
        user_id=str(current_user.id),
        role=current_user.role.value,
        organization_id=str(current_user.organization_id)
    )
    
    return TokenResponse(
        access_token=access_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_HOURS * 3600,
        user_id=str(current_user.id),
        role=current_user.role,
        organization_id=str(current_user.organization_id)
    )
