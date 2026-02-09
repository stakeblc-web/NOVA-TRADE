from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime, date
import uuid

class PerformanceMetrics(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    terminal_id: str
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: float = 0.0
    total_profit: float = 0.0
    total_loss: float = 0.0
    net_profit: float = 0.0
    profit_factor: float = 0.0
    average_win: float = 0.0
    average_loss: float = 0.0
    largest_win: float = 0.0
    largest_loss: float = 0.0
    max_drawdown: float = 0.0
    max_drawdown_percentage: float = 0.0
    consecutive_wins: int = 0
    consecutive_losses: int = 0
    max_consecutive_wins: int = 0
    max_consecutive_losses: int = 0
    sharpe_ratio: float = 0.0
    risk_reward_ratio: float = 0.0
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class DailyStats(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    terminal_id: str
    date: date
    trades_count: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    gross_profit: float = 0.0
    gross_loss: float = 0.0
    net_profit: float = 0.0
    best_trade: float = 0.0
    worst_trade: float = 0.0
    daily_limit_hit: bool = False
    trading_mode_used: List[str] = []
    sessions_traded: List[str] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)

class SessionStats(BaseModel):
    session: str
    trades_count: int = 0
    profit: float = 0.0
    win_rate: float = 0.0
