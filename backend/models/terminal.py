from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum
import uuid

class ConnectionStatus(str, Enum):
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"

class MT5Terminal(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    account_id: str
    server: str
    password_encrypted: str
    connection_status: ConnectionStatus = ConnectionStatus.DISCONNECTED
    last_connected: Optional[datetime] = None
    last_heartbeat: Optional[datetime] = None
    bridge_token: str = Field(default_factory=lambda: str(uuid.uuid4()))
    is_active: bool = True
    account_balance: float = 0.0
    account_equity: float = 0.0
    account_margin: float = 0.0
    free_margin: float = 0.0
    leverage: int = 100
    currency: str = "USD"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class MT5TerminalCreate(BaseModel):
    account_id: str
    server: str
    password: str

class MT5TerminalResponse(BaseModel):
    id: str
    user_id: str
    account_id: str
    server: str
    connection_status: ConnectionStatus
    last_connected: Optional[datetime]
    is_active: bool
    account_balance: float
    account_equity: float
    account_margin: float
    free_margin: float
    leverage: int
    currency: str

class MT5AccountInfo(BaseModel):
    balance: float
    equity: float
    margin: float
    free_margin: float
    leverage: int
    currency: str
    profit: float

class MT5PriceData(BaseModel):
    symbol: str = "XAUUSD"
    bid: float
    ask: float
    spread: float
    time: datetime
    volume: float = 0.0

class MT5CandleData(BaseModel):
    time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
