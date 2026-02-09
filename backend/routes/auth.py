from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from datetime import datetime, timedelta
from typing import Optional
from models.user import UserCreate, UserLogin, UserResponse, User
from services.auth import AuthService
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])
security = HTTPBearer()

# This will be set by the main app
auth_service: AuthService = None

def set_auth_service(service: AuthService):
    global auth_service
    auth_service = service

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    """Dependency to get current authenticated user"""
    token = credentials.credentials
    payload = auth_service.decode_token(token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )
    
    user_id = payload.get("sub")
    user = await auth_service.get_user_by_id(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated"
        )
    
    return user

@router.post("/register", response_model=dict)
async def register(user_data: UserCreate):
    """Register a new user with 2-day free trial"""
    try:
        user = await auth_service.create_user(user_data)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Create access token
        token = auth_service.create_access_token({"sub": user.id, "role": user.role.value})
        
        return {
            "message": "Registration successful! You have a 2-day free trial.",
            "access_token": token,
            "token_type": "bearer",
            "user": UserResponse(
                id=user.id,
                email=user.email,
                name=user.name,
                role=user.role,
                subscription_tier=user.subscription_tier,
                trial_ends_at=user.trial_ends_at,
                subscription_expires_at=user.subscription_expires_at,
                is_active=user.is_active,
                created_at=user.created_at,
                total_profit=user.total_profit,
                total_trades=user.total_trades,
                profit_share_percentage=user.profit_share_percentage
            ).dict()
        }
    except Exception as e:
        logger.error(f"Registration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/login", response_model=dict)
async def login(credentials: UserLogin):
    """Authenticate user and return token"""
    user = await auth_service.authenticate_user(credentials.email, credentials.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated"
        )
    
    token = auth_service.create_access_token({"sub": user.id, "role": user.role.value})
    
    # Check subscription status
    subscription_active = True
    subscription_message = None
    
    now = datetime.utcnow()
    if user.subscription_tier.value == "free":
        if user.trial_ends_at and now > user.trial_ends_at:
            subscription_active = False
            subscription_message = "Your free trial has expired. Please upgrade to continue trading."
    elif user.subscription_expires_at and now > user.subscription_expires_at:
        subscription_active = False
        subscription_message = "Your subscription has expired. Please renew to continue trading."
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "subscription_active": subscription_active,
        "subscription_message": subscription_message,
        "user": UserResponse(
            id=user.id,
            email=user.email,
            name=user.name,
            role=user.role,
            subscription_tier=user.subscription_tier,
            trial_ends_at=user.trial_ends_at,
            subscription_expires_at=user.subscription_expires_at,
            is_active=user.is_active,
            created_at=user.created_at,
            total_profit=user.total_profit,
            total_trades=user.total_trades,
            profit_share_percentage=user.profit_share_percentage
        ).dict()
    }

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    """Get current user profile"""
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        name=current_user.name,
        role=current_user.role,
        subscription_tier=current_user.subscription_tier,
        trial_ends_at=current_user.trial_ends_at,
        subscription_expires_at=current_user.subscription_expires_at,
        is_active=current_user.is_active,
        created_at=current_user.created_at,
        total_profit=current_user.total_profit,
        total_trades=current_user.total_trades,
        profit_share_percentage=current_user.profit_share_percentage
    )

@router.post("/refresh", response_model=dict)
async def refresh_token(current_user: User = Depends(get_current_user)):
    """Refresh access token"""
    token = auth_service.create_access_token({"sub": current_user.id, "role": current_user.role.value})
    return {"access_token": token, "token_type": "bearer"}
