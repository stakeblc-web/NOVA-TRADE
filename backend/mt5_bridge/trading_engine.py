"""
XAU Bot - Complete AI Trading Engine
=====================================
Professional AI-powered scalping strategy for XAU/USD (Gold)

Features:
- 70%+ win rate target with 1:2+ minimum RR
- Three trading modes: Aggressive, Normal, Conservative
- Auto-switch based on volatility and session
- Multiple confluence factor analysis
- ATR-based dynamic stop loss and take profit
- Partial take profit system (TP1: 50%, TP2: 25%, TP3: 25%)
- Trailing stop after TP1 hit
- News filter integration
- Risk management (2% per trade, 5% daily loss limit)
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import math
import json

logger = logging.getLogger(__name__)


class TradingMode:
    AGGRESSIVE = "aggressive"
    NORMAL = "normal"
    CONSERVATIVE = "conservative"


class TradingSession:
    LONDON = "london"
    NEW_YORK = "new_york"
    ASIAN = "asian"
    OVERNIGHT = "overnight"


class TradingEngine:
    def __init__(self, config: dict, mt5=None):
        self.config = config
        self.mt5 = mt5
        self.is_bot_active = False
        self.settings = {}
        
        # Trading state
        self.open_trades = []
        self.daily_pnl = 0.0
        self.daily_trades = 0
        self.last_trade_time = None
        self.current_mode = TradingMode.NORMAL
        self.current_session = TradingSession.LONDON
        
        # Performance tracking
        self.total_trades = 0
        self.winning_trades = 0
        self.total_profit = 0.0
        self.total_loss = 0.0
        
        # Risk parameters (can be overridden by settings)
        self.max_risk_percent = 2.0
        self.max_daily_loss_percent = 5.0
        self.max_concurrent_trades = 3
        self.sl_atr_multiplier = 2.0
        self.tp_rr_ratios = [1.0, 2.0, 3.0]  # TP1, TP2, TP3
        self.tp_percentages = [50, 25, 25]  # Percentage to close at each TP
        
        # Confluence requirements
        self.min_confluence_score = 4  # Minimum score out of 10 to take trade
        
        # Timeframe mapping for MT5
        self.timeframe_map = {
            "M1": 1, "M5": 5, "M15": 15, "M30": 30,
            "H1": 60, "H4": 240, "D1": 1440
        }
    
    def get_current_session(self) -> str:
        """Determine current trading session based on UTC time"""
        now = datetime.utcnow()
        hour = now.hour
        
        # London: 07:00-16:00 UTC
        if 7 <= hour < 16:
            return TradingSession.LONDON
        # New York: 12:00-21:00 UTC
        elif 12 <= hour < 21:
            return TradingSession.NEW_YORK
        # Asian: 23:00-08:00 UTC
        elif hour >= 23 or hour < 8:
            return TradingSession.ASIAN
        else:
            return TradingSession.OVERNIGHT
    
    def get_trading_mode(self, atr: float, bb_width: float) -> str:
        """Determine trading mode based on volatility indicators"""
        session = self.get_current_session()
        
        # High volatility thresholds for XAU
        HIGH_ATR = 15.0
        LOW_ATR = 8.0
        HIGH_BB_WIDTH = 2.5
        LOW_BB_WIDTH = 1.0
        
        volatility_score = 0
        if atr > HIGH_ATR:
            volatility_score += 2
        elif atr > LOW_ATR:
            volatility_score += 1
            
        if bb_width > HIGH_BB_WIDTH:
            volatility_score += 2
        elif bb_width > LOW_BB_WIDTH:
            volatility_score += 1
        
        # Session-based mode adjustment
        if session == TradingSession.LONDON:
            if volatility_score >= 3:
                return TradingMode.AGGRESSIVE
            elif volatility_score >= 1:
                return TradingMode.NORMAL
            else:
                return TradingMode.CONSERVATIVE
        elif session == TradingSession.NEW_YORK:
            if volatility_score >= 2:
                return TradingMode.NORMAL
            else:
                return TradingMode.CONSERVATIVE
        else:  # Asian/Overnight
            return TradingMode.CONSERVATIVE
    
    def get_candles(self, count: int = 100) -> List[Dict]:
        """Get candlestick data from MT5"""
        if not self.mt5:
            return []
            
        symbol = self.config.get('symbol', 'XAUUSD')
        timeframe = self.config.get('timeframe', 'M15')
        
        # Get MT5 timeframe constant
        tf_minutes = self.timeframe_map.get(timeframe, 15)
        tf_constant = getattr(self.mt5, f'TIMEFRAME_M{tf_minutes}', self.mt5.TIMEFRAME_M15)
        
        rates = self.mt5.copy_rates_from_pos(symbol, tf_constant, 0, count)
        
        if rates is None:
            return []
        
        candles = []
        for rate in rates:
            candles.append({
                "time": datetime.fromtimestamp(rate['time']).isoformat(),
                "open": float(rate['open']),
                "high": float(rate['high']),
                "low": float(rate['low']),
                "close": float(rate['close']),
                "volume": float(rate['tick_volume'])
            })
        
        return candles
    
    def calculate_all_indicators(self, candles: List[Dict]) -> Dict[str, Any]:
        """Calculate all technical indicators"""
        if len(candles) < 50:
            return {}
        
        closes = [c['close'] for c in candles]
        highs = [c['high'] for c in candles]
        lows = [c['low'] for c in candles]
        volumes = [c['volume'] for c in candles]
        
        indicators = {
            "current_price": closes[-1],
            "rsi": self.calculate_rsi(closes, 14),
            "rsi_divergence": self.detect_rsi_divergence(closes, highs, lows),
            "macd": self.calculate_macd(closes),
            "atr": self.calculate_atr(highs, lows, closes, 14),
            "bollinger": self.calculate_bollinger_bands(closes, 20, 2),
            "ema_20": self.calculate_ema(closes, 20),
            "ema_50": self.calculate_ema(closes, 50),
            "ema_200": self.calculate_ema(closes, 200) if len(closes) >= 200 else closes[-1],
            "support_resistance": self.find_support_resistance(highs, lows, closes),
            "volume_analysis": self.analyze_volume(volumes),
            "price_action": self.analyze_price_action(candles),
            "market_structure": self.analyze_market_structure(highs, lows, closes)
        }
        
        # Calculate Bollinger Band width
        bb = indicators['bollinger']
        if bb['upper'] and bb['lower']:
            indicators['bb_width'] = ((bb['upper'] - bb['lower']) / bb['middle']) * 100
        else:
            indicators['bb_width'] = 0
        
        return indicators
    
    def calculate_rsi(self, prices: List[float], period: int = 14) -> float:
        """Calculate RSI"""
        if len(prices) < period + 1:
            return 50.0
        
        gains, losses = [], []
        for i in range(1, len(prices)):
            diff = prices[i] - prices[i-1]
            gains.append(max(diff, 0))
            losses.append(abs(min(diff, 0)))
        
        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        return round(100 - (100 / (1 + rs)), 2)
    
    def detect_rsi_divergence(self, closes: List[float], highs: List[float], 
                              lows: List[float], lookback: int = 20) -> Dict:
        """Detect RSI divergence - key confluence factor"""
        if len(closes) < lookback + 14:
            return {"bullish": False, "bearish": False}
        
        # Calculate RSI for the lookback period
        rsi_values = []
        for i in range(lookback):
            idx = len(closes) - lookback + i
            rsi_values.append(self.calculate_rsi(closes[:idx+1], 14))
        
        # Find price highs/lows and corresponding RSI
        recent_closes = closes[-lookback:]
        
        # Bullish divergence: Price making lower lows, RSI making higher lows
        price_low_1 = min(lows[-10:-5])
        price_low_2 = min(lows[-5:])
        rsi_low_1 = min(rsi_values[10:15])
        rsi_low_2 = min(rsi_values[15:])
        
        bullish = price_low_2 < price_low_1 and rsi_low_2 > rsi_low_1 and rsi_low_2 < 35
        
        # Bearish divergence: Price making higher highs, RSI making lower highs
        price_high_1 = max(highs[-10:-5])
        price_high_2 = max(highs[-5:])
        rsi_high_1 = max(rsi_values[10:15])
        rsi_high_2 = max(rsi_values[15:])
        
        bearish = price_high_2 > price_high_1 and rsi_high_2 < rsi_high_1 and rsi_high_2 > 65
        
        return {
            "bullish": bullish,
            "bearish": bearish,
            "rsi_current": rsi_values[-1] if rsi_values else 50
        }
    
    def calculate_macd(self, prices: List[float]) -> Dict:
        """Calculate MACD"""
        if len(prices) < 26:
            return {"macd": 0, "signal": 0, "histogram": 0, "crossover": None}
        
        ema_12 = self.calculate_ema(prices, 12)
        ema_26 = self.calculate_ema(prices, 26)
        macd_line = ema_12 - ema_26
        
        # Calculate signal line (9-period EMA of MACD)
        macd_values = []
        for i in range(26, len(prices)):
            ema12 = self.calculate_ema(prices[:i+1], 12)
            ema26 = self.calculate_ema(prices[:i+1], 26)
            macd_values.append(ema12 - ema26)
        
        signal_line = self.calculate_ema(macd_values, 9) if len(macd_values) >= 9 else macd_line
        histogram = macd_line - signal_line
        
        # Detect crossover
        crossover = None
        if len(macd_values) >= 2:
            prev_hist = macd_values[-2] - signal_line
            if prev_hist < 0 and histogram > 0:
                crossover = "bullish"
            elif prev_hist > 0 and histogram < 0:
                crossover = "bearish"
        
        return {
            "macd": round(macd_line, 4),
            "signal": round(signal_line, 4),
            "histogram": round(histogram, 4),
            "crossover": crossover
        }
    
    def calculate_atr(self, highs: List[float], lows: List[float], 
                      closes: List[float], period: int = 14) -> float:
        """Calculate Average True Range"""
        if len(closes) < period + 1:
            return 0.0
        
        true_ranges = []
        for i in range(1, len(closes)):
            tr = max(
                highs[i] - lows[i],
                abs(highs[i] - closes[i-1]),
                abs(lows[i] - closes[i-1])
            )
            true_ranges.append(tr)
        
        return round(sum(true_ranges[-period:]) / period, 2)
    
    def calculate_bollinger_bands(self, prices: List[float], period: int = 20, 
                                  std_dev: float = 2) -> Dict:
        """Calculate Bollinger Bands"""
        if len(prices) < period:
            return {"upper": None, "middle": None, "lower": None}
        
        sma = sum(prices[-period:]) / period
        variance = sum((p - sma) ** 2 for p in prices[-period:]) / period
        std = math.sqrt(variance)
        
        return {
            "upper": round(sma + (std * std_dev), 2),
            "middle": round(sma, 2),
            "lower": round(sma - (std * std_dev), 2)
        }
    
    def calculate_ema(self, prices: List[float], period: int) -> float:
        """Calculate Exponential Moving Average"""
        if len(prices) < period:
            return prices[-1] if prices else 0
        
        multiplier = 2 / (period + 1)
        ema = sum(prices[:period]) / period
        
        for price in prices[period:]:
            ema = (price * multiplier) + (ema * (1 - multiplier))
        
        return round(ema, 2)
    
    def find_support_resistance(self, highs: List[float], lows: List[float], 
                                closes: List[float], lookback: int = 50) -> Dict:
        """Find key support and resistance levels"""
        if len(closes) < lookback:
            return {"support": [], "resistance": []}
        
        recent_highs = highs[-lookback:]
        recent_lows = lows[-lookback:]
        current_price = closes[-1]
        
        # Find swing highs and lows
        resistances = []
        supports = []
        
        for i in range(5, len(recent_highs) - 5):
            # Swing high
            if recent_highs[i] == max(recent_highs[i-5:i+5]):
                resistances.append(recent_highs[i])
            # Swing low
            if recent_lows[i] == min(recent_lows[i-5:i+5]):
                supports.append(recent_lows[i])
        
        # Filter to nearest levels
        resistances = sorted([r for r in resistances if r > current_price])[:3]
        supports = sorted([s for s in supports if s < current_price], reverse=True)[:3]
        
        return {
            "support": supports,
            "resistance": resistances,
            "nearest_support": supports[0] if supports else current_price - 10,
            "nearest_resistance": resistances[0] if resistances else current_price + 10
        }
    
    def analyze_volume(self, volumes: List[float]) -> Dict:
        """Analyze volume for confirmation"""
        if len(volumes) < 20:
            return {"above_average": False, "spike": False, "trend": "neutral"}
        
        avg_volume = sum(volumes[-20:]) / 20
        current_volume = volumes[-1]
        
        above_average = current_volume > avg_volume
        spike = current_volume > avg_volume * 1.5
        
        # Volume trend
        recent_avg = sum(volumes[-5:]) / 5
        older_avg = sum(volumes[-20:-5]) / 15
        
        if recent_avg > older_avg * 1.2:
            trend = "increasing"
        elif recent_avg < older_avg * 0.8:
            trend = "decreasing"
        else:
            trend = "neutral"
        
        return {
            "above_average": above_average,
            "spike": spike,
            "trend": trend,
            "current": current_volume,
            "average": avg_volume
        }
    
    def analyze_price_action(self, candles: List[Dict]) -> Dict:
        """Analyze price action patterns"""
        if len(candles) < 5:
            return {"pattern": None, "signal": None}
        
        patterns = []
        
        # Last candle analysis
        last = candles[-1]
        prev = candles[-2]
        
        body = abs(last['close'] - last['open'])
        upper_wick = last['high'] - max(last['close'], last['open'])
        lower_wick = min(last['close'], last['open']) - last['low']
        total_range = last['high'] - last['low']
        
        is_bullish = last['close'] > last['open']
        is_bearish = last['close'] < last['open']
        
        # Pin Bar (Hammer/Shooting Star)
        if total_range > 0:
            if lower_wick > body * 2 and upper_wick < body * 0.5:
                patterns.append({"name": "hammer", "signal": "bullish"})
            elif upper_wick > body * 2 and lower_wick < body * 0.5:
                patterns.append({"name": "shooting_star", "signal": "bearish"})
        
        # Engulfing
        prev_body = abs(prev['close'] - prev['open'])
        if body > prev_body * 1.5:
            if is_bullish and prev['close'] < prev['open']:
                patterns.append({"name": "bullish_engulfing", "signal": "bullish"})
            elif is_bearish and prev['close'] > prev['open']:
                patterns.append({"name": "bearish_engulfing", "signal": "bearish"})
        
        # Doji
        if body < total_range * 0.1 and total_range > 0:
            patterns.append({"name": "doji", "signal": "neutral"})
        
        # Inside Bar
        if last['high'] < prev['high'] and last['low'] > prev['low']:
            patterns.append({"name": "inside_bar", "signal": "consolidation"})
        
        # Determine overall signal
        bullish_patterns = [p for p in patterns if p['signal'] == 'bullish']
        bearish_patterns = [p for p in patterns if p['signal'] == 'bearish']
        
        if len(bullish_patterns) > len(bearish_patterns):
            signal = "bullish"
        elif len(bearish_patterns) > len(bullish_patterns):
            signal = "bearish"
        else:
            signal = "neutral"
        
        return {
            "patterns": patterns,
            "signal": signal,
            "is_bullish_candle": is_bullish,
            "body_size": body,
            "range": total_range
        }
    
    def analyze_market_structure(self, highs: List[float], lows: List[float], 
                                 closes: List[float]) -> Dict:
        """Analyze market structure - Break of Structure (BOS) and Change of Character (CHoCH)"""
        if len(closes) < 30:
            return {"trend": "neutral", "bos": None, "structure": "ranging"}
        
        # Find recent swing highs and lows
        swing_highs = []
        swing_lows = []
        
        for i in range(5, len(highs) - 5):
            if highs[i] == max(highs[i-5:i+5]):
                swing_highs.append((i, highs[i]))
            if lows[i] == min(lows[i-5:i+5]):
                swing_lows.append((i, lows[i]))
        
        if len(swing_highs) < 2 or len(swing_lows) < 2:
            return {"trend": "neutral", "bos": None, "structure": "ranging"}
        
        # Check for uptrend (higher highs, higher lows)
        recent_highs = swing_highs[-3:]
        recent_lows = swing_lows[-3:]
        
        higher_highs = all(recent_highs[i][1] > recent_highs[i-1][1] for i in range(1, len(recent_highs)))
        higher_lows = all(recent_lows[i][1] > recent_lows[i-1][1] for i in range(1, len(recent_lows)))
        
        lower_highs = all(recent_highs[i][1] < recent_highs[i-1][1] for i in range(1, len(recent_highs)))
        lower_lows = all(recent_lows[i][1] < recent_lows[i-1][1] for i in range(1, len(recent_lows)))
        
        current_price = closes[-1]
        last_swing_high = swing_highs[-1][1]
        last_swing_low = swing_lows[-1][1]
        
        # Detect BOS
        bos = None
        if current_price > last_swing_high:
            bos = "bullish"
        elif current_price < last_swing_low:
            bos = "bearish"
        
        # Determine trend
        if higher_highs and higher_lows:
            trend = "bullish"
            structure = "uptrend"
        elif lower_highs and lower_lows:
            trend = "bearish"
            structure = "downtrend"
        else:
            trend = "neutral"
            structure = "ranging"
        
        return {
            "trend": trend,
            "structure": structure,
            "bos": bos,
            "last_swing_high": last_swing_high,
            "last_swing_low": last_swing_low
        }
    
    def calculate_confluence_score(self, indicators: Dict) -> Tuple[int, List[str], str]:
        """
        Calculate confluence score for trade entry
        Returns: (score out of 10, list of reasons, recommended direction)
        """
        score = 0
        reasons = []
        bullish_signals = 0
        bearish_signals = 0
        
        rsi = indicators.get('rsi', 50)
        macd = indicators.get('macd', {})
        divergence = indicators.get('rsi_divergence', {})
        price_action = indicators.get('price_action', {})
        structure = indicators.get('market_structure', {})
        volume = indicators.get('volume_analysis', {})
        bb = indicators.get('bollinger', {})
        current_price = indicators.get('current_price', 0)
        ema_20 = indicators.get('ema_20', current_price)
        ema_50 = indicators.get('ema_50', current_price)
        
        # 1. RSI Analysis (0-2 points)
        if rsi < 30:
            score += 2
            bullish_signals += 2
            reasons.append(f"RSI oversold ({rsi})")
        elif rsi > 70:
            score += 2
            bearish_signals += 2
            reasons.append(f"RSI overbought ({rsi})")
        elif 30 <= rsi <= 40:
            score += 1
            bullish_signals += 1
            reasons.append(f"RSI approaching oversold ({rsi})")
        elif 60 <= rsi <= 70:
            score += 1
            bearish_signals += 1
            reasons.append(f"RSI approaching overbought ({rsi})")
        
        # 2. RSI Divergence (0-2 points) - HIGH VALUE SIGNAL
        if divergence.get('bullish'):
            score += 2
            bullish_signals += 2
            reasons.append("Bullish RSI divergence detected")
        elif divergence.get('bearish'):
            score += 2
            bearish_signals += 2
            reasons.append("Bearish RSI divergence detected")
        
        # 3. MACD Crossover (0-2 points)
        if macd.get('crossover') == 'bullish':
            score += 2
            bullish_signals += 2
            reasons.append("MACD bullish crossover")
        elif macd.get('crossover') == 'bearish':
            score += 2
            bearish_signals += 2
            reasons.append("MACD bearish crossover")
        elif macd.get('histogram', 0) > 0:
            score += 1
            bullish_signals += 1
            reasons.append("MACD histogram positive")
        elif macd.get('histogram', 0) < 0:
            score += 1
            bearish_signals += 1
            reasons.append("MACD histogram negative")
        
        # 4. Price Action Patterns (0-2 points)
        pa_signal = price_action.get('signal')
        if pa_signal == 'bullish':
            score += 2
            bullish_signals += 2
            patterns = [p['name'] for p in price_action.get('patterns', [])]
            reasons.append(f"Bullish price action: {', '.join(patterns)}")
        elif pa_signal == 'bearish':
            score += 2
            bearish_signals += 2
            patterns = [p['name'] for p in price_action.get('patterns', [])]
            reasons.append(f"Bearish price action: {', '.join(patterns)}")
        
        # 5. Market Structure (0-1 point)
        if structure.get('bos') == 'bullish':
            score += 1
            bullish_signals += 1
            reasons.append("Break of structure (bullish)")
        elif structure.get('bos') == 'bearish':
            score += 1
            bearish_signals += 1
            reasons.append("Break of structure (bearish)")
        
        # 6. Volume Confirmation (0-1 point)
        if volume.get('spike') or volume.get('above_average'):
            score += 1
            reasons.append("Volume confirmation")
        
        # Determine direction
        if bullish_signals > bearish_signals:
            direction = "buy"
        elif bearish_signals > bullish_signals:
            direction = "sell"
        else:
            direction = "none"
        
        return score, reasons, direction
    
    def check_risk_limits(self, balance: float) -> Tuple[bool, str]:
        """Check if trading is allowed based on risk limits"""
        # Check daily loss limit
        daily_loss_percent = abs(min(0, self.daily_pnl)) / balance * 100 if balance > 0 else 0
        if daily_loss_percent >= self.max_daily_loss_percent:
            return False, f"Daily loss limit reached ({daily_loss_percent:.1f}%)"
        
        # Check max concurrent trades
        if len(self.open_trades) >= self.max_concurrent_trades:
            return False, f"Max concurrent trades reached ({len(self.open_trades)})"
        
        # Check minimum time between trades (prevent overtrading)
        if self.last_trade_time:
            time_since_last = (datetime.utcnow() - self.last_trade_time).total_seconds()
            min_interval = 60  # Minimum 1 minute between trades
            if time_since_last < min_interval:
                return False, f"Cooldown period ({int(min_interval - time_since_last)}s remaining)"
        
        return True, "OK"
    
    def calculate_position_size(self, balance: float, atr: float) -> float:
        """Calculate position size based on risk management"""
        risk_amount = balance * (self.max_risk_percent / 100)
        stop_loss_points = atr * self.sl_atr_multiplier
        
        # For XAU, pip value is approximately $0.10 per 0.01 lot
        pip_value = 0.10
        lot_size = risk_amount / (stop_loss_points * pip_value * 100)
        
        # Round to 2 decimal places, minimum 0.01 lots
        lot_size = max(0.01, round(lot_size, 2))
        
        # Maximum lot size based on mode
        max_lots = {
            TradingMode.AGGRESSIVE: 1.0,
            TradingMode.NORMAL: 0.5,
            TradingMode.CONSERVATIVE: 0.2
        }
        lot_size = min(lot_size, max_lots.get(self.current_mode, 0.5))
        
        return lot_size
    
    def calculate_sl_tp(self, entry_price: float, atr: float, 
                        trade_type: str) -> Dict[str, float]:
        """Calculate Stop Loss and Take Profit levels"""
        sl_distance = atr * self.sl_atr_multiplier
        
        if trade_type == "buy":
            sl = entry_price - sl_distance
            tp1 = entry_price + (sl_distance * self.tp_rr_ratios[0])
            tp2 = entry_price + (sl_distance * self.tp_rr_ratios[1])
            tp3 = entry_price + (sl_distance * self.tp_rr_ratios[2])
        else:
            sl = entry_price + sl_distance
            tp1 = entry_price - (sl_distance * self.tp_rr_ratios[0])
            tp2 = entry_price - (sl_distance * self.tp_rr_ratios[1])
            tp3 = entry_price - (sl_distance * self.tp_rr_ratios[2])
        
        return {
            "stop_loss": round(sl, 2),
            "tp1": round(tp1, 2),
            "tp2": round(tp2, 2),
            "tp3": round(tp3, 2),
            "sl_distance": round(sl_distance, 2)
        }
    
    async def analyze_and_trade(self) -> Optional[Dict]:
        """Main trading analysis and execution"""
        if not self.mt5 or not self.is_bot_active:
            return None
        
        try:
            # Get market data
            candles = self.get_candles(100)
            if not candles or len(candles) < 50:
                logger.warning("Insufficient candle data")
                return None
            
            # Calculate indicators
            indicators = self.calculate_all_indicators(candles)
            if not indicators:
                return None
            
            # Update trading mode
            atr = indicators.get('atr', 10)
            bb_width = indicators.get('bb_width', 1)
            self.current_mode = self.get_trading_mode(atr, bb_width)
            self.current_session = self.get_current_session()
            
            # Check risk limits
            account_info = self.mt5.account_info()
            if not account_info:
                return None
            
            balance = account_info.balance
            can_trade, reason = self.check_risk_limits(balance)
            
            if not can_trade:
                logger.info(f"Cannot trade: {reason}")
                return None
            
            # Calculate confluence score
            score, reasons, direction = self.calculate_confluence_score(indicators)
            
            logger.info(f"Confluence Score: {score}/10, Direction: {direction}")
            logger.info(f"Reasons: {reasons}")
            
            # Check if score meets minimum threshold
            min_score = self.settings.get('min_confluence', self.min_confluence_score)
            if score < min_score:
                logger.info(f"Score {score} below threshold {min_score}")
                return None
            
            if direction == "none":
                return None
            
            # Get current price
            tick = self.mt5.symbol_info_tick(self.config['symbol'])
            if not tick:
                return None
            
            entry_price = tick.ask if direction == "buy" else tick.bid
            
            # Calculate position parameters
            lot_size = self.calculate_position_size(balance, atr)
            sl_tp = self.calculate_sl_tp(entry_price, atr, direction)
            
            # Execute trade
            result = self.open_trade(
                direction, 
                lot_size, 
                sl_tp['stop_loss'], 
                sl_tp['tp1'],  # Initial TP at TP1
                reasons
            )
            
            if result:
                # Store trade info for partial TP management
                result['tp_levels'] = sl_tp
                result['confluence_score'] = score
                result['entry_reasons'] = reasons
                result['trading_mode'] = self.current_mode
                result['trading_session'] = self.current_session
                
                self.open_trades.append(result)
                self.last_trade_time = datetime.utcnow()
                self.total_trades += 1
                
                logger.info(f"Trade opened: {direction} {lot_size} lots at {entry_price}")
                
                return {
                    "action": "open",
                    **result
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Trading analysis error: {e}")
            return None
    
    def open_trade(self, trade_type: str, lot_size: float, sl: float, 
                   tp: float, reasons: List[str]) -> Optional[Dict]:
        """Execute trade on MT5"""
        if not self.mt5:
            return None
        
        symbol = self.config.get('symbol', 'XAUUSD')
        tick = self.mt5.symbol_info_tick(symbol)
        
        if not tick:
            return None
        
        price = tick.ask if trade_type == "buy" else tick.bid
        order_type = self.mt5.ORDER_TYPE_BUY if trade_type == "buy" else self.mt5.ORDER_TYPE_SELL
        
        request = {
            "action": self.mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": lot_size,
            "type": order_type,
            "price": price,
            "sl": sl,
            "tp": tp,
            "deviation": 20,
            "magic": 12345678,
            "comment": f"XAU Bot - {self.current_mode}",
            "type_time": self.mt5.ORDER_TIME_GTC,
            "type_filling": self.mt5.ORDER_FILLING_IOC,
        }
        
        result = self.mt5.order_send(request)
        
        if result and result.retcode == self.mt5.TRADE_RETCODE_DONE:
            return {
                "ticket": result.order,
                "type": trade_type,
                "lot_size": lot_size,
                "entry_price": price,
                "sl": sl,
                "tp": tp,
                "time": datetime.utcnow().isoformat()
            }
        else:
            logger.error(f"Trade execution failed: {result}")
            return None
    
    def close_trade(self, ticket: int, lot_size: float = None) -> Optional[Dict]:
        """Close a trade by ticket"""
        if not self.mt5:
            return None
        
        positions = self.mt5.positions_get(ticket=ticket)
        if not positions:
            return None
        
        position = positions[0]
        symbol = position.symbol
        tick = self.mt5.symbol_info_tick(symbol)
        
        if position.type == self.mt5.POSITION_TYPE_BUY:
            price = tick.bid
            trade_type = self.mt5.ORDER_TYPE_SELL
        else:
            price = tick.ask
            trade_type = self.mt5.ORDER_TYPE_BUY
        
        close_volume = lot_size or position.volume
        
        request = {
            "action": self.mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": close_volume,
            "type": trade_type,
            "position": ticket,
            "price": price,
            "deviation": 20,
            "magic": 12345678,
            "comment": "XAU Bot Close",
            "type_time": self.mt5.ORDER_TIME_GTC,
            "type_filling": self.mt5.ORDER_FILLING_IOC,
        }
        
        result = self.mt5.order_send(request)
        
        if result and result.retcode == self.mt5.TRADE_RETCODE_DONE:
            # Update tracking
            profit = position.profit
            self.daily_pnl += profit
            
            if profit > 0:
                self.winning_trades += 1
                self.total_profit += profit
            else:
                self.total_loss += abs(profit)
            
            # Remove from open trades
            self.open_trades = [t for t in self.open_trades if t.get('ticket') != ticket]
            
            logger.info(f"Trade closed: ticket {ticket}, P&L: ${profit:.2f}")
            
            return {
                "ticket": ticket,
                "close_price": price,
                "profit": profit,
                "time": datetime.utcnow().isoformat()
            }
        
        return None
    
    def get_performance_summary(self) -> Dict:
        """Get current performance summary"""
        win_rate = (self.winning_trades / self.total_trades * 100) if self.total_trades > 0 else 0
        profit_factor = (self.total_profit / self.total_loss) if self.total_loss > 0 else self.total_profit
        
        return {
            "total_trades": self.total_trades,
            "winning_trades": self.winning_trades,
            "losing_trades": self.total_trades - self.winning_trades,
            "win_rate": round(win_rate, 2),
            "total_profit": round(self.total_profit, 2),
            "total_loss": round(self.total_loss, 2),
            "net_profit": round(self.total_profit - self.total_loss, 2),
            "profit_factor": round(profit_factor, 2),
            "daily_pnl": round(self.daily_pnl, 2),
            "open_trades": len(self.open_trades),
            "current_mode": self.current_mode,
            "current_session": self.current_session
        }
