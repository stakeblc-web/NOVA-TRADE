from fastapi import APIRouter, HTTPException, Depends, status
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel
from models.trade import (
    Trade, TradeCreate, TradeResponse, TradeType, TradeStatus,
    TradingMode, TradingSession, CloseReason
)
from models.settings import BotSettings
from models.user import User
from routes.auth import get_current_user
from services.trading import TradingEngine
from services.ai_analyzer import AIAnalyzer
from services.news_scraper import NewsScraperService
from services.performance import PerformanceService
from services.websocket_manager import manager
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/trading", tags=["Trading"])

# Services will be set by main app
trading_engine: TradingEngine = None
ai_analyzer: AIAnalyzer = None
news_scraper: NewsScraperService = None
performance_service: PerformanceService = None
db = None

def set_services(engine, analyzer, scraper, perf, database):
    global trading_engine, ai_analyzer, news_scraper, performance_service, db
    trading_engine = engine
    ai_analyzer = analyzer
    news_scraper = scraper
    performance_service = perf
    db = database

class BotControlRequest(BaseModel):
    terminal_id: str
    action: str  # "start" or "stop"

class BotSettingsUpdate(BaseModel):
    max_risk_per_trade: Optional[float] = None
    max_daily_loss: Optional[float] = None
    max_concurrent_trades: Optional[int] = None
    enable_trailing_stop: Optional[bool] = None
    enable_news_filter: Optional[bool] = None
    trading_sessions: Optional[List[str]] = None

@router.post("/bot/control", response_model=dict)
async def control_bot(request: BotControlRequest, current_user: User = Depends(get_current_user)):
    """Start or stop the trading bot"""
    # Verify terminal ownership
    terminal = await db.terminals.find_one({
        "id": request.terminal_id,
        "user_id": current_user.id
    })
    
    if not terminal:
        raise HTTPException(status_code=404, detail="Terminal not found")
    
    # Check subscription
    now = datetime.utcnow()
    if current_user.subscription_tier.value == "free":
        if current_user.trial_ends_at and now > current_user.trial_ends_at:
            raise HTTPException(
                status_code=403,
                detail="Your free trial has expired. Please upgrade to continue trading."
            )
    elif current_user.subscription_expires_at and now > current_user.subscription_expires_at:
        raise HTTPException(
            status_code=403,
            detail="Your subscription has expired. Please renew to continue trading."
        )
    
    # Check bridge connection using WebSocket tracker
    from routes.websocket import is_terminal_connected, send_to_bridge
    
    if request.action == "start" and not is_terminal_connected(request.terminal_id):
        raise HTTPException(
            status_code=400,
            detail="MT5 Bridge is not connected. Please ensure the bridge application is running."
        )
    
    # Get or create bot settings
    settings = await trading_engine.get_bot_settings(current_user.id, request.terminal_id)
    
    if request.action == "start":
        # Check daily limits before starting
        limits = await trading_engine.check_daily_limits(
            current_user.id, request.terminal_id, settings
        )
        
        if limits["daily_limit_hit"]:
            raise HTTPException(
                status_code=400,
                detail=f"Daily loss limit ({settings.max_daily_loss}%) reached. Trading paused for today."
            )
        
        # Check news filter
        if settings.enable_news_filter:
            events = await news_scraper.fetch_forex_factory_news()
            news_filter = news_scraper.check_news_filter(
                events,
                settings.high_impact_news_buffer_minutes,
                settings.medium_impact_news_buffer_minutes
            )
            
            if news_filter.should_skip_trading:
                return {
                    "status": "paused",
                    "message": f"Trading paused: {news_filter.reason}",
                    "resume_in_minutes": news_filter.minutes_until_next_event
                }
        
        # Update bot status
        await trading_engine.update_bot_settings(
            current_user.id, request.terminal_id,
            {"is_bot_active": True}
        )
        
        # Notify bridge to start trading
        await send_to_bridge(request.terminal_id, {
            "type": "bot_control",
            "action": "start",
            "settings": settings.dict()
        })
        
        return {
            "status": "started",
            "message": "Trading bot started successfully",
            "session": trading_engine.get_current_session().value,
            "mode": trading_engine.get_trading_mode(
                trading_engine.get_current_session(), 10.0
            ).value
        }
    
    else:  # stop
        await trading_engine.update_bot_settings(
            current_user.id, request.terminal_id,
            {"is_bot_active": False}
        )
        
        await send_to_bridge(request.terminal_id, {
            "type": "bot_control",
            "action": "stop"
        })
        
        return {
            "status": "stopped",
            "message": "Trading bot stopped"
        }

@router.get("/bot/status/{terminal_id}", response_model=dict)
async def get_bot_status(terminal_id: str, current_user: User = Depends(get_current_user)):
    """Get current bot status and market info"""
    terminal = await db.terminals.find_one({
        "id": terminal_id,
        "user_id": current_user.id
    })
    
    if not terminal:
        raise HTTPException(status_code=404, detail="Terminal not found")
    
    settings = await trading_engine.get_bot_settings(current_user.id, terminal_id)
    limits = await trading_engine.check_daily_limits(current_user.id, terminal_id, settings)
    
    current_session = trading_engine.get_current_session()
    
    # Get news events
    upcoming_news = []
    if settings.enable_news_filter:
        events = await news_scraper.fetch_forex_factory_news()
        news_filter = news_scraper.check_news_filter(events)
        upcoming_news = [
            {"title": e.title, "currency": e.currency, "impact": e.impact.value, "time": e.event_time.isoformat()}
            for e in news_filter.upcoming_events[:5]
        ]
    
    # Use WebSocket tracker for connection status
    from routes.websocket import is_terminal_connected
    
    return {
        "bot_active": settings.is_bot_active,
        "bridge_connected": is_terminal_connected(terminal_id),
        "current_session": current_session.value,
        "trading_mode": trading_engine.get_trading_mode(current_session, 10.0).value,
        "daily_stats": {
            "pnl": limits["daily_pnl"],
            "loss_percent": limits["daily_loss_percent"],
            "trades_count": limits["trades_today"],
            "open_trades": limits["open_trades"]
        },
        "limits": {
            "daily_limit_hit": limits["daily_limit_hit"],
            "max_trades_hit": limits["max_trades_hit"]
        },
        "upcoming_news": upcoming_news,
        "settings": {
            "max_risk": settings.max_risk_per_trade,
            "max_daily_loss": settings.max_daily_loss,
            "max_concurrent": settings.max_concurrent_trades,
            "news_filter_enabled": settings.enable_news_filter
        }
    }

@router.get("/bot/settings/{terminal_id}", response_model=dict)
async def get_bot_settings(terminal_id: str, current_user: User = Depends(get_current_user)):
    """Get bot settings for a terminal"""
    settings = await trading_engine.get_bot_settings(current_user.id, terminal_id)
    return settings.dict()

@router.put("/bot/settings/{terminal_id}", response_model=dict)
async def update_bot_settings(terminal_id: str, updates: BotSettingsUpdate,
                             current_user: User = Depends(get_current_user)):
    """Update bot settings"""
    update_dict = {k: v for k, v in updates.dict().items() if v is not None}
    settings = await trading_engine.update_bot_settings(
        current_user.id, terminal_id, update_dict
    )
    return {"message": "Settings updated", "settings": settings.dict()}

@router.get("/trades/open", response_model=List[TradeResponse])
async def get_open_trades(terminal_id: Optional[str] = None,
                         current_user: User = Depends(get_current_user)):
    """Get all open trades"""
    trades = await trading_engine.get_open_trades(current_user.id, terminal_id)
    return [TradeResponse(**t.dict()) for t in trades]

@router.get("/trades/history", response_model=List[TradeResponse])
async def get_trade_history(terminal_id: Optional[str] = None,
                           limit: int = 50,
                           current_user: User = Depends(get_current_user)):
    """Get trade history"""
    trades = await trading_engine.get_trade_history(current_user.id, terminal_id, limit)
    return [TradeResponse(**t.dict()) for t in trades]

@router.get("/performance/{terminal_id}", response_model=dict)
async def get_performance(terminal_id: str, current_user: User = Depends(get_current_user)):
    """Get performance metrics for a terminal"""
    metrics = await performance_service.calculate_metrics(current_user.id, terminal_id)
    daily = await performance_service.get_daily_stats(current_user.id, terminal_id)
    sessions = await performance_service.get_session_stats(current_user.id, terminal_id)
    
    return {
        "overall": metrics.dict(),
        "today": daily.dict(),
        "by_session": [s.dict() for s in sessions]
    }

@router.get("/analysis/{terminal_id}", response_model=dict)
async def get_ai_analysis(terminal_id: str, current_user: User = Depends(get_current_user)):
    """Get AI market analysis with full confluence factor scoring"""
    # Get latest market data from terminal
    terminal = await db.terminals.find_one({
        "id": terminal_id,
        "user_id": current_user.id
    })
    
    if not terminal:
        raise HTTPException(status_code=404, detail="Terminal not found")
    
    # Get cached market data
    market_data = await db.market_data.find_one({"terminal_id": terminal_id})
    
    if not market_data:
        return {
            "analysis": "Waiting for market data from MT5 bridge. Please ensure the bridge is connected.",
            "timestamp": datetime.utcnow().isoformat(),
            "success": False,
            "confluence_score": 0,
            "recommendation": "WAIT"
        }
    
    # Build comprehensive market data for AI analysis
    candles = market_data.get("candles", [])
    indicators = {
        "current_price": market_data.get("current_price", market_data.get("bid", 0)),
        "bid": market_data.get("bid", 0),
        "ask": market_data.get("ask", 0),
        "spread": market_data.get("spread", 0),
        "rsi": market_data.get("rsi", 50),
        "macd": market_data.get("macd", 0),
        "macd_signal": market_data.get("macd_signal", 0),
        "macd_histogram": market_data.get("macd_histogram", 0),
        "atr": market_data.get("atr", 10),
        "bb_upper": market_data.get("bb_upper", 0),
        "bb_lower": market_data.get("bb_lower", 0),
        "bb_width": market_data.get("bb_width", 0),
        "ema_20": market_data.get("ema_20", 0),
        "ema_50": market_data.get("ema_50", 0),
        "ema_200": market_data.get("ema_200", 0),
        "session": trading_engine.get_current_session().value,
        "volatility_level": "High" if market_data.get("atr", 0) > 15 else "Medium" if market_data.get("atr", 0) > 8 else "Low",
        "candles": candles[-10:] if candles else []
    }
    
    # Get AI analysis
    analysis = await ai_analyzer.analyze_market_conditions(indicators)
    
    # Calculate confluence score locally for immediate feedback
    confluence_info = calculate_local_confluence(indicators)
    
    return {
        "success": True,
        "analysis": analysis.get("analysis", ""),
        "timestamp": datetime.utcnow().isoformat(),
        "confluence_score": confluence_info["score"],
        "confluence_factors": confluence_info["factors"],
        "recommendation": confluence_info["recommendation"],
        "current_session": indicators["session"],
        "trading_mode": trading_engine.get_trading_mode(
            trading_engine.get_current_session(), 
            market_data.get("atr", 10)
        ).value,
        "indicators": {
            "rsi": indicators["rsi"],
            "macd_histogram": indicators["macd_histogram"],
            "atr": indicators["atr"],
            "current_price": indicators["current_price"]
        }
    }

def calculate_local_confluence(indicators: dict) -> dict:
    """Calculate confluence score locally for quick analysis"""
    score = 0
    factors = []
    bullish = 0
    bearish = 0
    
    rsi = indicators.get("rsi", 50)
    macd_hist = indicators.get("macd_histogram", 0)
    
    # RSI
    if rsi < 30:
        score += 2
        bullish += 2
        factors.append(f"RSI oversold ({rsi:.1f})")
    elif rsi > 70:
        score += 2
        bearish += 2
        factors.append(f"RSI overbought ({rsi:.1f})")
    elif rsi < 40:
        score += 1
        bullish += 1
        factors.append(f"RSI approaching oversold ({rsi:.1f})")
    elif rsi > 60:
        score += 1
        bearish += 1
        factors.append(f"RSI approaching overbought ({rsi:.1f})")
    
    # MACD
    if macd_hist > 0.5:
        score += 1
        bullish += 1
        factors.append("MACD momentum bullish")
    elif macd_hist < -0.5:
        score += 1
        bearish += 1
        factors.append("MACD momentum bearish")
    
    # Determine recommendation
    if score >= 4:
        if bullish > bearish:
            recommendation = "BUY"
        elif bearish > bullish:
            recommendation = "SELL"
        else:
            recommendation = "WAIT"
    else:
        recommendation = "WAIT"
    
    return {
        "score": score,
        "factors": factors,
        "recommendation": recommendation
    }

@router.get("/news", response_model=dict)
async def get_news_calendar(current_user: User = Depends(get_current_user)):
    """Get upcoming economic news events"""
    events = await news_scraper.fetch_forex_factory_news()
    
    return {
        "events": [
            {
                "title": e.title,
                "currency": e.currency,
                "impact": e.impact.value,
                "time": e.event_time.isoformat(),
                "source": e.source
            }
            for e in events
        ],
        "last_updated": news_scraper.last_fetch.isoformat() if news_scraper.last_fetch else None
    }

@router.get("/session-info", response_model=dict)
async def get_session_info():
    """Get current trading session information"""
    current_session = trading_engine.get_current_session()
    
    session_times = {
        "london": {"start": "07:00", "end": "16:00", "timezone": "UTC"},
        "new_york": {"start": "12:00", "end": "21:00", "timezone": "UTC"},
        "asian": {"start": "23:00", "end": "08:00", "timezone": "UTC"},
        "overnight": {"start": "21:00", "end": "07:00", "timezone": "UTC"}
    }
    
    return {
        "current_session": current_session.value,
        "session_times": session_times,
        "server_time": datetime.utcnow().isoformat()
    }
