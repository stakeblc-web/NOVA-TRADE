from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any
from motor.motor_asyncio import AsyncIOMotorDatabase
from models.trade import (
    Trade, TradeCreate, TradeType, TradeStatus, CloseReason,
    TradingMode, TradingSession
)
from models.settings import BotSettings
from models.terminal import MT5Terminal, ConnectionStatus
import logging
import math

logger = logging.getLogger(__name__)

class TradingEngine:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
    
    def get_current_session(self) -> TradingSession:
        """Determine current trading session based on UTC time"""
        now = datetime.utcnow()
        hour = now.hour
        
        # London: 07:00-16:00 UTC
        if 7 <= hour < 16:
            return TradingSession.LONDON
        # New York: 12:00-21:00 UTC (overlaps with London)
        elif 12 <= hour < 21:
            return TradingSession.NEW_YORK
        # Asian: 23:00-08:00 UTC
        elif hour >= 23 or hour < 8:
            return TradingSession.ASIAN
        else:
            return TradingSession.OVERNIGHT
    
    def get_trading_mode(self, session: TradingSession, volatility: float) -> TradingMode:
        """Determine trading mode based on session and volatility"""
        # Volatility thresholds (ATR based)
        HIGH_VOL = 15.0
        LOW_VOL = 8.0
        
        if session == TradingSession.LONDON:
            if volatility > HIGH_VOL:
                return TradingMode.AGGRESSIVE
            elif volatility > LOW_VOL:
                return TradingMode.NORMAL
            else:
                return TradingMode.CONSERVATIVE
        elif session == TradingSession.NEW_YORK:
            return TradingMode.NORMAL
        else:  # Asian/Overnight
            return TradingMode.CONSERVATIVE
    
    def calculate_lot_size(self, balance: float, risk_percent: float, 
                          stop_loss_pips: float, pip_value: float = 0.1) -> float:
        """Calculate position size based on risk management"""
        risk_amount = balance * (risk_percent / 100)
        lot_size = risk_amount / (stop_loss_pips * pip_value * 100)
        # Round to 2 decimal places, minimum 0.01
        return max(0.01, round(lot_size, 2))
    
    def calculate_atr_stops(self, atr: float, mode: TradingMode, 
                           entry_price: float, trade_type: TradeType) -> Dict[str, float]:
        """Calculate SL and TP levels based on ATR"""
        # Mode-specific multipliers
        sl_multiplier = {
            TradingMode.AGGRESSIVE: 1.5,
            TradingMode.NORMAL: 2.0,
            TradingMode.CONSERVATIVE: 2.5
        }[mode]
        
        sl_distance = atr * sl_multiplier
        
        if trade_type == TradeType.BUY:
            stop_loss = entry_price - sl_distance
            tp1 = entry_price + (sl_distance * 1.0)  # 1:1 RR
            tp2 = entry_price + (sl_distance * 2.0)  # 1:2 RR
            tp3 = entry_price + (sl_distance * 3.0)  # 1:3 RR
        else:
            stop_loss = entry_price + sl_distance
            tp1 = entry_price - (sl_distance * 1.0)
            tp2 = entry_price - (sl_distance * 2.0)
            tp3 = entry_price - (sl_distance * 3.0)
        
        return {
            "stop_loss": round(stop_loss, 2),
            "tp1": round(tp1, 2),
            "tp2": round(tp2, 2),
            "tp3": round(tp3, 2),
            "sl_distance": round(sl_distance, 2)
        }
    
    async def check_daily_limits(self, user_id: str, terminal_id: str, 
                                 settings: BotSettings) -> Dict[str, Any]:
        """Check if daily loss limit or trade limit is reached"""
        today = datetime.utcnow().date()
        start_of_day = datetime.combine(today, datetime.min.time())
        
        # Get today's trades
        trades = await self.db.trades.find({
            "user_id": user_id,
            "terminal_id": terminal_id,
            "created_at": {"$gte": start_of_day}
        }).to_list(1000)
        
        # Calculate daily P&L
        daily_pnl = sum(t.get("profit_loss", 0) for t in trades)
        trades_count = len(trades)
        
        # Get open trades count
        open_trades = await self.db.trades.count_documents({
            "user_id": user_id,
            "terminal_id": terminal_id,
            "status": {"$in": [TradeStatus.OPEN.value, TradeStatus.PARTIAL_CLOSED.value]}
        })
        
        # Get account balance for percentage calculation
        terminal = await self.db.terminals.find_one({"id": terminal_id})
        balance = terminal.get("account_balance", 10000) if terminal else 10000
        
        daily_loss_percent = abs(min(0, daily_pnl)) / balance * 100
        
        return {
            "can_trade": daily_loss_percent < settings.max_daily_loss and 
                        open_trades < settings.max_concurrent_trades,
            "daily_pnl": daily_pnl,
            "daily_loss_percent": daily_loss_percent,
            "trades_today": trades_count,
            "open_trades": open_trades,
            "daily_limit_hit": daily_loss_percent >= settings.max_daily_loss,
            "max_trades_hit": open_trades >= settings.max_concurrent_trades
        }
    
    async def create_trade(self, user_id: str, trade_data: TradeCreate, 
                          ai_analysis: str = None) -> Trade:
        """Create a new trade record"""
        trade = Trade(
            user_id=user_id,
            terminal_id=trade_data.terminal_id,
            trade_type=trade_data.trade_type,
            lot_size=trade_data.lot_size,
            entry_price=trade_data.entry_price,
            stop_loss=trade_data.stop_loss,
            take_profit_1=trade_data.take_profit_1,
            take_profit_2=trade_data.take_profit_2,
            take_profit_3=trade_data.take_profit_3,
            trading_mode=trade_data.trading_mode,
            trading_session=trade_data.trading_session,
            entry_reasons=trade_data.entry_reasons,
            confluence_factors=trade_data.confluence_factors,
            ai_analysis=ai_analysis,
            status=TradeStatus.PENDING
        )
        
        await self.db.trades.insert_one(trade.dict())
        logger.info(f"Created trade {trade.id} for user {user_id}")
        return trade
    
    async def update_trade(self, trade_id: str, updates: dict) -> Optional[Trade]:
        """Update trade record"""
        await self.db.trades.update_one({"id": trade_id}, {"$set": updates})
        trade_dict = await self.db.trades.find_one({"id": trade_id})
        return Trade(**trade_dict) if trade_dict else None
    
    async def close_trade(self, trade_id: str, close_price: float, 
                         close_reason: CloseReason, profit_loss: float) -> Optional[Trade]:
        """Close a trade"""
        updates = {
            "status": TradeStatus.CLOSED.value,
            "close_price": close_price,
            "close_reason": close_reason.value,
            "profit_loss": profit_loss,
            "closed_at": datetime.utcnow()
        }
        return await self.update_trade(trade_id, updates)
    
    async def get_open_trades(self, user_id: str, terminal_id: str = None) -> List[Trade]:
        """Get all open trades for a user"""
        query = {
            "user_id": user_id,
            "status": {"$in": [TradeStatus.OPEN.value, TradeStatus.PARTIAL_CLOSED.value]}
        }
        if terminal_id:
            query["terminal_id"] = terminal_id
        
        trades = await self.db.trades.find(query).to_list(100)
        return [Trade(**t) for t in trades]
    
    async def get_trade_history(self, user_id: str, terminal_id: str = None, 
                               limit: int = 50) -> List[Trade]:
        """Get trade history for a user"""
        query = {"user_id": user_id}
        if terminal_id:
            query["terminal_id"] = terminal_id
        
        trades = await self.db.trades.find(query).sort("created_at", -1).limit(limit).to_list(limit)
        return [Trade(**t) for t in trades]
    
    async def get_bot_settings(self, user_id: str, terminal_id: str) -> BotSettings:
        """Get or create bot settings"""
        settings_dict = await self.db.bot_settings.find_one({
            "user_id": user_id,
            "terminal_id": terminal_id
        })
        
        if settings_dict:
            return BotSettings(**settings_dict)
        
        # Create default settings
        settings = BotSettings(user_id=user_id, terminal_id=terminal_id)
        await self.db.bot_settings.insert_one(settings.dict())
        return settings
    
    async def update_bot_settings(self, user_id: str, terminal_id: str, 
                                 updates: dict) -> BotSettings:
        """Update bot settings"""
        updates["updated_at"] = datetime.utcnow()
        await self.db.bot_settings.update_one(
            {"user_id": user_id, "terminal_id": terminal_id},
            {"$set": updates}
        )
        return await self.get_bot_settings(user_id, terminal_id)
