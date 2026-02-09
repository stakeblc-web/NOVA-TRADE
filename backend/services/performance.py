from datetime import datetime, date, timedelta
from typing import Optional, Dict, List, Any
from motor.motor_asyncio import AsyncIOMotorDatabase
from models.performance import PerformanceMetrics, DailyStats, SessionStats
from models.trade import Trade, TradeStatus, TradingSession
import logging
import math

logger = logging.getLogger(__name__)

class PerformanceService:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
    
    async def calculate_metrics(self, user_id: str, terminal_id: str) -> PerformanceMetrics:
        """Calculate comprehensive performance metrics"""
        # Get all closed trades
        trades = await self.db.trades.find({
            "user_id": user_id,
            "terminal_id": terminal_id,
            "status": TradeStatus.CLOSED.value
        }).to_list(10000)
        
        if not trades:
            return PerformanceMetrics(user_id=user_id, terminal_id=terminal_id)
        
        # Calculate basic metrics
        total_trades = len(trades)
        winning_trades = [t for t in trades if t.get("profit_loss", 0) > 0]
        losing_trades = [t for t in trades if t.get("profit_loss", 0) < 0]
        
        total_profit = sum(t.get("profit_loss", 0) for t in winning_trades)
        total_loss = abs(sum(t.get("profit_loss", 0) for t in losing_trades))
        net_profit = total_profit - total_loss
        
        win_rate = (len(winning_trades) / total_trades * 100) if total_trades > 0 else 0
        profit_factor = (total_profit / total_loss) if total_loss > 0 else total_profit
        
        average_win = (total_profit / len(winning_trades)) if winning_trades else 0
        average_loss = (total_loss / len(losing_trades)) if losing_trades else 0
        
        largest_win = max((t.get("profit_loss", 0) for t in trades), default=0)
        largest_loss = min((t.get("profit_loss", 0) for t in trades), default=0)
        
        # Calculate consecutive wins/losses
        max_consec_wins, max_consec_losses, current_wins, current_losses = 0, 0, 0, 0
        
        for trade in sorted(trades, key=lambda x: x.get("closed_at", datetime.min)):
            pnl = trade.get("profit_loss", 0)
            if pnl > 0:
                current_wins += 1
                current_losses = 0
                max_consec_wins = max(max_consec_wins, current_wins)
            elif pnl < 0:
                current_losses += 1
                current_wins = 0
                max_consec_losses = max(max_consec_losses, current_losses)
        
        # Calculate drawdown
        max_drawdown, max_drawdown_pct = self._calculate_drawdown(trades)
        
        # Calculate Sharpe ratio (simplified)
        sharpe_ratio = self._calculate_sharpe_ratio(trades)
        
        # Risk reward ratio
        rr_ratio = (average_win / average_loss) if average_loss > 0 else average_win
        
        metrics = PerformanceMetrics(
            user_id=user_id,
            terminal_id=terminal_id,
            total_trades=total_trades,
            winning_trades=len(winning_trades),
            losing_trades=len(losing_trades),
            win_rate=round(win_rate, 2),
            total_profit=round(total_profit, 2),
            total_loss=round(total_loss, 2),
            net_profit=round(net_profit, 2),
            profit_factor=round(profit_factor, 2),
            average_win=round(average_win, 2),
            average_loss=round(average_loss, 2),
            largest_win=round(largest_win, 2),
            largest_loss=round(largest_loss, 2),
            max_drawdown=round(max_drawdown, 2),
            max_drawdown_percentage=round(max_drawdown_pct, 2),
            consecutive_wins=current_wins,
            consecutive_losses=current_losses,
            max_consecutive_wins=max_consec_wins,
            max_consecutive_losses=max_consec_losses,
            sharpe_ratio=round(sharpe_ratio, 2),
            risk_reward_ratio=round(rr_ratio, 2),
            updated_at=datetime.utcnow()
        )
        
        # Store/update in database
        await self.db.performance_metrics.update_one(
            {"user_id": user_id, "terminal_id": terminal_id},
            {"$set": metrics.dict()},
            upsert=True
        )
        
        return metrics
    
    def _calculate_drawdown(self, trades: List[dict]) -> tuple:
        """Calculate maximum drawdown"""
        if not trades:
            return 0, 0
        
        sorted_trades = sorted(trades, key=lambda x: x.get("closed_at", datetime.min))
        
        cumulative_pnl = 0
        peak = 0
        max_drawdown = 0
        
        for trade in sorted_trades:
            cumulative_pnl += trade.get("profit_loss", 0)
            peak = max(peak, cumulative_pnl)
            drawdown = peak - cumulative_pnl
            max_drawdown = max(max_drawdown, drawdown)
        
        max_drawdown_pct = (max_drawdown / peak * 100) if peak > 0 else 0
        
        return max_drawdown, max_drawdown_pct
    
    def _calculate_sharpe_ratio(self, trades: List[dict], risk_free_rate: float = 0.02) -> float:
        """Calculate simplified Sharpe ratio"""
        if len(trades) < 2:
            return 0
        
        returns = [t.get("profit_loss", 0) for t in trades]
        avg_return = sum(returns) / len(returns)
        
        variance = sum((r - avg_return) ** 2 for r in returns) / len(returns)
        std_dev = math.sqrt(variance) if variance > 0 else 1
        
        # Annualized (assuming daily trades)
        sharpe = (avg_return - risk_free_rate / 252) / std_dev * math.sqrt(252)
        
        return sharpe
    
    async def get_daily_stats(self, user_id: str, terminal_id: str, 
                             target_date: date = None) -> DailyStats:
        """Get or calculate daily statistics"""
        if target_date is None:
            target_date = datetime.utcnow().date()
        
        start_of_day = datetime.combine(target_date, datetime.min.time())
        end_of_day = datetime.combine(target_date, datetime.max.time())
        
        # Get today's trades
        trades = await self.db.trades.find({
            "user_id": user_id,
            "terminal_id": terminal_id,
            "created_at": {"$gte": start_of_day, "$lte": end_of_day}
        }).to_list(1000)
        
        winning = [t for t in trades if t.get("profit_loss", 0) > 0]
        losing = [t for t in trades if t.get("profit_loss", 0) < 0]
        
        gross_profit = sum(t.get("profit_loss", 0) for t in winning)
        gross_loss = abs(sum(t.get("profit_loss", 0) for t in losing))
        
        best_trade = max((t.get("profit_loss", 0) for t in trades), default=0)
        worst_trade = min((t.get("profit_loss", 0) for t in trades), default=0)
        
        modes_used = list(set(t.get("trading_mode", "normal") for t in trades))
        sessions_traded = list(set(t.get("trading_session", "london") for t in trades))
        
        stats = DailyStats(
            user_id=user_id,
            terminal_id=terminal_id,
            date=target_date,
            trades_count=len(trades),
            winning_trades=len(winning),
            losing_trades=len(losing),
            gross_profit=round(gross_profit, 2),
            gross_loss=round(gross_loss, 2),
            net_profit=round(gross_profit - gross_loss, 2),
            best_trade=round(best_trade, 2),
            worst_trade=round(worst_trade, 2),
            trading_mode_used=modes_used,
            sessions_traded=sessions_traded
        )
        
        return stats
    
    async def get_session_stats(self, user_id: str, terminal_id: str) -> List[SessionStats]:
        """Get performance breakdown by trading session"""
        sessions = [TradingSession.LONDON, TradingSession.NEW_YORK, 
                   TradingSession.ASIAN, TradingSession.OVERNIGHT]
        
        stats = []
        for session in sessions:
            trades = await self.db.trades.find({
                "user_id": user_id,
                "terminal_id": terminal_id,
                "trading_session": session.value,
                "status": TradeStatus.CLOSED.value
            }).to_list(10000)
            
            if trades:
                winning = [t for t in trades if t.get("profit_loss", 0) > 0]
                profit = sum(t.get("profit_loss", 0) for t in trades)
                win_rate = (len(winning) / len(trades) * 100) if trades else 0
                
                stats.append(SessionStats(
                    session=session.value,
                    trades_count=len(trades),
                    profit=round(profit, 2),
                    win_rate=round(win_rate, 2)
                ))
        
        return stats
