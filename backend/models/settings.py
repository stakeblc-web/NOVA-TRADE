from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime
import uuid

class BotSettings(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    terminal_id: str
    is_bot_active: bool = False
    max_risk_per_trade: float = 2.0
    max_daily_loss: float = 5.0
    max_concurrent_trades: int = 3
    stop_loss_atr_multiplier: float = 2.0
    take_profit_atr_multiplier: float = 3.0
    tp1_percentage: float = 50.0
    tp2_percentage: float = 25.0
    tp3_percentage: float = 25.0
    enable_trailing_stop: bool = True
    trailing_stop_activation: float = 1.0  # After 1:1 RR
    enable_news_filter: bool = True
    high_impact_news_buffer_minutes: int = 15
    medium_impact_news_buffer_minutes: int = 5
    trading_sessions: List[str] = ["london", "new_york"]
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class AdminSettings(BaseModel):
    id: str = "admin_settings"
    platform_name: str = "XAU Bot"
    platform_logo: Optional[str] = None
    maintenance_mode: bool = False
    allow_new_registrations: bool = True
    default_trial_days: int = 2
    default_daily_trade_limit: int = 3
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    updated_by: Optional[str] = None

class PaymentSettings(BaseModel):
    id: str = "payment_settings"
    usdt_bep20_address: str = ""
    usdt_trc20_address: str = ""
    stripe_enabled: bool = False
    stripe_public_key: Optional[str] = None
    stripe_secret_key: Optional[str] = None
    min_deposit: float = 50.0
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    updated_by: Optional[str] = None
