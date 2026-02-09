from fastapi import APIRouter, HTTPException, Depends, status
from typing import List, Optional
from datetime import datetime
from models.terminal import (
    MT5Terminal, MT5TerminalCreate, MT5TerminalResponse, 
    ConnectionStatus, MT5AccountInfo, MT5PriceData
)
from models.user import User
from routes.auth import get_current_user
from services.websocket_manager import manager
from cryptography.fernet import Fernet
import os
import logging
import uuid

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/terminals", tags=["MT5 Terminals"])

# Database reference will be set by main app
db = None

def set_db(database):
    global db
    db = database

# Encryption for passwords
def get_cipher():
    key = os.environ.get("ENCRYPTION_KEY", Fernet.generate_key().decode())
    return Fernet(key.encode() if isinstance(key, str) else key)

@router.post("/connect", response_model=dict)
async def connect_terminal(terminal_data: MT5TerminalCreate, 
                          current_user: User = Depends(get_current_user)):
    """Register a new MT5 terminal connection"""
    # Check subscription limits
    from models.subscription import SUBSCRIPTION_TIERS, SubscriptionTier
    
    tier = SUBSCRIPTION_TIERS.get(SubscriptionTier(current_user.subscription_tier.value))
    if not tier:
        raise HTTPException(status_code=400, detail="Invalid subscription tier")
    
    # Count existing terminals
    existing_count = await db.terminals.count_documents({
        "user_id": current_user.id,
        "is_active": True
    })
    
    if existing_count >= tier.max_accounts:
        raise HTTPException(
            status_code=403,
            detail=f"Your {tier.name} plan allows only {tier.max_accounts} MT5 account(s). Please upgrade to add more."
        )
    
    # Check if terminal already exists
    existing = await db.terminals.find_one({
        "user_id": current_user.id,
        "account_id": terminal_data.account_id,
        "server": terminal_data.server
    })
    
    if existing:
        # Update existing terminal
        bridge_token = existing.get("bridge_token", str(uuid.uuid4()))
        await db.terminals.update_one(
            {"id": existing["id"]},
            {"$set": {
                "is_active": True,
                "connection_status": ConnectionStatus.DISCONNECTED.value,
                "updated_at": datetime.utcnow()
            }}
        )
        terminal_id = existing["id"]
    else:
        # Create new terminal
        cipher = get_cipher()
        encrypted_password = cipher.encrypt(terminal_data.password.encode()).decode()
        bridge_token = str(uuid.uuid4())
        
        terminal = MT5Terminal(
            user_id=current_user.id,
            account_id=terminal_data.account_id,
            server=terminal_data.server,
            password_encrypted=encrypted_password,
            bridge_token=bridge_token
        )
        
        await db.terminals.insert_one(terminal.dict())
        terminal_id = terminal.id
    
    logger.info(f"Terminal {terminal_data.account_id} registered for user {current_user.id}")
    
    return {
        "message": "Terminal registered successfully",
        "terminal_id": terminal_id,
        "bridge_token": bridge_token,
        "bridge_url": f"wss://your-domain.com/api/ws/bridge/{terminal_id}",
        "instructions": "Download and run the MT5 Bridge application with this token to connect."
    }

@router.get("/", response_model=List[MT5TerminalResponse])
async def get_terminals(current_user: User = Depends(get_current_user)):
    """Get all terminals for current user"""
    terminals = await db.terminals.find({
        "user_id": current_user.id,
        "is_active": True
    }).to_list(100)
    
    return [
        MT5TerminalResponse(
            id=t["id"],
            user_id=t["user_id"],
            account_id=t["account_id"],
            server=t["server"],
            connection_status=ConnectionStatus(t.get("connection_status", "disconnected")),
            last_connected=t.get("last_connected"),
            is_active=t.get("is_active", True),
            account_balance=t.get("account_balance", 0),
            account_equity=t.get("account_equity", 0),
            account_margin=t.get("account_margin", 0),
            free_margin=t.get("free_margin", 0),
            leverage=t.get("leverage", 100),
            currency=t.get("currency", "USD")
        )
        for t in terminals
    ]

@router.get("/{terminal_id}", response_model=MT5TerminalResponse)
async def get_terminal(terminal_id: str, current_user: User = Depends(get_current_user)):
    """Get specific terminal details"""
    terminal = await db.terminals.find_one({
        "id": terminal_id,
        "user_id": current_user.id
    })
    
    if not terminal:
        raise HTTPException(status_code=404, detail="Terminal not found")
    
    return MT5TerminalResponse(
        id=terminal["id"],
        user_id=terminal["user_id"],
        account_id=terminal["account_id"],
        server=terminal["server"],
        connection_status=ConnectionStatus(terminal.get("connection_status", "disconnected")),
        last_connected=terminal.get("last_connected"),
        is_active=terminal.get("is_active", True),
        account_balance=terminal.get("account_balance", 0),
        account_equity=terminal.get("account_equity", 0),
        account_margin=terminal.get("account_margin", 0),
        free_margin=terminal.get("free_margin", 0),
        leverage=terminal.get("leverage", 100),
        currency=terminal.get("currency", "USD")
    )

@router.get("/{terminal_id}/status", response_model=dict)
async def get_terminal_status(terminal_id: str, current_user: User = Depends(get_current_user)):
    """Get terminal connection status"""
    terminal = await db.terminals.find_one({
        "id": terminal_id,
        "user_id": current_user.id
    })
    
    if not terminal:
        raise HTTPException(status_code=404, detail="Terminal not found")
    
    is_bridge_connected = manager.is_bridge_connected(terminal_id)
    
    return {
        "terminal_id": terminal_id,
        "connection_status": terminal.get("connection_status", "disconnected"),
        "bridge_connected": is_bridge_connected,
        "last_heartbeat": terminal.get("last_heartbeat"),
        "account_balance": terminal.get("account_balance", 0),
        "account_equity": terminal.get("account_equity", 0)
    }

@router.delete("/{terminal_id}")
async def disconnect_terminal(terminal_id: str, current_user: User = Depends(get_current_user)):
    """Disconnect/deactivate a terminal"""
    terminal = await db.terminals.find_one({
        "id": terminal_id,
        "user_id": current_user.id
    })
    
    if not terminal:
        raise HTTPException(status_code=404, detail="Terminal not found")
    
    await db.terminals.update_one(
        {"id": terminal_id},
        {"$set": {
            "is_active": False,
            "connection_status": ConnectionStatus.DISCONNECTED.value,
            "updated_at": datetime.utcnow()
        }}
    )
    
    return {"message": "Terminal disconnected successfully"}

@router.get("/{terminal_id}/bridge-token", response_model=dict)
async def get_bridge_token(terminal_id: str, current_user: User = Depends(get_current_user)):
    """Get bridge token for terminal (for reconnection)"""
    terminal = await db.terminals.find_one({
        "id": terminal_id,
        "user_id": current_user.id
    })
    
    if not terminal:
        raise HTTPException(status_code=404, detail="Terminal not found")
    
    return {
        "terminal_id": terminal_id,
        "bridge_token": terminal.get("bridge_token"),
        "account_id": terminal.get("account_id"),
        "server": terminal.get("server")
    }
