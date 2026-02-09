from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum
import uuid

class NewsImpact(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class NewsEvent(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    currency: str
    impact: NewsImpact
    event_time: datetime
    actual: Optional[str] = None
    forecast: Optional[str] = None
    previous: Optional[str] = None
    source: str = "forex_factory"
    created_at: datetime = Field(default_factory=datetime.utcnow)

class NewsFilter(BaseModel):
    should_skip_trading: bool
    reason: Optional[str] = None
    upcoming_events: List[NewsEvent] = []
    minutes_until_next_event: Optional[int] = None
