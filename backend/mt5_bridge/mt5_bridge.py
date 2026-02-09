"""
XAU Bot MT5 Bridge Application
================================
This bridge connects your MetaTrader 5 terminal to the XAU Bot trading system.
Run this on your Windows PC where MT5 is installed.

Requirements:
- Python 3.8+
- MetaTrader 5 installed
- pip install MetaTrader5 websockets asyncio

Usage:
1. Edit the configuration below with your terminal details
2. Run: python mt5_bridge.py
"""

import asyncio
import json
import logging
from datetime import datetime
import time
import sys

# Configuration - EDIT THESE VALUES
CONFIG = {
    "TERMINAL_ID": "YOUR_TERMINAL_ID",  # Get from XAU Bot dashboard
    "BRIDGE_TOKEN": "YOUR_BRIDGE_TOKEN",  # Get from XAU Bot dashboard
    "SERVER_URL": "wss://your-server.com/api/ws/bridge",  # Your server WebSocket URL
    "MT5_PATH": None,  # Optional: Path to MT5 terminal if not default
    "SYMBOL": "XAUUSD",  # Trading symbol
    "TIMEFRAME": "M15",  # Default timeframe
}

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

try:
    import MetaTrader5 as mt5
    import websockets
except ImportError as e:
    logger.error(f"Missing required package: {e}")
    logger.error("Please install: pip install MetaTrader5 websockets")
    sys.exit(1)

class MT5Bridge:
    def __init__(self, config):
        self.config = config
        self.ws = None
        self.is_running = False
        self.is_bot_active = False
        self.bot_settings = {}
        
    async def connect_mt5(self):
        """Initialize connection to MT5"""
        logger.info("Connecting to MetaTrader 5...")
        
        if self.config.get("MT5_PATH"):
            initialized = mt5.initialize(self.config["MT5_PATH"])
        else:
            initialized = mt5.initialize()
            
        if not initialized:
            logger.error(f"MT5 initialization failed: {mt5.last_error()}")
            return False
            
        logger.info(f"MT5 connected: {mt5.terminal_info()}")
        return True
    
    async def connect_server(self):
        """Connect to XAU Bot server via WebSocket"""
        url = f"{self.config['SERVER_URL']}/{self.config['TERMINAL_ID']}?token={self.config['BRIDGE_TOKEN']}"
        
        try:
            self.ws = await websockets.connect(url)
            logger.info("Connected to XAU Bot server")
            return True
        except Exception as e:
            logger.error(f"Server connection failed: {e}")
            return False
    
    async def send_message(self, msg_type: str, data: dict = None):
        """Send message to server"""
        if self.ws:
            try:
                message = {"type": msg_type}
                if data:
                    message["data"] = data
                await self.ws.send(json.dumps(message))
            except Exception as e:
                logger.error(f"Send error: {e}")
    
    async def get_account_info(self):
        """Get MT5 account information"""
        info = mt5.account_info()
        if info:
            return {
                "balance": info.balance,
                "equity": info.equity,
                "margin": info.margin,
                "free_margin": info.margin_free,
                "leverage": info.leverage,
                "currency": info.currency,
                "profit": info.profit
            }
        return None
    
    async def get_price_data(self):
        """Get current price for symbol"""
        tick = mt5.symbol_info_tick(self.config["SYMBOL"])
        if tick:
            return {
                "symbol": self.config["SYMBOL"],
                "bid": tick.bid,
                "ask": tick.ask,
                "spread": round((tick.ask - tick.bid) * 100, 1),
                "time": datetime.fromtimestamp(tick.time).isoformat(),
                "volume": tick.volume
            }
        return None
    
    async def get_candles(self, count: int = 100):
        """Get candlestick data"""
        timeframe_map = {
            "M1": mt5.TIMEFRAME_M1,
            "M5": mt5.TIMEFRAME_M5,
            "M15": mt5.TIMEFRAME_M15,
            "M30": mt5.TIMEFRAME_M30,
            "H1": mt5.TIMEFRAME_H1,
            "H4": mt5.TIMEFRAME_H4,
            "D1": mt5.TIMEFRAME_D1,
        }
        
        tf = timeframe_map.get(self.config["TIMEFRAME"], mt5.TIMEFRAME_M15)
        rates = mt5.copy_rates_from_pos(self.config["SYMBOL"], tf, 0, count)
        
        if rates is not None:
            candles = []
            for rate in rates:
                candles.append({
                    "time": datetime.fromtimestamp(rate['time']).isoformat(),
                    "open": rate['open'],
                    "high": rate['high'],
                    "low": rate['low'],
                    "close": rate['close'],
                    "volume": rate['tick_volume']
                })
            return candles
        return []
    
    async def calculate_indicators(self, candles):
        """Calculate technical indicators"""
        if len(candles) < 20:
            return {}
        
        closes = [c['close'] for c in candles]
        highs = [c['high'] for c in candles]
        lows = [c['low'] for c in candles]
        
        # Simple RSI calculation
        def calc_rsi(prices, period=14):
            if len(prices) < period + 1:
                return 50
            gains, losses = [], []
            for i in range(1, len(prices)):
                diff = prices[i] - prices[i-1]
                gains.append(max(diff, 0))
                losses.append(abs(min(diff, 0)))
            avg_gain = sum(gains[-period:]) / period
            avg_loss = sum(losses[-period:]) / period
            if avg_loss == 0:
                return 100
            rs = avg_gain / avg_loss
            return 100 - (100 / (1 + rs))
        
        # Simple ATR calculation
        def calc_atr(highs, lows, closes, period=14):
            if len(closes) < period + 1:
                return 0
            trs = []
            for i in range(1, len(closes)):
                tr = max(
                    highs[i] - lows[i],
                    abs(highs[i] - closes[i-1]),
                    abs(lows[i] - closes[i-1])
                )
                trs.append(tr)
            return sum(trs[-period:]) / period
        
        # EMA calculation
        def calc_ema(prices, period):
            if len(prices) < period:
                return prices[-1]
            multiplier = 2 / (period + 1)
            ema = sum(prices[:period]) / period
            for price in prices[period:]:
                ema = (price * multiplier) + (ema * (1 - multiplier))
            return ema
        
        return {
            "rsi": round(calc_rsi(closes), 2),
            "atr": round(calc_atr(highs, lows, closes), 2),
            "ema_20": round(calc_ema(closes, 20), 2),
            "ema_50": round(calc_ema(closes, 50), 2),
            "ema_200": round(calc_ema(closes, 200), 2) if len(closes) >= 200 else closes[-1],
            "current_price": closes[-1]
        }
    
    async def open_trade(self, trade_type: str, lot_size: float, sl: float, tp: float):
        """Open a trade"""
        symbol = self.config["SYMBOL"]
        
        # Get current price
        tick = mt5.symbol_info_tick(symbol)
        if not tick:
            return None
            
        price = tick.ask if trade_type == "buy" else tick.bid
        
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": lot_size,
            "type": mt5.ORDER_TYPE_BUY if trade_type == "buy" else mt5.ORDER_TYPE_SELL,
            "price": price,
            "sl": sl,
            "tp": tp,
            "deviation": 20,
            "magic": 12345678,
            "comment": "XAU Bot Trade",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        
        result = mt5.order_send(request)
        
        if result and result.retcode == mt5.TRADE_RETCODE_DONE:
            logger.info(f"Trade opened: {trade_type} {lot_size} lots at {price}")
            return {
                "ticket": result.order,
                "type": trade_type,
                "lot_size": lot_size,
                "entry_price": price,
                "sl": sl,
                "tp": tp
            }
        else:
            logger.error(f"Trade failed: {result}")
            return None
    
    async def close_trade(self, ticket: int, lot_size: float = None):
        """Close a trade by ticket"""
        position = mt5.positions_get(ticket=ticket)
        if not position:
            return False
            
        position = position[0]
        symbol = position.symbol
        tick = mt5.symbol_info_tick(symbol)
        
        if position.type == mt5.POSITION_TYPE_BUY:
            price = tick.bid
            trade_type = mt5.ORDER_TYPE_SELL
        else:
            price = tick.ask
            trade_type = mt5.ORDER_TYPE_BUY
        
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": lot_size or position.volume,
            "type": trade_type,
            "position": ticket,
            "price": price,
            "deviation": 20,
            "magic": 12345678,
            "comment": "XAU Bot Close",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        
        result = mt5.order_send(request)
        
        if result and result.retcode == mt5.TRADE_RETCODE_DONE:
            logger.info(f"Trade closed: ticket {ticket}")
            return True
        return False
    
    async def handle_server_message(self, message: dict):
        """Handle messages from server"""
        msg_type = message.get("type")
        
        if msg_type == "connected":
            logger.info("Server acknowledged connection")
            
        elif msg_type == "bot_control":
            action = message.get("action")
            if action == "start":
                self.is_bot_active = True
                self.bot_settings = message.get("settings", {})
                logger.info("Bot started with settings: %s", self.bot_settings)
            elif action == "stop":
                self.is_bot_active = False
                logger.info("Bot stopped")
                
        elif msg_type == "open_trade":
            data = message.get("data", {})
            result = await self.open_trade(
                data.get("type"),
                data.get("lot_size"),
                data.get("sl"),
                data.get("tp")
            )
            if result:
                await self.send_message("trade_opened", result)
                
        elif msg_type == "close_trade":
            data = message.get("data", {})
            await self.close_trade(data.get("ticket"), data.get("lot_size"))
    
    async def data_loop(self):
        """Main loop for sending data to server"""
        while self.is_running:
            try:
                # Send heartbeat
                await self.send_message("heartbeat")
                
                # Send account info
                account = await self.get_account_info()
                if account:
                    await self.send_message("account_update", account)
                
                # Send price data
                price = await self.get_price_data()
                if price:
                    await self.send_message("price_update", price)
                
                # Send candles and indicators periodically
                candles = await self.get_candles(100)
                if candles:
                    await self.send_message("candle_data", {"candles": candles})
                    
                    indicators = await self.calculate_indicators(candles)
                    if indicators:
                        await self.send_message("indicators", {"indicators": indicators})
                
                await asyncio.sleep(2)  # Update every 2 seconds
                
            except Exception as e:
                logger.error(f"Data loop error: {e}")
                await asyncio.sleep(5)
    
    async def message_loop(self):
        """Listen for server messages"""
        while self.is_running:
            try:
                if self.ws:
                    message = await self.ws.recv()
                    data = json.loads(message)
                    await self.handle_server_message(data)
            except websockets.exceptions.ConnectionClosed:
                logger.warning("Server connection closed, reconnecting...")
                await asyncio.sleep(5)
                await self.connect_server()
            except Exception as e:
                logger.error(f"Message loop error: {e}")
                await asyncio.sleep(1)
    
    async def run(self):
        """Main run method"""
        logger.info("=" * 50)
        logger.info("XAU Bot MT5 Bridge Starting...")
        logger.info("=" * 50)
        
        # Connect to MT5
        if not await self.connect_mt5():
            return
        
        # Connect to server
        if not await self.connect_server():
            mt5.shutdown()
            return
        
        self.is_running = True
        
        try:
            # Run both loops concurrently
            await asyncio.gather(
                self.data_loop(),
                self.message_loop()
            )
        except KeyboardInterrupt:
            logger.info("Shutting down...")
        finally:
            self.is_running = False
            if self.ws:
                await self.ws.close()
            mt5.shutdown()
            logger.info("Bridge stopped")


async def main():
    # Validate configuration
    if CONFIG["TERMINAL_ID"] == "YOUR_TERMINAL_ID":
        logger.error("Please configure your TERMINAL_ID in the script!")
        logger.error("Get your terminal ID from the XAU Bot dashboard after connecting.")
        return
    
    if CONFIG["BRIDGE_TOKEN"] == "YOUR_BRIDGE_TOKEN":
        logger.error("Please configure your BRIDGE_TOKEN in the script!")
        logger.error("Get your bridge token from the XAU Bot dashboard after connecting.")
        return
    
    bridge = MT5Bridge(CONFIG)
    await bridge.run()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBridge stopped by user")
