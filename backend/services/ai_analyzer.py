from datetime import datetime
from typing import Optional, Dict, List, Any
import os
import logging
import json

logger = logging.getLogger(__name__)

class AIAnalyzer:
    def __init__(self):
        self.api_key = os.environ.get("EMERGENT_LLM_KEY")
        self.chat = None
    
    async def _get_chat(self, session_id: str):
        """Get or create chat instance"""
        from emergentintegrations.llm.chat import LlmChat
        
        if not self.chat:
            self.chat = LlmChat(
                api_key=self.api_key,
                session_id=session_id,
                system_message="""You are an expert XAU/USD (Gold) trading analyst AI. Your role is to:
1. Analyze market conditions, price action, and technical indicators
2. Identify high-probability trade setups with multiple confluence factors
3. Provide clear entry/exit reasoning for trades
4. Generate professional trade journal entries
5. Assess risk and recommend position sizing

Always be precise with numbers and conservative with risk. Target 70%+ win rate with minimum 1:2 risk-reward ratio.

Format your analysis in clear sections:
- MARKET OVERVIEW
- TECHNICAL ANALYSIS
- CONFLUENCE FACTORS
- TRADE RECOMMENDATION (if any)
- RISK ASSESSMENT"""
            ).with_model("openai", "gpt-5.2")
        
        return self.chat
    
    async def analyze_market_conditions(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze current market conditions"""
        try:
            from emergentintegrations.llm.chat import UserMessage
            
            chat = await self._get_chat(f"market_analysis_{datetime.utcnow().strftime('%Y%m%d_%H')}")
            
            prompt = f"""Analyze the following XAU/USD market data and provide trading analysis:

Current Price: ${market_data.get('current_price', 0):.2f}
Bid: ${market_data.get('bid', 0):.2f}
Ask: ${market_data.get('ask', 0):.2f}
Spread: {market_data.get('spread', 0):.1f} pips

Recent Candles (OHLC):
{self._format_candles(market_data.get('candles', []))}

Indicators:
- RSI (14): {market_data.get('rsi', 50):.2f}
- MACD: {market_data.get('macd', 0):.4f}
- MACD Signal: {market_data.get('macd_signal', 0):.4f}
- MACD Histogram: {market_data.get('macd_histogram', 0):.4f}
- ATR (14): {market_data.get('atr', 0):.2f}
- Bollinger Upper: ${market_data.get('bb_upper', 0):.2f}
- Bollinger Lower: ${market_data.get('bb_lower', 0):.2f}
- Bollinger Width: {market_data.get('bb_width', 0):.2f}%
- EMA 20: ${market_data.get('ema_20', 0):.2f}
- EMA 50: ${market_data.get('ema_50', 0):.2f}
- EMA 200: ${market_data.get('ema_200', 0):.2f}

Current Session: {market_data.get('session', 'Unknown')}
Volatility Level: {market_data.get('volatility_level', 'Medium')}

Provide your analysis with:
1. Overall market sentiment (bullish/bearish/neutral)
2. Key support and resistance levels
3. Any detected patterns (divergences, pin bars, engulfing, etc.)
4. Trade recommendation (BUY/SELL/WAIT) with confidence level
5. Suggested entry, stop loss, and take profit levels if recommending a trade
"""
            
            message = UserMessage(text=prompt)
            response = await chat.send_message(message)
            
            return {
                "success": True,
                "analysis": response,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"AI analysis error: {e}")
            return {
                "success": False,
                "error": str(e),
                "analysis": "Unable to perform AI analysis at this time."
            }
    
    async def generate_trade_entry_analysis(self, trade_data: Dict[str, Any]) -> str:
        """Generate AI analysis for trade entry"""
        try:
            from emergentintegrations.llm.chat import UserMessage
            
            chat = await self._get_chat(f"trade_entry_{trade_data.get('trade_id', 'unknown')}")
            
            prompt = f"""Generate a professional trade journal entry for the following XAU/USD trade:

TRADE DETAILS:
- Type: {trade_data.get('trade_type', 'Unknown')}
- Entry Price: ${trade_data.get('entry_price', 0):.2f}
- Stop Loss: ${trade_data.get('stop_loss', 0):.2f}
- Take Profit 1: ${trade_data.get('tp1', 0):.2f}
- Take Profit 2: ${trade_data.get('tp2', 0):.2f}
- Take Profit 3: ${trade_data.get('tp3', 0):.2f}
- Lot Size: {trade_data.get('lot_size', 0.01)}
- Risk: {trade_data.get('risk_percent', 2)}%

MARKET CONDITIONS:
- Trading Session: {trade_data.get('session', 'Unknown')}
- Trading Mode: {trade_data.get('mode', 'Normal')}
- ATR: {trade_data.get('atr', 0):.2f}
- RSI: {trade_data.get('rsi', 50):.2f}

CONFLUENCE FACTORS:
{json.dumps(trade_data.get('confluence_factors', {}), indent=2)}

Write a concise but comprehensive trade journal entry explaining:
1. Why this trade was taken
2. The confluence factors that aligned
3. Risk management approach
4. Expected outcomes and scenarios
"""
            
            message = UserMessage(text=prompt)
            response = await chat.send_message(message)
            return response
            
        except Exception as e:
            logger.error(f"Trade entry analysis error: {e}")
            return f"Trade opened based on technical confluence at ${trade_data.get('entry_price', 0):.2f}"
    
    async def generate_trade_exit_analysis(self, trade_data: Dict[str, Any]) -> str:
        """Generate AI analysis for trade exit"""
        try:
            from emergentintegrations.llm.chat import UserMessage
            
            chat = await self._get_chat(f"trade_exit_{trade_data.get('trade_id', 'unknown')}")
            
            prompt = f"""Generate a trade exit analysis for the following closed XAU/USD trade:

TRADE SUMMARY:
- Type: {trade_data.get('trade_type', 'Unknown')}
- Entry Price: ${trade_data.get('entry_price', 0):.2f}
- Exit Price: ${trade_data.get('exit_price', 0):.2f}
- Exit Reason: {trade_data.get('exit_reason', 'Unknown')}
- Profit/Loss: ${trade_data.get('profit_loss', 0):.2f}
- Duration: {trade_data.get('duration', 'Unknown')}

Provide:
1. Brief analysis of trade outcome
2. What went well
3. What could be improved
4. Lessons learned for future trades
"""
            
            message = UserMessage(text=prompt)
            response = await chat.send_message(message)
            return response
            
        except Exception as e:
            logger.error(f"Trade exit analysis error: {e}")
            return f"Trade closed with P&L: ${trade_data.get('profit_loss', 0):.2f}"
    
    async def detect_patterns(self, candles: List[Dict]) -> Dict[str, Any]:
        """Detect candlestick patterns using AI"""
        try:
            from emergentintegrations.llm.chat import UserMessage
            
            chat = await self._get_chat(f"pattern_detection_{datetime.utcnow().strftime('%Y%m%d_%H%M')}")
            
            prompt = f"""Analyze these XAU/USD candles for patterns:

{self._format_candles(candles[-20:])}

Identify any of these patterns:
1. Pin bars (bullish/bearish)
2. Engulfing patterns
3. Doji formations
4. Inside bars
5. RSI divergence signals
6. Support/resistance levels
7. Trend direction

Return your findings in a structured format with confidence levels.
"""
            
            message = UserMessage(text=prompt)
            response = await chat.send_message(message)
            
            return {
                "success": True,
                "patterns": response,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Pattern detection error: {e}")
            return {"success": False, "error": str(e)}
    
    def _format_candles(self, candles: List[Dict]) -> str:
        """Format candles for AI prompt"""
        if not candles:
            return "No candle data available"
        
        formatted = []
        for i, c in enumerate(candles[-10:]):  # Last 10 candles
            formatted.append(
                f"  {i+1}. O: ${c.get('open', 0):.2f} | H: ${c.get('high', 0):.2f} | "
                f"L: ${c.get('low', 0):.2f} | C: ${c.get('close', 0):.2f} | "
                f"V: {c.get('volume', 0):.0f}"
            )
        return "\n".join(formatted)
