from fastapi import WebSocket
from typing import Dict, List, Set, Optional
import asyncio
import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class ConnectionManager:
    """Manage WebSocket connections for real-time updates"""
    
    def __init__(self):
        # User connections (frontend)
        self.user_connections: Dict[str, List[WebSocket]] = {}
        # Bridge connections (MT5 bridges)
        self.bridge_connections: Dict[str, WebSocket] = {}
        # Terminal to user mapping
        self.terminal_user_map: Dict[str, str] = {}
    
    async def connect_user(self, websocket: WebSocket, user_id: str):
        """Connect a user's frontend websocket"""
        await websocket.accept()
        if user_id not in self.user_connections:
            self.user_connections[user_id] = []
        self.user_connections[user_id].append(websocket)
        logger.info(f"User {user_id} connected via WebSocket")
    
    async def disconnect_user(self, websocket: WebSocket, user_id: str):
        """Disconnect a user's frontend websocket"""
        if user_id in self.user_connections:
            if websocket in self.user_connections[user_id]:
                self.user_connections[user_id].remove(websocket)
            if not self.user_connections[user_id]:
                del self.user_connections[user_id]
        logger.info(f"User {user_id} disconnected")
    
    async def connect_bridge(self, websocket: WebSocket, terminal_id: str, user_id: str):
        """Connect an MT5 bridge"""
        await websocket.accept()
        self.bridge_connections[terminal_id] = websocket
        self.terminal_user_map[terminal_id] = user_id
        logger.info(f"MT5 Bridge connected for terminal {terminal_id}")
    
    async def disconnect_bridge(self, terminal_id: str):
        """Disconnect an MT5 bridge"""
        if terminal_id in self.bridge_connections:
            del self.bridge_connections[terminal_id]
        if terminal_id in self.terminal_user_map:
            del self.terminal_user_map[terminal_id]
        logger.info(f"MT5 Bridge disconnected for terminal {terminal_id}")
    
    async def send_to_user(self, user_id: str, message: dict):
        """Send message to all connections of a user"""
        if user_id in self.user_connections:
            dead_connections = []
            for websocket in self.user_connections[user_id]:
                try:
                    await websocket.send_json(message)
                except Exception as e:
                    logger.error(f"Error sending to user {user_id}: {e}")
                    dead_connections.append(websocket)
            
            # Clean up dead connections
            for ws in dead_connections:
                await self.disconnect_user(ws, user_id)
    
    async def send_to_bridge(self, terminal_id: str, message: dict) -> bool:
        """Send message to MT5 bridge"""
        if terminal_id in self.bridge_connections:
            try:
                await self.bridge_connections[terminal_id].send_json(message)
                return True
            except Exception as e:
                logger.error(f"Error sending to bridge {terminal_id}: {e}")
                await self.disconnect_bridge(terminal_id)
        return False
    
    async def broadcast_price_update(self, terminal_id: str, price_data: dict):
        """Broadcast price update to user from their bridge"""
        user_id = self.terminal_user_map.get(terminal_id)
        if user_id:
            await self.send_to_user(user_id, {
                "type": "price_update",
                "terminal_id": terminal_id,
                "data": price_data,
                "timestamp": datetime.utcnow().isoformat()
            })
    
    async def broadcast_trade_update(self, terminal_id: str, trade_data: dict):
        """Broadcast trade update to user"""
        user_id = self.terminal_user_map.get(terminal_id)
        if user_id:
            await self.send_to_user(user_id, {
                "type": "trade_update",
                "terminal_id": terminal_id,
                "data": trade_data,
                "timestamp": datetime.utcnow().isoformat()
            })
    
    async def broadcast_account_update(self, terminal_id: str, account_data: dict):
        """Broadcast account info update to user"""
        user_id = self.terminal_user_map.get(terminal_id)
        if user_id:
            await self.send_to_user(user_id, {
                "type": "account_update",
                "terminal_id": terminal_id,
                "data": account_data,
                "timestamp": datetime.utcnow().isoformat()
            })
    
    def is_bridge_connected(self, terminal_id: str) -> bool:
        """Check if a bridge is connected"""
        return terminal_id in self.bridge_connections
    
    def get_connected_terminals(self, user_id: str) -> List[str]:
        """Get all connected terminals for a user"""
        return [
            terminal_id for terminal_id, uid in self.terminal_user_map.items()
            if uid == user_id
        ]

# Global connection manager instance
manager = ConnectionManager()
