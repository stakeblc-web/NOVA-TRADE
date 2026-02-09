from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
import uuid

class TradeType(str, Enum):
    BUY = "buy"
    SELL = "sell"

class TradeStatus(str, Enum):
    PENDING = "pending"
    OPEN = "open"
    PARTIAL_CLOSED = "partial_closed"
    CLOSED = "closed"
    CANCELLED = "cancelled"

class CloseReason(str, Enum):
    TP1 = "tp1"
    TP2 = "tp2"
    TP3 = "tp3"
    STOP_LOSS = "stop_loss"
    TRAILING_STOP = "trailing_stop"
    MANUAL = "manual"
    DAILY_LIMIT = "daily_limit"
    NEWS_FILTER = "news_filter"

class TradingMode(str, Enum):
    AGGRESSIVE = "aggressive"
    NORMAL = "normal"
    CONSERVATIVE = "conservative"

class TradingSession(str, Enum):
    LONDON = "london"
    NEW_YORK = "new_york"
    ASIAN = "asian"
    OVERNIGHT = "overnight"

class Trade(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    terminal_id: str
    mt5_ticket: Optional[int] = None
    symbol: str = "XAUUSD"
    trade_type: TradeType
    lot_size: float
    entry_price: float
    current_price: Optional[float] = None
    stop_loss: float
    take_profit_1: float
    take_profit_2: float
    take_profit_3: float
    status: TradeStatus = TradeStatus.PENDING
    close_reason: Optional[CloseReason] = None
    close_price: Optional[float] = None
    profit_loss: float = 0.0
    commission: float = 0.0
    swap: float = 0.0
    trading_mode: TradingMode
    trading_session: TradingSession
    entry_reasons: List[str] = []
    ai_analysis: Optional[str] = None
    confluence_factors: Dict[str, Any] = {}
    opened_at: datetime = Field(default_factory=datetime.utcnow)
    closed_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

class TradeCreate(BaseModel):
    terminal_id: str
    trade_type: TradeType
    lot_size: float
    entry_price: float
    stop_loss: float
    take_profit_1: float
    take_profit_2: float
    take_profit_3: float
    trading_mode: TradingMode
    trading_session: TradingSession
    entry_reasons: List[str] = []
    confluence_factors: Dict[str, Any] = {}

class TradeResponse(BaseModel):
    id: str
    user_id: str
    terminal_id: str
    mt5_ticket: Optional[int]
    symbol: str
    trade_type: TradeType
    lot_size: float
    entry_price: float
    current_price: Optional[float]
    stop_loss: float
    take_profit_1: float
    take_profit_2: float
    take_profit_3: float
    status: TradeStatus
    close_reason: Optional[CloseReason]
    profit_loss: float
    trading_mode: TradingMode
    trading_session: TradingSession
    entry_reasons: List[str]
    ai_analysis: Optional[str]
    opened_at: datetime
    closed_at: Optional[datetime]

class TradeJournal(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    trade_id: str
    user_id: str
    entry_analysis: str
    exit_analysis: Optional[str] = None
    indicators_used: List[str] = []
    market_conditions: str
    lessons_learned: Optional[str] = None
    chart_screenshot_base64: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
