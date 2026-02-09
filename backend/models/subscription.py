from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum
import uuid

class SubscriptionTier(str, Enum):
    FREE = "free"
    STARTER = "starter"
    TRADER = "trader"
    PROFESSIONAL = "professional"

class PaymentMethod(str, Enum):
    USDT_BEP20 = "usdt_bep20"
    USDT_TRC20 = "usdt_trc20"
    STRIPE = "stripe"

class PaymentStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    REFUNDED = "refunded"

class Subscription(BaseModel):
    tier: SubscriptionTier
    name: str
    price: float
    duration_days: int
    max_accounts: int
    profit_share: float
    features: List[str]
    is_active: bool = True

# Default subscription tiers
SUBSCRIPTION_TIERS = {
    SubscriptionTier.FREE: Subscription(
        tier=SubscriptionTier.FREE,
        name="Free Trial",
        price=0,
        duration_days=2,
        max_accounts=1,
        profit_share=0,
        features=[
            "2-day free trial",
            "Demo account only",
            "3 trades per day limit",
            "Basic analytics",
            "Email support"
        ]
    ),
    SubscriptionTier.STARTER: Subscription(
        tier=SubscriptionTier.STARTER,
        name="Starter",
        price=99,
        duration_days=30,
        max_accounts=1,
        profit_share=20,
        features=[
            "1 live MT5 account",
            "All trading features",
            "AI-powered analysis",
            "Real-time signals",
            "Basic support",
            "20% profit share"
        ]
    ),
    SubscriptionTier.TRADER: Subscription(
        tier=SubscriptionTier.TRADER,
        name="Trader",
        price=150,
        duration_days=30,
        max_accounts=2,
        profit_share=15,
        features=[
            "2 live MT5 accounts",
            "All trading features",
            "AI-powered analysis",
            "Real-time signals",
            "Priority support",
            "15% profit share",
            "Advanced analytics"
        ]
    ),
    SubscriptionTier.PROFESSIONAL: Subscription(
        tier=SubscriptionTier.PROFESSIONAL,
        name="Professional",
        price=250,
        duration_days=30,
        max_accounts=3,
        profit_share=15,
        features=[
            "3 live MT5 accounts",
            "All trading features",
            "AI-powered analysis",
            "Real-time signals",
            "VIP support",
            "15% profit share",
            "Advanced analytics",
            "Custom strategies"
        ]
    )
}

class Payment(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    amount: float
    currency: str = "USDT"
    payment_method: PaymentMethod
    transaction_hash: Optional[str] = None
    status: PaymentStatus = PaymentStatus.PENDING
    subscription_tier: SubscriptionTier
    notes: Optional[str] = None
    admin_notes: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    confirmed_at: Optional[datetime] = None
    confirmed_by: Optional[str] = None

class PaymentCreate(BaseModel):
    amount: float
    payment_method: PaymentMethod
    transaction_hash: str
    subscription_tier: SubscriptionTier
