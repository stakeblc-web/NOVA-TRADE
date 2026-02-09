from fastapi import APIRouter, HTTPException, Depends, status
from typing import List, Optional
from datetime import datetime, timedelta
from pydantic import BaseModel
from models.user import User, UserRole, UserResponse, SubscriptionTierEnum
from models.subscription import (
    Payment, PaymentCreate, PaymentStatus, PaymentMethod,
    SUBSCRIPTION_TIERS, SubscriptionTier
)
from models.settings import AdminSettings, PaymentSettings
from routes.auth import get_current_user
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["Admin"])

db = None

def set_db(database):
    global db
    db = database

async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Require admin role"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user

class UserStatusUpdate(BaseModel):
    is_active: Optional[bool] = None
    subscription_tier: Optional[str] = None
    profit_share_percentage: Optional[float] = None

class PaymentConfirmation(BaseModel):
    payment_id: str
    status: str  # "confirmed" or "rejected"
    admin_notes: Optional[str] = None

class PaymentSettingsUpdate(BaseModel):
    usdt_bep20_address: Optional[str] = None
    usdt_trc20_address: Optional[str] = None
    min_deposit: Optional[float] = None

# ==================== USER MANAGEMENT ====================

@router.get("/users", response_model=List[dict])
async def get_all_users(skip: int = 0, limit: int = 100, 
                       admin: User = Depends(require_admin)):
    """Get all users with details"""
    users = await db.users.find().skip(skip).limit(limit).to_list(limit)
    
    result = []
    for u in users:
        # Get terminal count
        terminal_count = await db.terminals.count_documents({"user_id": u["id"], "is_active": True})
        # Get trade count
        trade_count = await db.trades.count_documents({"user_id": u["id"]})
        
        result.append({
            "id": u["id"],
            "email": u["email"],
            "name": u["name"],
            "role": u.get("role", "user"),
            "subscription_tier": u.get("subscription_tier", "free"),
            "is_active": u.get("is_active", True),
            "created_at": u.get("created_at"),
            "last_login": u.get("last_login"),
            "total_profit": u.get("total_profit", 0),
            "total_trades": trade_count,
            "terminal_count": terminal_count,
            "profit_share_percentage": u.get("profit_share_percentage", 20),
            "trial_ends_at": u.get("trial_ends_at"),
            "subscription_expires_at": u.get("subscription_expires_at")
        })
    
    return result

@router.get("/users/{user_id}", response_model=dict)
async def get_user_details(user_id: str, admin: User = Depends(require_admin)):
    """Get detailed user information"""
    user = await db.users.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get user's terminals
    terminals = await db.terminals.find({"user_id": user_id}).to_list(100)
    # Get recent trades
    trades = await db.trades.find({"user_id": user_id}).sort("created_at", -1).limit(20).to_list(20)
    # Get payments
    payments = await db.payments.find({"user_id": user_id}).sort("created_at", -1).to_list(50)
    
    return {
        "user": {
            "id": user["id"],
            "email": user["email"],
            "name": user["name"],
            "role": user.get("role", "user"),
            "subscription_tier": user.get("subscription_tier", "free"),
            "is_active": user.get("is_active", True),
            "created_at": user.get("created_at"),
            "profit_share_percentage": user.get("profit_share_percentage", 20)
        },
        "terminals": [{
            "id": t["id"],
            "account_id": t["account_id"],
            "server": t["server"],
            "connection_status": t.get("connection_status", "disconnected"),
            "account_balance": t.get("account_balance", 0)
        } for t in terminals],
        "recent_trades": [{
            "id": t["id"],
            "type": t.get("trade_type"),
            "profit_loss": t.get("profit_loss", 0),
            "status": t.get("status"),
            "created_at": t.get("created_at")
        } for t in trades],
        "payments": [{
            "id": p["id"],
            "amount": p["amount"],
            "status": p.get("status"),
            "created_at": p.get("created_at")
        } for p in payments]
    }

@router.put("/users/{user_id}", response_model=dict)
async def update_user(user_id: str, updates: UserStatusUpdate,
                     admin: User = Depends(require_admin)):
    """Update user status/subscription"""
    user = await db.users.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    update_dict = {"updated_at": datetime.utcnow()}
    
    if updates.is_active is not None:
        update_dict["is_active"] = updates.is_active
    
    if updates.subscription_tier:
        update_dict["subscription_tier"] = updates.subscription_tier
        # Set subscription expiry
        tier = SUBSCRIPTION_TIERS.get(SubscriptionTier(updates.subscription_tier))
        if tier and tier.price > 0:
            update_dict["subscription_expires_at"] = datetime.utcnow() + timedelta(days=tier.duration_days)
            update_dict["profit_share_percentage"] = tier.profit_share
    
    if updates.profit_share_percentage is not None:
        update_dict["profit_share_percentage"] = updates.profit_share_percentage
    
    await db.users.update_one({"id": user_id}, {"$set": update_dict})
    
    return {"message": "User updated successfully"}

@router.post("/users/{user_id}/reset-password", response_model=dict)
async def reset_user_password(user_id: str, admin: User = Depends(require_admin)):
    """Reset user password (generates temporary password)"""
    from services.auth import AuthService
    import secrets
    
    user = await db.users.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Generate temporary password
    temp_password = secrets.token_urlsafe(8)
    
    from passlib.context import CryptContext
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    hashed = pwd_context.hash(temp_password)
    
    await db.users.update_one(
        {"id": user_id},
        {"$set": {"password_hash": hashed, "updated_at": datetime.utcnow()}}
    )
    
    return {
        "message": "Password reset successful",
        "temporary_password": temp_password,
        "note": "Please share this with the user securely"
    }

# ==================== PAYMENT MANAGEMENT ====================

@router.get("/payments", response_model=List[dict])
async def get_all_payments(status: Optional[str] = None,
                          skip: int = 0, limit: int = 100,
                          admin: User = Depends(require_admin)):
    """Get all payments"""
    query = {}
    if status:
        query["status"] = status
    
    payments = await db.payments.find(query).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    result = []
    for p in payments:
        # Get user info
        user = await db.users.find_one({"id": p["user_id"]})
        result.append({
            **p,
            "user_email": user["email"] if user else "Unknown",
            "user_name": user["name"] if user else "Unknown"
        })
    
    return result

@router.post("/payments/confirm", response_model=dict)
async def confirm_payment(confirmation: PaymentConfirmation,
                         admin: User = Depends(require_admin)):
    """Confirm or reject a payment"""
    payment = await db.payments.find_one({"id": confirmation.payment_id})
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    if payment.get("status") != PaymentStatus.PENDING.value:
        raise HTTPException(status_code=400, detail="Payment already processed")
    
    update_dict = {
        "status": confirmation.status,
        "admin_notes": confirmation.admin_notes,
        "confirmed_at": datetime.utcnow(),
        "confirmed_by": admin.id
    }
    
    await db.payments.update_one({"id": confirmation.payment_id}, {"$set": update_dict})
    
    # If confirmed, update user subscription
    if confirmation.status == "confirmed":
        tier = SUBSCRIPTION_TIERS.get(SubscriptionTier(payment["subscription_tier"]))
        if tier:
            await db.users.update_one(
                {"id": payment["user_id"]},
                {"$set": {
                    "subscription_tier": payment["subscription_tier"],
                    "subscription_expires_at": datetime.utcnow() + timedelta(days=tier.duration_days),
                    "profit_share_percentage": tier.profit_share,
                    "updated_at": datetime.utcnow()
                }}
            )
    
    return {"message": f"Payment {confirmation.status}"}

# ==================== SETTINGS MANAGEMENT ====================

@router.get("/settings/payment", response_model=dict)
async def get_payment_settings(admin: User = Depends(require_admin)):
    """Get payment settings"""
    settings = await db.settings.find_one({"id": "payment_settings"})
    if not settings:
        settings = PaymentSettings().dict()
        await db.settings.insert_one(settings)
    return settings

@router.put("/settings/payment", response_model=dict)
async def update_payment_settings(updates: PaymentSettingsUpdate,
                                 admin: User = Depends(require_admin)):
    """Update payment settings"""
    update_dict = {k: v for k, v in updates.dict().items() if v is not None}
    update_dict["updated_at"] = datetime.utcnow()
    update_dict["updated_by"] = admin.id
    
    await db.settings.update_one(
        {"id": "payment_settings"},
        {"$set": update_dict},
        upsert=True
    )
    
    return {"message": "Payment settings updated"}

# ==================== STATISTICS ====================

@router.get("/stats/overview", response_model=dict)
async def get_admin_stats(admin: User = Depends(require_admin)):
    """Get platform-wide statistics"""
    now = datetime.utcnow()
    today = datetime.combine(now.date(), datetime.min.time())
    
    # User stats
    total_users = await db.users.count_documents({})
    active_users = await db.users.count_documents({"is_active": True})
    new_users_today = await db.users.count_documents({"created_at": {"$gte": today}})
    
    # Subscription breakdown
    free_users = await db.users.count_documents({"subscription_tier": "free"})
    starter_users = await db.users.count_documents({"subscription_tier": "starter"})
    trader_users = await db.users.count_documents({"subscription_tier": "trader"})
    pro_users = await db.users.count_documents({"subscription_tier": "professional"})
    
    # Trading stats
    total_trades = await db.trades.count_documents({})
    trades_today = await db.trades.count_documents({"created_at": {"$gte": today}})
    
    # Get total profit/loss
    pipeline = [
        {"$group": {"_id": None, "total_pnl": {"$sum": "$profit_loss"}}}
    ]
    pnl_result = await db.trades.aggregate(pipeline).to_list(1)
    total_pnl = pnl_result[0]["total_pnl"] if pnl_result else 0
    
    # Payment stats
    pending_payments = await db.payments.count_documents({"status": "pending"})
    confirmed_payments = await db.payments.count_documents({"status": "confirmed"})
    
    # Revenue calculation
    revenue_pipeline = [
        {"$match": {"status": "confirmed"}},
        {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
    ]
    revenue_result = await db.payments.aggregate(revenue_pipeline).to_list(1)
    total_revenue = revenue_result[0]["total"] if revenue_result else 0
    
    # Active bots
    active_bots = await db.bot_settings.count_documents({"is_bot_active": True})
    
    return {
        "users": {
            "total": total_users,
            "active": active_users,
            "new_today": new_users_today,
            "by_tier": {
                "free": free_users,
                "starter": starter_users,
                "trader": trader_users,
                "professional": pro_users
            }
        },
        "trading": {
            "total_trades": total_trades,
            "trades_today": trades_today,
            "total_pnl": round(total_pnl, 2),
            "active_bots": active_bots
        },
        "revenue": {
            "total": round(total_revenue, 2),
            "pending_payments": pending_payments,
            "confirmed_payments": confirmed_payments
        }
    }

@router.get("/stats/activity-logs", response_model=List[dict])
async def get_activity_logs(limit: int = 50, admin: User = Depends(require_admin)):
    """Get recent platform activity"""
    logs = await db.activity_logs.find().sort("created_at", -1).limit(limit).to_list(limit)
    return logs
