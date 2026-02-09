from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from datetime import datetime, timedelta
import json
import logging
import asyncio

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ws", tags=["WebSocket"])

# Services will be set by main app
manager = None
db = None
auth_service = None

# Track active connections to prevent duplicates
active_bridge_connections = {}  # terminal_id -> websocket
active_user_connections = {}    # user_id -> [websockets]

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
        
        # Accept connection
        await websocket.accept()
        
        # Track connection
        if user_id not in active_user_connections:
            active_user_connections[user_id] = []
        active_user_connections[user_id].append(websocket)
        
        logger.info(f"User {user_id} connected via WebSocket")
        
        # Send initial status with all connected terminals
        terminals = await db.terminals.find({"user_id": user_id, "is_active": True}).to_list(100)
        terminal_statuses = []
        for t in terminals:
            terminal_statuses.append({
                "terminal_id": t["id"],
                "connected": t["id"] in active_bridge_connections,
                "account_id": t.get("account_id"),
                "balance": t.get("account_balance", 0),
                "last_heartbeat": t.get("last_heartbeat").isoformat() if t.get("last_heartbeat") else None
            })
        
        await websocket.send_json({
            "type": "connected",
            "message": "WebSocket connection established",
            "terminals": terminal_statuses,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Listen for messages
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_json(), timeout=60)
                await handle_user_message(user_id, data, websocket)
            except asyncio.TimeoutError:
                # Send ping to keep connection alive
                try:
                    await websocket.send_json({"type": "ping"})
                except:
                    break
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "message": "Invalid JSON"})
    
    except WebSocketDisconnect:
        logger.info(f"User {user_id} disconnected")
    except Exception as e:
        logger.error(f"User WebSocket error: {e}")
    finally:
        if user_id and user_id in active_user_connections:
            if websocket in active_user_connections[user_id]:
                active_user_connections[user_id].remove(websocket)
            if not active_user_connections[user_id]:
                del active_user_connections[user_id]


@router.websocket("/bridge/{terminal_id}")
async def bridge_websocket(websocket: WebSocket, terminal_id: str, token: str = Query(...)):
    """WebSocket endpoint for MT5 Bridge connections"""
    user_id = None
    
    try:
        # Validate bridge token
        terminal = await db.terminals.find_one({
            "id": terminal_id,
            "bridge_token": token
        })
        
        if not terminal:
            logger.warning(f"Invalid terminal or token for {terminal_id}")
            await websocket.close(code=4001, reason="Invalid terminal or token")
            return
        
        user_id = terminal["user_id"]
        
        # CHECK FOR DUPLICATE CONNECTION
        if terminal_id in active_bridge_connections:
            logger.warning(f"Terminal {terminal_id} already connected - rejecting duplicate")
            await websocket.close(code=4002, reason="Terminal already connected. Disconnect first.")
            return
        
        # Accept connection
        await websocket.accept()
        
        # Register connection
        active_bridge_connections[terminal_id] = websocket
        
        # Update terminal status in database
        await db.terminals.update_one(
            {"id": terminal_id},
            {"$set": {
                "connection_status": "connected",
                "last_connected": datetime.utcnow(),
                "last_heartbeat": datetime.utcnow()
            }}
        )
        
        logger.info(f"Bridge connected for terminal {terminal_id}")
        
        # Notify user's frontend immediately
        await notify_user(user_id, {
            "type": "bridge_connected",
            "terminal_id": terminal_id,
            "status": "connected",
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
                data = await asyncio.wait_for(websocket.receive_json(), timeout=30)
                await handle_bridge_message(terminal_id, user_id, data, websocket)
            except asyncio.TimeoutError:
                # No message for 30s - check if still alive
                try:
                    await websocket.send_json({"type": "ping"})
                except:
                    break
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "message": "Invalid JSON"})
    
    except WebSocketDisconnect:
        logger.info(f"Bridge {terminal_id} disconnected")
    except Exception as e:
        logger.error(f"Bridge WebSocket error for {terminal_id}: {e}")
    finally:
        # Clean up connection
        if terminal_id in active_bridge_connections:
            del active_bridge_connections[terminal_id]
        
        # Update terminal status
        await db.terminals.update_one(
            {"id": terminal_id},
            {"$set": {"connection_status": "disconnected"}}
        )
        
        # Notify user's frontend
        if user_id:
            await notify_user(user_id, {
                "type": "bridge_disconnected",
                "terminal_id": terminal_id,
                "status": "disconnected",
                "timestamp": datetime.utcnow().isoformat()
            })


async def notify_user(user_id: str, message: dict):
    """Send message to all of user's connected frontends"""
    if user_id in active_user_connections:
        dead_connections = []
        for ws in active_user_connections[user_id]:
            try:
                await ws.send_json(message)
            except Exception as e:
                logger.error(f"Failed to notify user {user_id}: {e}")
                dead_connections.append(ws)
        
        # Clean up dead connections
        for ws in dead_connections:
            active_user_connections[user_id].remove(ws)


async def handle_user_message(user_id: str, data: dict, websocket: WebSocket):
    """Handle messages from user's frontend"""
    msg_type = data.get("type")
    
    if msg_type == "ping":
        await websocket.send_json({"type": "pong"})
    
    elif msg_type == "pong":
        pass  # Response to our ping
    
    elif msg_type == "get_status":
        # Get all terminal statuses
        terminals = await db.terminals.find({"user_id": user_id, "is_active": True}).to_list(100)
        statuses = []
        for t in terminals:
            statuses.append({
                "terminal_id": t["id"],
                "connected": t["id"] in active_bridge_connections,
                "account_id": t.get("account_id"),
                "balance": t.get("account_balance", 0)
            })
        await websocket.send_json({"type": "status_update", "terminals": statuses})
    
    elif msg_type == "subscribe":
        terminal_id = data.get("terminal_id")
        logger.info(f"User {user_id} subscribed to terminal {terminal_id}")


async def handle_bridge_message(terminal_id: str, user_id: str, data: dict, websocket: WebSocket):
    """Handle messages from MT5 bridge"""
    msg_type = data.get("type")
    
    if msg_type == "heartbeat":
        # Update last heartbeat
        await db.terminals.update_one(
            {"id": terminal_id},
            {"$set": {"last_heartbeat": datetime.utcnow()}}
        )
        
        # Send acknowledgment back to bridge
        await websocket.send_json({
            "type": "heartbeat_ack",
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Also notify user frontend of the heartbeat (confirms bridge is alive)
        heartbeat_data = data.get("data", {})
        await notify_user(user_id, {
            "type": "bridge_heartbeat",
            "terminal_id": terminal_id,
            "mt5_connected": heartbeat_data.get("mt5_connected", False),
            "bot_active": heartbeat_data.get("bot_active", False),
            "timestamp": datetime.utcnow().isoformat()
        })
    
    elif msg_type == "price_update":
        price_data = data.get("data", {})
        
        # Store in database
        await db.market_data.update_one(
            {"terminal_id": terminal_id},
            {"$set": {
                **price_data,
                "updated_at": datetime.utcnow()
            }},
            upsert=True
        )
        
        # Forward to user's frontend
        await notify_user(user_id, {
            "type": "price_update",
            "terminal_id": terminal_id,
            "data": price_data,
            "timestamp": datetime.utcnow().isoformat()
        })
    
    elif msg_type == "account_update":
        account_data = data.get("data", {})
        
        # Update terminal record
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
        
        # Forward to user's frontend
        await notify_user(user_id, {
            "type": "account_update",
            "terminal_id": terminal_id,
            "data": account_data,
            "timestamp": datetime.utcnow().isoformat()
        })
    
    elif msg_type == "candle_data":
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
        indicators = data.get("indicators", {})
        await db.market_data.update_one(
            {"terminal_id": terminal_id},
            {"$set": {
                **indicators,
                "indicators_updated_at": datetime.utcnow()
            }},
            upsert=True
        )
    
    elif msg_type == "trade_opened":
        trade_data = data.get("data", {})
        await notify_user(user_id, {
            "type": "trade_update",
            "terminal_id": terminal_id,
            "action": "opened",
            "data": trade_data,
            "timestamp": datetime.utcnow().isoformat()
        })
    
    elif msg_type == "trade_closed":
        trade_data = data.get("data", {})
        await notify_user(user_id, {
            "type": "trade_update",
            "terminal_id": terminal_id,
            "action": "closed",
            "data": trade_data,
            "timestamp": datetime.utcnow().isoformat()
        })
    
    elif msg_type == "error":
        logger.error(f"Bridge error for {terminal_id}: {data.get('message')}")
        await notify_user(user_id, {
            "type": "bridge_error",
            "terminal_id": terminal_id,
            "error": data.get("message")
        })


# Helper function to check if terminal is connected
def is_terminal_connected(terminal_id: str) -> bool:
    return terminal_id in active_bridge_connections


# Helper to send command to bridge
async def send_to_bridge(terminal_id: str, message: dict) -> bool:
    if terminal_id in active_bridge_connections:
        try:
            await active_bridge_connections[terminal_id].send_json(message)
            return True
        except Exception as e:
            logger.error(f"Failed to send to bridge {terminal_id}: {e}")
    return False
