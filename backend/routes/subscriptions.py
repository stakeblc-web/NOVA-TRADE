from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
from datetime import datetime, timedelta
from pydantic import BaseModel
from models.user import User
from models.subscription import (
    Payment, PaymentCreate, PaymentStatus, PaymentMethod,
    SUBSCRIPTION_TIERS, SubscriptionTier, Subscription
)
from routes.auth import get_current_user
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions"])

db = None

def set_db(database):
    global db
    db = database

class UpgradeRequest(BaseModel):
    tier: str
    payment_method: str
    transaction_hash: str

@router.get("/tiers", response_model=List[dict])
async def get_subscription_tiers():
    """Get all subscription tiers with features"""
    return [
        {
            "tier": tier.tier.value,
            "name": tier.name,
            "price": tier.price,
            "duration_days": tier.duration_days,
            "max_accounts": tier.max_accounts,
            "profit_share": tier.profit_share,
            "features": tier.features,
            "is_popular": tier.tier == SubscriptionTier.TRADER  # Mark Trader as popular
        }
        for tier in SUBSCRIPTION_TIERS.values()
    ]

@router.get("/my-subscription", response_model=dict)
async def get_my_subscription(current_user: User = Depends(get_current_user)):
    """Get current user's subscription details"""
    tier = SUBSCRIPTION_TIERS.get(SubscriptionTier(current_user.subscription_tier.value))
    
    now = datetime.utcnow()
    is_active = True
    days_remaining = None
    
    if current_user.subscription_tier.value == "free":
        if current_user.trial_ends_at:
            days_remaining = (current_user.trial_ends_at - now).days
            is_active = days_remaining >= 0
    elif current_user.subscription_expires_at:
        days_remaining = (current_user.subscription_expires_at - now).days
        is_active = days_remaining >= 0
    
    return {
        "tier": current_user.subscription_tier.value,
        "name": tier.name if tier else "Free",
        "is_active": is_active,
        "days_remaining": max(0, days_remaining) if days_remaining else None,
        "expires_at": (current_user.subscription_expires_at or current_user.trial_ends_at),
        "profit_share": current_user.profit_share_percentage,
        "features": tier.features if tier else [],
        "can_upgrade": current_user.subscription_tier.value != "professional"
    }

@router.get("/payment-methods", response_model=dict)
async def get_payment_methods():
    """Get available payment methods and addresses"""
    settings = await db.settings.find_one({"id": "payment_settings"})
    
    return {
        "methods": [
            {
                "id": "usdt_bep20",
                "name": "USDT (BEP-20)",
                "network": "Binance Smart Chain",
                "address": settings.get("usdt_bep20_address", "") if settings else "",
                "icon": "usdt"
            },
            {
                "id": "usdt_trc20",
                "name": "USDT (TRC-20)",
                "network": "Tron Network",
                "address": settings.get("usdt_trc20_address", "") if settings else "",
                "icon": "usdt"
            },
            {
                "id": "stripe",
                "name": "Credit Card (Stripe)",
                "network": "Coming Soon",
                "address": None,
                "icon": "credit-card",
                "disabled": True
            }
        ],
        "min_deposit": settings.get("min_deposit", 50) if settings else 50
    }

@router.post("/upgrade", response_model=dict)
async def request_upgrade(request: UpgradeRequest, 
                         current_user: User = Depends(get_current_user)):
    """Submit upgrade payment for approval"""
    # Validate tier
    try:
        target_tier = SubscriptionTier(request.tier)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid subscription tier")
    
    tier_info = SUBSCRIPTION_TIERS.get(target_tier)
    if not tier_info:
        raise HTTPException(status_code=400, detail="Invalid subscription tier")
    
    # Validate payment method
    try:
        payment_method = PaymentMethod(request.payment_method)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payment method")
    
    if payment_method == PaymentMethod.STRIPE:
        raise HTTPException(status_code=400, detail="Stripe payments coming soon")
    
    # Check for existing pending payment
    existing = await db.payments.find_one({
        "user_id": current_user.id,
        "status": PaymentStatus.PENDING.value
    })
    
    if existing:
        raise HTTPException(
            status_code=400,
            detail="You have a pending payment. Please wait for admin approval or contact support."
        )
    
    # Create payment record
    payment = Payment(
        user_id=current_user.id,
        amount=tier_info.price,
        payment_method=payment_method,
        transaction_hash=request.transaction_hash,
        subscription_tier=target_tier,
        status=PaymentStatus.PENDING
    )
    
    await db.payments.insert_one(payment.dict())
    
    # Log activity
    await db.activity_logs.insert_one({
        "user_id": current_user.id,
        "action": "subscription_upgrade_requested",
        "details": f"Requested upgrade to {tier_info.name} - ${tier_info.price}",
        "created_at": datetime.utcnow()
    })
    
    return {
        "message": "Payment submitted successfully. Admin will verify and approve within 24 hours.",
        "payment_id": payment.id,
        "status": "pending",
        "amount": tier_info.price,
        "tier": target_tier.value
    }

@router.get("/payment-history", response_model=List[dict])
async def get_payment_history(current_user: User = Depends(get_current_user)):
    """Get user's payment history"""
    payments = await db.payments.find({"user_id": current_user.id}).sort("created_at", -1).to_list(50)
    
    return [
        {
            "id": p["id"],
            "amount": p["amount"],
            "currency": p.get("currency", "USDT"),
            "payment_method": p["payment_method"],
            "transaction_hash": p.get("transaction_hash"),
            "status": p["status"],
            "subscription_tier": p["subscription_tier"],
            "created_at": p["created_at"],
            "confirmed_at": p.get("confirmed_at")
        }
        for p in payments
    ]
