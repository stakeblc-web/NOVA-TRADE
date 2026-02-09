"""
XAU Bot MT5 Bridge - Complete Windows Application
=================================================
One-click installer for connecting MT5 to XAU Bot trading system.

Features:
- Auto-detect MT5 installation
- System tray icon with status
- Real-time connection monitoring
- Auto-reconnection
- Configuration wizard
- Desktop shortcut creation
"""

import asyncio
import json
import logging
import os
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

# Setup logging first
log_dir = Path.home() / "XAUBot"
log_dir.mkdir(exist_ok=True)
log_file = log_dir / "bridge.log"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Configuration
CONFIG_FILE = log_dir / "config.json"

# Default MT5 credentials (pre-configured)
DEFAULT_CONFIG = {
    "terminal_id": "",
    "bridge_token": "",
    "server_url": "wss://your-server.com/api/ws/bridge",
    "mt5_login": 261865470,
    "mt5_password": "Mohyuddin@1107",
    "mt5_server": "Exness-MT5Trial16",
    "symbol": "XAUUSD",
    "timeframe": "M15",
    "auto_start": False,
    "minimize_to_tray": True
}


class MT5BridgeApp:
    def __init__(self):
        self.config = self.load_config()
        self.is_running = False
        self.is_connected_mt5 = False
        self.is_connected_server = False
        self.ws = None
        self.icon = None
        self.loop = None
        self.trading_engine = None
        
        # Try to import optional packages
        try:
            import MetaTrader5 as mt5
            self.mt5 = mt5
        except ImportError:
            logger.warning("MetaTrader5 not installed - MT5 features disabled")
            self.mt5 = None
            
        try:
            from win10toast import ToastNotifier
            self.toaster = ToastNotifier()
        except ImportError:
            self.toaster = None
        
    def load_config(self):
        """Load configuration from file or create default"""
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, 'r') as f:
                    config = json.load(f)
                    return {**DEFAULT_CONFIG, **config}
            except:
                pass
        return DEFAULT_CONFIG.copy()
    
    def save_config(self):
        """Save configuration to file"""
        with open(CONFIG_FILE, 'w') as f:
            json.dump(self.config, f, indent=2)
    
    def find_mt5_installation(self):
        """Auto-detect MT5 installation path"""
        common_paths = [
            Path(os.environ.get('PROGRAMFILES', '')) / 'MetaTrader 5',
            Path(os.environ.get('PROGRAMFILES(X86)', '')) / 'MetaTrader 5',
            Path.home() / 'AppData' / 'Roaming' / 'MetaQuotes' / 'Terminal',
            Path('C:/Program Files/MetaTrader 5'),
            Path('C:/Program Files/Exness MetaTrader 5'),
        ]
        
        for path in common_paths:
            if path.exists():
                terminal_exe = path / 'terminal64.exe'
                if terminal_exe.exists():
                    return str(path)
        
        return None
    
    def show_notification(self, title, message):
        """Show Windows notification"""
        if self.toaster:
            try:
                self.toaster.show_toast(title, message, duration=5, threaded=True)
            except:
                pass
        logger.info(f"Notification: {title} - {message}")
    
    def create_tray_icon(self):
        """Create system tray icon"""
        try:
            from PIL import Image
            import pystray
            from pystray import MenuItem as item
            
            def create_icon_image(color):
                img = Image.new('RGB', (64, 64), color)
                return img
            
            def get_status_text(item):
                mt5_status = "✓ MT5 Connected" if self.is_connected_mt5 else "✗ MT5 Disconnected"
                server_status = "✓ Server Connected" if self.is_connected_server else "✗ Server Disconnected"
                return f"{mt5_status}\n{server_status}"
            
            menu = pystray.Menu(
                item('Status', get_status_text, enabled=False),
                item('─' * 20, None, enabled=False),
                item('Start Bridge', self.on_start),
                item('Stop Bridge', self.on_stop),
                item('─' * 20, None, enabled=False),
                item('Configuration...', self.on_configure),
                item('View Logs', self.on_view_logs),
                item('─' * 20, None, enabled=False),
                item('Exit', self.on_exit)
            )
            
            self.icon = pystray.Icon(
                'XAU Bot Bridge',
                create_icon_image('red' if not self.is_connected_server else 'green'),
                'XAU Bot MT5 Bridge',
                menu
            )
            
            return self.icon
        except ImportError:
            logger.warning("pystray not installed - system tray disabled")
            return None
    
    def update_icon(self):
        """Update tray icon based on connection status"""
        if self.icon:
            try:
                from PIL import Image
                color = 'green' if (self.is_connected_mt5 and self.is_connected_server) else 'red'
                self.icon.icon = Image.new('RGB', (64, 64), color)
            except:
                pass
    
    def on_start(self, icon=None, item=None):
        """Start the bridge"""
        if not self.is_running:
            threading.Thread(target=self.run_bridge, daemon=True).start()
    
    def on_stop(self, icon=None, item=None):
        """Stop the bridge"""
        self.is_running = False
        self.show_notification('XAU Bot', 'Bridge stopped')
    
    def on_configure(self, icon=None, item=None):
        """Open configuration dialog"""
        self.show_config_wizard()
    
    def on_view_logs(self, icon=None, item=None):
        """Open log file"""
        if sys.platform == 'win32':
            os.startfile(str(log_file))
        else:
            logger.info(f"Log file: {log_file}")
    
    def on_exit(self, icon=None, item=None):
        """Exit the application"""
        self.is_running = False
        if self.icon:
            self.icon.stop()
        sys.exit(0)
    
    def show_config_wizard(self):
        """Show configuration wizard using tkinter"""
        try:
            import tkinter as tk
            from tkinter import ttk, messagebox
        except ImportError:
            logger.error("tkinter not available for configuration wizard")
            return
        
        root = tk.Tk()
        root.title('XAU Bot Bridge Configuration')
        root.geometry('500x450')
        root.resizable(False, False)
        
        # Style
        style = ttk.Style()
        style.configure('TLabel', font=('Segoe UI', 10))
        style.configure('TEntry', font=('Segoe UI', 10))
        style.configure('TButton', font=('Segoe UI', 10))
        
        # Header
        header = ttk.Label(root, text='XAU Bot MT5 Bridge Setup', font=('Segoe UI', 16, 'bold'))
        header.pack(pady=20)
        
        # Frame for inputs
        frame = ttk.Frame(root, padding=20)
        frame.pack(fill='both', expand=True)
        
        # Terminal ID
        ttk.Label(frame, text='Terminal ID (from dashboard):').grid(row=0, column=0, sticky='w', pady=5)
        terminal_id_var = tk.StringVar(value=self.config.get('terminal_id', ''))
        ttk.Entry(frame, textvariable=terminal_id_var, width=40).grid(row=0, column=1, pady=5)
        
        # Bridge Token
        ttk.Label(frame, text='Bridge Token (from dashboard):').grid(row=1, column=0, sticky='w', pady=5)
        bridge_token_var = tk.StringVar(value=self.config.get('bridge_token', ''))
        ttk.Entry(frame, textvariable=bridge_token_var, width=40, show='*').grid(row=1, column=1, pady=5)
        
        # MT5 Login (pre-filled)
        ttk.Label(frame, text='MT5 Login:').grid(row=2, column=0, sticky='w', pady=5)
        mt5_login_var = tk.StringVar(value=str(self.config.get('mt5_login', '')))
        ttk.Entry(frame, textvariable=mt5_login_var, width=40).grid(row=2, column=1, pady=5)
        
        # MT5 Password (pre-filled)
        ttk.Label(frame, text='MT5 Password:').grid(row=3, column=0, sticky='w', pady=5)
        mt5_password_var = tk.StringVar(value=self.config.get('mt5_password', ''))
        ttk.Entry(frame, textvariable=mt5_password_var, width=40, show='*').grid(row=3, column=1, pady=5)
        
        # MT5 Server (pre-filled)
        ttk.Label(frame, text='MT5 Server:').grid(row=4, column=0, sticky='w', pady=5)
        mt5_server_var = tk.StringVar(value=self.config.get('mt5_server', ''))
        ttk.Entry(frame, textvariable=mt5_server_var, width=40).grid(row=4, column=1, pady=5)
        
        # Server URL
        ttk.Label(frame, text='Server URL:').grid(row=5, column=0, sticky='w', pady=5)
        server_url_var = tk.StringVar(value=self.config.get('server_url', ''))
        ttk.Entry(frame, textvariable=server_url_var, width=40).grid(row=5, column=1, pady=5)
        
        # Status label
        status_var = tk.StringVar(value='')
        status_label = ttk.Label(frame, textvariable=status_var, foreground='blue')
        status_label.grid(row=6, column=0, columnspan=2, pady=10)
        
        def test_connection():
            if not self.mt5:
                status_var.set('✗ MetaTrader5 package not installed')
                status_label.configure(foreground='red')
                return
                
            status_var.set('Testing MT5 connection...')
            root.update()
            
            try:
                if self.mt5.initialize(
                    login=int(mt5_login_var.get()),
                    password=mt5_password_var.get(),
                    server=mt5_server_var.get()
                ):
                    info = self.mt5.account_info()
                    self.mt5.shutdown()
                    status_var.set(f'✓ Connected! Balance: ${info.balance:.2f}')
                    status_label.configure(foreground='green')
                else:
                    status_var.set(f'✗ Connection failed: {self.mt5.last_error()}')
                    status_label.configure(foreground='red')
            except Exception as e:
                status_var.set(f'✗ Error: {str(e)}')
                status_label.configure(foreground='red')
        
        def save_and_close():
            self.config['terminal_id'] = terminal_id_var.get()
            self.config['bridge_token'] = bridge_token_var.get()
            self.config['mt5_login'] = int(mt5_login_var.get()) if mt5_login_var.get() else 0
            self.config['mt5_password'] = mt5_password_var.get()
            self.config['mt5_server'] = mt5_server_var.get()
            self.config['server_url'] = server_url_var.get()
            self.save_config()
            messagebox.showinfo('Success', 'Configuration saved!')
            root.destroy()
        
        # Buttons
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=7, column=0, columnspan=2, pady=20)
        
        ttk.Button(btn_frame, text='Test MT5 Connection', command=test_connection).pack(side='left', padx=5)
        ttk.Button(btn_frame, text='Save & Close', command=save_and_close).pack(side='left', padx=5)
        ttk.Button(btn_frame, text='Cancel', command=root.destroy).pack(side='left', padx=5)
        
        root.mainloop()
    
    async def connect_mt5(self):
        """Initialize connection to MT5"""
        if not self.mt5:
            logger.error("MetaTrader5 package not available")
            return False
            
        logger.info("Connecting to MetaTrader 5...")
        
        initialized = self.mt5.initialize(
            login=self.config['mt5_login'],
            password=self.config['mt5_password'],
            server=self.config['mt5_server']
        )
        
        if not initialized:
            error = self.mt5.last_error()
            logger.error(f"MT5 initialization failed: {error}")
            self.is_connected_mt5 = False
            return False
        
        info = self.mt5.account_info()
        logger.info(f"MT5 connected: Account {info.login}, Balance: ${info.balance:.2f}")
        self.is_connected_mt5 = True
        self.update_icon()
        self.show_notification('XAU Bot', f'MT5 Connected - Balance: ${info.balance:.2f}')
        return True
    
    async def connect_server(self):
        """Connect to XAU Bot server via WebSocket"""
        try:
            import websockets
        except ImportError:
            logger.error("websockets package not installed")
            return False
            
        if not self.config['terminal_id'] or not self.config['bridge_token']:
            logger.error("Terminal ID or Bridge Token not configured")
            return False
        
        url = f"{self.config['server_url']}/{self.config['terminal_id']}?token={self.config['bridge_token']}"
        
        try:
            self.ws = await websockets.connect(url)
            self.is_connected_server = True
            self.update_icon()
            logger.info("Connected to XAU Bot server")
            self.show_notification('XAU Bot', 'Server connected - Ready to trade!')
            return True
        except Exception as e:
            logger.error(f"Server connection failed: {e}")
            self.is_connected_server = False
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
    
    def run_bridge(self):
        """Main bridge run method in separate thread"""
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        
        try:
            self.loop.run_until_complete(self.async_run())
        except Exception as e:
            logger.error(f"Bridge error: {e}")
        finally:
            self.loop.close()
    
    async def async_run(self):
        """Async main run method"""
        logger.info("="*50)
        logger.info("XAU Bot MT5 Bridge Starting...")
        logger.info("="*50)
        
        # Initialize trading engine
        from trading_engine import TradingEngine
        self.trading_engine = TradingEngine(self.config, self.mt5)
        
        # Connect to MT5
        if not await self.connect_mt5():
            self.show_notification('XAU Bot', 'Failed to connect to MT5')
            return
        
        # Connect to server
        if not await self.connect_server():
            self.show_notification('XAU Bot', 'Failed to connect to server')
            if self.mt5:
                self.mt5.shutdown()
            return
        
        self.is_running = True
        
        try:
            await asyncio.gather(
                self.data_loop(),
                self.message_loop(),
                self.trading_loop()
            )
        except Exception as e:
            logger.error(f"Bridge error: {e}")
        finally:
            self.is_running = False
            if self.ws:
                await self.ws.close()
            if self.mt5:
                self.mt5.shutdown()
            logger.info("Bridge stopped")
    
    async def data_loop(self):
        """Loop for sending data to server"""
        while self.is_running:
            try:
                await self.send_message("heartbeat")
                
                if self.mt5:
                    # Account info
                    info = self.mt5.account_info()
                    if info:
                        await self.send_message("account_update", {
                            "balance": info.balance,
                            "equity": info.equity,
                            "margin": info.margin,
                            "free_margin": info.margin_free,
                            "leverage": info.leverage,
                            "currency": info.currency,
                            "profit": info.profit
                        })
                    
                    # Price data
                    tick = self.mt5.symbol_info_tick(self.config['symbol'])
                    if tick:
                        await self.send_message("price_update", {
                            "symbol": self.config['symbol'],
                            "bid": tick.bid,
                            "ask": tick.ask,
                            "spread": round((tick.ask - tick.bid) * 100, 1),
                            "time": datetime.fromtimestamp(tick.time).isoformat(),
                            "volume": tick.volume
                        })
                    
                    # Candles and indicators
                    if self.trading_engine:
                        candles = self.trading_engine.get_candles(100)
                        if candles:
                            await self.send_message("candle_data", {"candles": candles})
                            indicators = self.trading_engine.calculate_all_indicators(candles)
                            if indicators:
                                await self.send_message("indicators", {"indicators": indicators})
                
                await asyncio.sleep(2)
                
            except Exception as e:
                logger.error(f"Data loop error: {e}")
                await asyncio.sleep(5)
    
    async def message_loop(self):
        """Listen for server messages"""
        import websockets
        
        while self.is_running:
            try:
                if self.ws:
                    message = await self.ws.recv()
                    data = json.loads(message)
                    await self.handle_server_message(data)
            except websockets.exceptions.ConnectionClosed:
                logger.warning("Server connection closed, reconnecting...")
                self.is_connected_server = False
                self.update_icon()
                await asyncio.sleep(5)
                await self.connect_server()
            except Exception as e:
                logger.error(f"Message loop error: {e}")
                await asyncio.sleep(1)
    
    async def trading_loop(self):
        """Main trading decision loop"""
        while self.is_running:
            try:
                if self.trading_engine and self.trading_engine.is_bot_active:
                    trade_signal = await self.trading_engine.analyze_and_trade()
                    if trade_signal:
                        msg_type = "trade_opened" if trade_signal.get('action') == 'open' else "trade_closed"
                        await self.send_message(msg_type, trade_signal)
                
                await asyncio.sleep(5)
                
            except Exception as e:
                logger.error(f"Trading loop error: {e}")
                await asyncio.sleep(10)
    
    async def handle_server_message(self, message: dict):
        """Handle messages from server"""
        msg_type = message.get("type")
        
        if msg_type == "connected":
            logger.info("Server acknowledged connection")
            
        elif msg_type == "bot_control":
            action = message.get("action")
            if action == "start":
                if self.trading_engine:
                    self.trading_engine.is_bot_active = True
                    self.trading_engine.settings = message.get("settings", {})
                logger.info("Bot started")
                self.show_notification('XAU Bot', 'Auto-trading STARTED!')
            elif action == "stop":
                if self.trading_engine:
                    self.trading_engine.is_bot_active = False
                logger.info("Bot stopped")
                self.show_notification('XAU Bot', 'Auto-trading STOPPED')
                
        elif msg_type == "close_trade":
            if self.trading_engine:
                data = message.get("data", {})
                result = self.trading_engine.close_trade(data.get("ticket"), data.get("lot_size"))
                if result:
                    await self.send_message("trade_closed", result)
    
    def run(self):
        """Main entry point"""
        # Check if first run - show config wizard
        if not self.config.get('terminal_id'):
            self.show_config_wizard()
        
        # Try to create system tray
        icon = self.create_tray_icon()
        
        if icon:
            # Auto-start if configured
            if self.config.get('auto_start'):
                self.on_start()
            icon.run()
        else:
            # No tray support - run directly
            self.run_bridge()


def main():
    app = MT5BridgeApp()
    app.run()


if __name__ == "__main__":
    main()
