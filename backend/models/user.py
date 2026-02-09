from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import datetime
from enum import Enum
import uuid

class UserRole(str, Enum):
    USER = "user"
    ADMIN = "admin"

class SubscriptionTierEnum(str, Enum):
    FREE = "free"
    STARTER = "starter"
    TRADER = "trader"
    PROFESSIONAL = "professional"

class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    name: str
    password_hash: str
    role: UserRole = UserRole.USER
    subscription_tier: SubscriptionTierEnum = SubscriptionTierEnum.FREE
    trial_started_at: Optional[datetime] = None
    trial_ends_at: Optional[datetime] = None
    subscription_expires_at: Optional[datetime] = None
    is_active: bool = True
    is_verified: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = None
    total_profit: float = 0.0
    total_trades: int = 0
    profit_share_percentage: float = 20.0

class UserCreate(BaseModel):
    email: EmailStr
    name: str
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: UserRole
    subscription_tier: SubscriptionTierEnum
    trial_ends_at: Optional[datetime]
    subscription_expires_at: Optional[datetime]
    is_active: bool
    created_at: datetime
    total_profit: float
    total_trades: int
    profit_share_percentage: float

class UserUpdate(BaseModel):
    name: Optional[str] = None
    subscription_tier: Optional[SubscriptionTierEnum] = None
    is_active: Optional[bool] = None
    profit_share_percentage: Optional[float] = None
