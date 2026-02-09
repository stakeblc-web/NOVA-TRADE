from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from datetime import datetime
import json
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ws", tags=["WebSocket"])

# Services will be set by main app
manager = None
db = None
auth_service = None

def set_services(ws_manager, database, auth):
    global manager, db, auth_service
    manager = ws_manager
    db = database
    auth_service = auth

@router.websocket("/user/{token}")
async def user_websocket(websocket: WebSocket, token: str):
    """WebSocket endpoint for user's frontend connection"""
    user_id = None
    try:
        # Validate token
        payload = auth_service.decode_token(token)
        if not payload:
            await websocket.close(code=4001, reason="Invalid token")
            return
        
        user_id = payload.get("sub")
        user = await auth_service.get_user_by_id(user_id)
        
        if not user or not user.is_active:
            await websocket.close(code=4001, reason="User not found or inactive")
            return
        
        # Connect user
        await manager.connect_user(websocket, user_id)
        
        # Send initial connection message
        await websocket.send_json({
            "type": "connected",
            "message": "WebSocket connection established",
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Listen for messages
        while True:
            try:
                data = await websocket.receive_json()
                await handle_user_message(user_id, data)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "message": "Invalid JSON"})
    
    except WebSocketDisconnect:
        logger.info(f"User {user_id} disconnected")
    except Exception as e:
        logger.error(f"WebSocket error for user {user_id}: {e}")
    finally:
        if user_id:
            await manager.disconnect_user(websocket, user_id)

@router.websocket("/bridge/{terminal_id}")
async def bridge_websocket(websocket: WebSocket, terminal_id: str, token: str = Query(...)):
    """WebSocket endpoint for MT5 Bridge connections"""
    try:
        # Validate bridge token
        terminal = await db.terminals.find_one({
            "id": terminal_id,
            "bridge_token": token
        })
        
        if not terminal:
            await websocket.close(code=4001, reason="Invalid terminal or token")
            return
        
        user_id = terminal["user_id"]
        
        # Connect bridge
        await manager.connect_bridge(websocket, terminal_id, user_id)
        
        # Update terminal status
        await db.terminals.update_one(
            {"id": terminal_id},
            {"$set": {
                "connection_status": "connected",
                "last_connected": datetime.utcnow(),
                "last_heartbeat": datetime.utcnow()
            }}
        )
        
        # Notify user's frontend
        await manager.send_to_user(user_id, {
            "type": "bridge_connected",
            "terminal_id": terminal_id,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Send acknowledgment to bridge
        await websocket.send_json({
            "type": "connected",
            "terminal_id": terminal_id,
            "message": "Bridge connected successfully"
        })
        
        # Listen for messages from bridge
        while True:
            try:
                data = await websocket.receive_json()
                await handle_bridge_message(terminal_id, user_id, data)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "message": "Invalid JSON"})
    
    except WebSocketDisconnect:
        logger.info(f"Bridge {terminal_id} disconnected")
    except Exception as e:
        logger.error(f"Bridge WebSocket error for {terminal_id}: {e}")
    finally:
        # Update terminal status
        await db.terminals.update_one(
            {"id": terminal_id},
            {"$set": {"connection_status": "disconnected"}}
        )
        await manager.disconnect_bridge(terminal_id)
        
        # Notify user
        if terminal:
            await manager.send_to_user(terminal["user_id"], {
                "type": "bridge_disconnected",
                "terminal_id": terminal_id,
                "timestamp": datetime.utcnow().isoformat()
            })

async def handle_user_message(user_id: str, data: dict):
    """Handle messages from user's frontend"""
    msg_type = data.get("type")
    
    if msg_type == "ping":
        await manager.send_to_user(user_id, {"type": "pong"})
    
    elif msg_type == "subscribe":
        # Subscribe to terminal updates
        terminal_id = data.get("terminal_id")
        if terminal_id:
            logger.info(f"User {user_id} subscribed to terminal {terminal_id}")

async def handle_bridge_message(terminal_id: str, user_id: str, data: dict):
    """Handle messages from MT5 bridge"""
    msg_type = data.get("type")
    
    if msg_type == "heartbeat":
        # Update heartbeat timestamp
        await db.terminals.update_one(
            {"id": terminal_id},
            {"$set": {"last_heartbeat": datetime.utcnow()}}
        )
    
    elif msg_type == "price_update":
        # Broadcast price to user
        await manager.broadcast_price_update(terminal_id, data.get("data", {}))
        
        # Store latest market data
        await db.market_data.update_one(
            {"terminal_id": terminal_id},
            {"$set": {
                **data.get("data", {}),
                "updated_at": datetime.utcnow()
            }},
            upsert=True
        )
    
    elif msg_type == "account_update":
        # Update terminal account info
        account_data = data.get("data", {})
        await db.terminals.update_one(
            {"id": terminal_id},
            {"$set": {
                "account_balance": account_data.get("balance", 0),
                "account_equity": account_data.get("equity", 0),
                "account_margin": account_data.get("margin", 0),
                "free_margin": account_data.get("free_margin", 0),
                "leverage": account_data.get("leverage", 100),
                "updated_at": datetime.utcnow()
            }}
        )
        
        # Broadcast to user
        await manager.broadcast_account_update(terminal_id, account_data)
    
    elif msg_type == "trade_opened":
        # Log trade opened from bridge
        trade_data = data.get("data", {})
        await manager.broadcast_trade_update(terminal_id, {
            "action": "opened",
            **trade_data
        })
    
    elif msg_type == "trade_closed":
        # Log trade closed from bridge
        trade_data = data.get("data", {})
        await manager.broadcast_trade_update(terminal_id, {
            "action": "closed",
            **trade_data
        })
    
    elif msg_type == "candle_data":
        # Store candle data for AI analysis
        candles = data.get("candles", [])
        if candles:
            await db.market_data.update_one(
                {"terminal_id": terminal_id},
                {"$set": {
                    "candles": candles,
                    "candles_updated_at": datetime.utcnow()
                }},
                upsert=True
            )
    
    elif msg_type == "indicators":
        # Store indicator values
        indicators = data.get("indicators", {})
        await db.market_data.update_one(
            {"terminal_id": terminal_id},
            {"$set": {
                **indicators,
                "indicators_updated_at": datetime.utcnow()
            }},
            upsert=True
        )
    
    elif msg_type == "error":
        # Log error from bridge
        logger.error(f"Bridge error for {terminal_id}: {data.get('message')}")
        await manager.send_to_user(user_id, {
            "type": "bridge_error",
            "terminal_id": terminal_id,
            "error": data.get("message")
        })
