#!/usr/bin/env python3
"""
XAU Bot MT5 Bridge - Standalone Windows Application
====================================================
ONE-CLICK executable - No Python installation required!

Pre-configured with MT5 credentials:
- Login: 261865470
- Password: Mohyuddin@1107
- Server: Exness-MT5Trial16

Features:
- Double-click to launch GUI immediately
- Auto-connect on launch with saved credentials
- System tray with status indicator
- Auto-reconnect on disconnection
- Heartbeat every 5 seconds
- Saves credentials locally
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
import queue

# Get application directory (works for both script and frozen exe)
if getattr(sys, 'frozen', False):
    APP_DIR = Path(sys.executable).parent
else:
    APP_DIR = Path(__file__).parent

# Setup directories
DATA_DIR = Path.home() / "XAUBot"
DATA_DIR.mkdir(exist_ok=True)
CONFIG_FILE = DATA_DIR / "config.json"
LOG_FILE = DATA_DIR / "bridge.log"

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ========================================
# PRE-CONFIGURED MT5 CREDENTIALS
# ========================================
DEFAULT_MT5_LOGIN = 261865470
DEFAULT_MT5_PASSWORD = "Mohyuddin@1107"
DEFAULT_MT5_SERVER = "Exness-MT5Trial16"
DEFAULT_SERVER_URL = "wss://ai-trade-bot-21.preview.emergentagent.com/api/ws/bridge"

# Default configuration
DEFAULT_CONFIG = {
    "terminal_id": "",
    "bridge_token": "",
    "server_url": DEFAULT_SERVER_URL,
    "mt5_login": DEFAULT_MT5_LOGIN,
    "mt5_password": DEFAULT_MT5_PASSWORD,
    "mt5_server": DEFAULT_MT5_SERVER,
    "symbol": "XAUUSD",
    "timeframe": "M15",
    "auto_connect": True,
    "first_run": True
}

# Constants
HEARTBEAT_INTERVAL = 5  # seconds
CONNECTION_TIMEOUT = 15  # seconds - server marks disconnected if no heartbeat
RECONNECT_DELAY = 3  # seconds


class MT5Bridge:
    def __init__(self):
        self.config = self.load_config()
        self.is_running = False
        self.is_connected_mt5 = False
        self.is_connected_server = False
        self.ws = None
        self.icon = None
        self.loop = None
        self.message_queue = queue.Queue()
        self.last_heartbeat_response = None
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = 100  # Keep trying
        
        # Bot state
        self.is_bot_active = False
        self.bot_settings = {}
        
        # GUI window reference
        self.gui_window = None
        
        # Try to import MT5
        try:
            import MetaTrader5 as mt5
            self.mt5 = mt5
            logger.info("MetaTrader5 module loaded successfully")
        except ImportError:
            self.mt5 = None
            logger.error("MetaTrader5 module not found - trading disabled")
        
        # Try to import notification
        try:
            from win10toast import ToastNotifier
            self.toaster = ToastNotifier()
        except:
            self.toaster = None
    
    def load_config(self):
        """Load configuration from file"""
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, 'r') as f:
                    saved = json.load(f)
                    # Merge with defaults, keeping saved values
                    config = {**DEFAULT_CONFIG, **saved}
                    config['first_run'] = False
                    return config
            except Exception as e:
                logger.error(f"Error loading config: {e}")
        return DEFAULT_CONFIG.copy()
    
    def save_config(self):
        """Save configuration to file"""
        try:
            with open(CONFIG_FILE, 'w') as f:
                json.dump(self.config, f, indent=2)
            logger.info("Configuration saved")
            return True
        except Exception as e:
            logger.error(f"Error saving config: {e}")
            return False
    
    def show_notification(self, title, message):
        """Show Windows notification"""
        logger.info(f"[NOTIFICATION] {title}: {message}")
        if self.toaster:
            try:
                self.toaster.show_toast(title, message, duration=3, threaded=True)
            except:
                pass
    
    def create_gui(self):
        """Create the main GUI window"""
        try:
            import tkinter as tk
            from tkinter import ttk, messagebox
            
            root = tk.Tk()
            root.title('XAU Bot MT5 Bridge')
            root.geometry('600x650')
            root.resizable(False, False)
            self.gui_window = root
            
            # Center window
            root.eval('tk::PlaceWindow . center')
            
            # Style
            style = ttk.Style()
            style.configure('TLabel', font=('Segoe UI', 10))
            style.configure('TButton', font=('Segoe UI', 10))
            style.configure('Header.TLabel', font=('Segoe UI', 18, 'bold'))
            style.configure('Status.TLabel', font=('Segoe UI', 11, 'bold'))
            
            # Header
            header_frame = ttk.Frame(root)
            header_frame.pack(fill='x', pady=15)
            ttk.Label(header_frame, text='🔥 XAU Bot MT5 Bridge', style='Header.TLabel').pack()
            
            # Status Frame
            status_frame = ttk.LabelFrame(root, text='Connection Status', padding=10)
            status_frame.pack(fill='x', padx=20, pady=10)
            
            self.status_mt5_var = tk.StringVar(value='⏳ Checking MT5...')
            self.status_server_var = tk.StringVar(value='⏳ Not Connected')
            self.status_bot_var = tk.StringVar(value='⏳ Bot Inactive')
            
            status_grid = ttk.Frame(status_frame)
            status_grid.pack(fill='x')
            
            ttk.Label(status_grid, text='MT5 Terminal:').grid(row=0, column=0, sticky='w', pady=3)
            self.lbl_mt5 = ttk.Label(status_grid, textvariable=self.status_mt5_var, style='Status.TLabel')
            self.lbl_mt5.grid(row=0, column=1, sticky='w', padx=10)
            
            ttk.Label(status_grid, text='Server:').grid(row=1, column=0, sticky='w', pady=3)
            self.lbl_server = ttk.Label(status_grid, textvariable=self.status_server_var, style='Status.TLabel')
            self.lbl_server.grid(row=1, column=1, sticky='w', padx=10)
            
            ttk.Label(status_grid, text='Trading Bot:').grid(row=2, column=0, sticky='w', pady=3)
            self.lbl_bot = ttk.Label(status_grid, textvariable=self.status_bot_var, style='Status.TLabel')
            self.lbl_bot.grid(row=2, column=1, sticky='w', padx=10)
            
            # Server Connection Frame
            server_frame = ttk.LabelFrame(root, text='Server Connection (from XAU Bot website)', padding=10)
            server_frame.pack(fill='x', padx=20, pady=10)
            
            ttk.Label(server_frame, text='Terminal ID:').grid(row=0, column=0, sticky='w', pady=3)
            self.terminal_id_var = tk.StringVar(value=self.config.get('terminal_id', ''))
            ttk.Entry(server_frame, textvariable=self.terminal_id_var, width=50).grid(row=0, column=1, pady=3, padx=5)
            
            ttk.Label(server_frame, text='Bridge Token:').grid(row=1, column=0, sticky='w', pady=3)
            self.bridge_token_var = tk.StringVar(value=self.config.get('bridge_token', ''))
            ttk.Entry(server_frame, textvariable=self.bridge_token_var, width=50, show='*').grid(row=1, column=1, pady=3, padx=5)
            
            # MT5 Connection Frame
            mt5_frame = ttk.LabelFrame(root, text='MT5 Credentials (Pre-configured)', padding=10)
            mt5_frame.pack(fill='x', padx=20, pady=10)
            
            ttk.Label(mt5_frame, text='MT5 Login:').grid(row=0, column=0, sticky='w', pady=3)
            self.mt5_login_var = tk.StringVar(value=str(self.config.get('mt5_login', DEFAULT_MT5_LOGIN)))
            ttk.Entry(mt5_frame, textvariable=self.mt5_login_var, width=50).grid(row=0, column=1, pady=3, padx=5)
            
            ttk.Label(mt5_frame, text='MT5 Password:').grid(row=1, column=0, sticky='w', pady=3)
            self.mt5_password_var = tk.StringVar(value=self.config.get('mt5_password', DEFAULT_MT5_PASSWORD))
            ttk.Entry(mt5_frame, textvariable=self.mt5_password_var, width=50, show='*').grid(row=1, column=1, pady=3, padx=5)
            
            ttk.Label(mt5_frame, text='MT5 Server:').grid(row=2, column=0, sticky='w', pady=3)
            self.mt5_server_var = tk.StringVar(value=self.config.get('mt5_server', DEFAULT_MT5_SERVER))
            ttk.Entry(mt5_frame, textvariable=self.mt5_server_var, width=50).grid(row=2, column=1, pady=3, padx=5)
            
            # Test result
            self.test_result_var = tk.StringVar(value='')
            ttk.Label(mt5_frame, textvariable=self.test_result_var, wraplength=450).grid(row=3, column=0, columnspan=2, pady=5)
            
            # Buttons Frame
            btn_frame = ttk.Frame(root)
            btn_frame.pack(fill='x', padx=20, pady=15)
            
            def test_mt5():
                self.test_result_var.set('Testing MT5 connection...')
                root.update()
                
                if not self.mt5:
                    self.test_result_var.set('❌ MetaTrader5 module not installed')
                    return
                
                try:
                    result = self.mt5.initialize(
                        login=int(self.mt5_login_var.get()),
                        password=self.mt5_password_var.get(),
                        server=self.mt5_server_var.get()
                    )
                    
                    if result:
                        info = self.mt5.account_info()
                        self.mt5.shutdown()
                        self.test_result_var.set(f'✅ MT5 Connected! Balance: ${info.balance:.2f}')
                    else:
                        error = self.mt5.last_error()
                        self.test_result_var.set(f'❌ MT5 Failed: {error}')
                except Exception as e:
                    self.test_result_var.set(f'❌ Error: {str(e)}')
            
            def save_config():
                self.config['terminal_id'] = self.terminal_id_var.get().strip()
                self.config['bridge_token'] = self.bridge_token_var.get().strip()
                self.config['mt5_login'] = int(self.mt5_login_var.get()) if self.mt5_login_var.get() else DEFAULT_MT5_LOGIN
                self.config['mt5_password'] = self.mt5_password_var.get() or DEFAULT_MT5_PASSWORD
                self.config['mt5_server'] = self.mt5_server_var.get() or DEFAULT_MT5_SERVER
                self.config['first_run'] = False
                
                if self.save_config():
                    messagebox.showinfo('Saved', 'Configuration saved!')
                else:
                    messagebox.showerror('Error', 'Failed to save configuration')
            
            def start_connection():
                save_config()
                if not self.config.get('terminal_id') or not self.config.get('bridge_token'):
                    messagebox.showwarning('Missing Info', 'Please enter Terminal ID and Bridge Token from the XAU Bot website')
                    return
                
                if not self.is_running:
                    threading.Thread(target=self.run_bridge, daemon=True).start()
                    self.update_gui_status()
            
            def stop_connection():
                self.stop_bridge()
                self.update_gui_status()
            
            def minimize_to_tray():
                root.withdraw()
                self.show_notification('XAU Bot', 'Bridge minimized to system tray')
            
            ttk.Button(btn_frame, text='Test MT5', command=test_mt5, width=15).pack(side='left', padx=5)
            ttk.Button(btn_frame, text='Save', command=save_config, width=15).pack(side='left', padx=5)
            ttk.Button(btn_frame, text='Connect', command=start_connection, width=15).pack(side='left', padx=5)
            ttk.Button(btn_frame, text='Disconnect', command=stop_connection, width=15).pack(side='left', padx=5)
            
            # Log Frame
            log_frame = ttk.LabelFrame(root, text='Activity Log', padding=10)
            log_frame.pack(fill='both', expand=True, padx=20, pady=10)
            
            self.log_text = tk.Text(log_frame, height=8, wrap='word', font=('Consolas', 9))
            self.log_text.pack(fill='both', expand=True)
            scrollbar = ttk.Scrollbar(log_frame, command=self.log_text.yview)
            self.log_text.configure(yscrollcommand=scrollbar.set)
            
            # Handle window close
            def on_close():
                if messagebox.askokcancel("Quit", "Stop bridge and close?"):
                    self.stop_bridge()
                    root.destroy()
                    sys.exit(0)
            
            root.protocol("WM_DELETE_WINDOW", on_close)
            
            # Auto-connect if credentials exist
            if self.config.get('terminal_id') and self.config.get('bridge_token') and self.config.get('auto_connect', True):
                root.after(1000, lambda: threading.Thread(target=self.run_bridge, daemon=True).start())
            
            # Start status update loop
            self.update_gui_status()
            
            return root
            
        except ImportError as e:
            logger.error(f"Tkinter not available: {e}")
            return None
    
    def update_gui_status(self):
        """Update GUI status labels"""
        if not self.gui_window:
            return
        
        try:
            # MT5 Status
            if self.is_connected_mt5:
                self.status_mt5_var.set('✅ Connected')
                self.lbl_mt5.configure(foreground='green')
            else:
                self.status_mt5_var.set('❌ Disconnected')
                self.lbl_mt5.configure(foreground='red')
            
            # Server Status
            if self.is_connected_server:
                self.status_server_var.set('✅ Connected')
                self.lbl_server.configure(foreground='green')
            else:
                self.status_server_var.set('❌ Disconnected')
                self.lbl_server.configure(foreground='red')
            
            # Bot Status
            if self.is_bot_active:
                self.status_bot_var.set('🚀 ACTIVE - Trading')
                self.lbl_bot.configure(foreground='green')
            else:
                self.status_bot_var.set('⏸️ Inactive')
                self.lbl_bot.configure(foreground='gray')
            
            # Schedule next update
            self.gui_window.after(1000, self.update_gui_status)
            
        except Exception as e:
            logger.error(f"GUI update error: {e}")
    
    def log_to_gui(self, message):
        """Add message to GUI log"""
        if hasattr(self, 'log_text') and self.log_text:
            try:
                timestamp = datetime.now().strftime('%H:%M:%S')
                self.log_text.insert('end', f"[{timestamp}] {message}\n")
                self.log_text.see('end')
            except:
                pass
    
    async def connect_mt5(self):
        """Connect to MetaTrader 5"""
        if not self.mt5:
            logger.error("MT5 module not available")
            self.log_to_gui("❌ MT5 module not available")
            return False
        
        logger.info("Connecting to MetaTrader 5...")
        self.log_to_gui("Connecting to MT5...")
        
        try:
            result = self.mt5.initialize(
                login=int(self.config.get('mt5_login', DEFAULT_MT5_LOGIN)),
                password=self.config.get('mt5_password', DEFAULT_MT5_PASSWORD),
                server=self.config.get('mt5_server', DEFAULT_MT5_SERVER)
            )
            
            if result:
                info = self.mt5.account_info()
                logger.info(f"MT5 Connected: Account {info.login}, Balance: ${info.balance:.2f}")
                self.log_to_gui(f"✅ MT5 Connected - Balance: ${info.balance:.2f}")
                self.is_connected_mt5 = True
                self.show_notification('XAU Bot', f'MT5 Connected - Balance: ${info.balance:.2f}')
                return True
            else:
                error = self.mt5.last_error()
                logger.error(f"MT5 connection failed: {error}")
                self.log_to_gui(f"❌ MT5 connection failed: {error}")
                self.is_connected_mt5 = False
                return False
                
        except Exception as e:
            logger.error(f"MT5 connection error: {e}")
            self.log_to_gui(f"❌ MT5 error: {e}")
            self.is_connected_mt5 = False
            return False
    
    async def connect_server(self):
        """Connect to XAU Bot server via WebSocket"""
        import websockets
        
        if not self.config.get('terminal_id') or not self.config.get('bridge_token'):
            logger.error("Terminal ID or Bridge Token not configured")
            self.log_to_gui("❌ Missing Terminal ID or Bridge Token")
            return False
        
        server_url = self.config.get('server_url', DEFAULT_SERVER_URL)
        url = f"{server_url}/{self.config['terminal_id']}?token={self.config['bridge_token']}"
        logger.info(f"Connecting to server: {server_url}")
        self.log_to_gui(f"Connecting to server...")
        
        try:
            self.ws = await asyncio.wait_for(
                websockets.connect(url, ping_interval=None),
                timeout=10
            )
            self.is_connected_server = True
            self.reconnect_attempts = 0
            self.last_heartbeat_response = datetime.utcnow()
            logger.info("Server connected successfully!")
            self.log_to_gui("✅ Server connected!")
            self.show_notification('XAU Bot', 'Server Connected - Ready to trade!')
            return True
            
        except asyncio.TimeoutError:
            logger.error("Server connection timed out")
            self.log_to_gui("❌ Server connection timed out")
            self.is_connected_server = False
            return False
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Server connection failed: {e}")
            
            # Check for duplicate connection error
            if "4002" in error_msg or "already connected" in error_msg.lower():
                self.log_to_gui("⚠️ Terminal already connected elsewhere!")
                self.show_notification('XAU Bot', 'This terminal is already connected from another location!')
            else:
                self.log_to_gui(f"❌ Server connection failed: {e}")
            
            self.is_connected_server = False
            return False
    
    async def send_message(self, msg_type: str, data: dict = None):
        """Send message to server"""
        if not self.ws:
            return False
            
        try:
            message = {"type": msg_type, "timestamp": datetime.utcnow().isoformat()}
            if data:
                message["data"] = data
            await self.ws.send(json.dumps(message))
            return True
        except Exception as e:
            logger.error(f"Send error: {e}")
            return False
    
    async def heartbeat_loop(self):
        """Send heartbeat every 5 seconds"""
        while self.is_running:
            try:
                if self.is_connected_server:
                    await self.send_message("heartbeat", {
                        "mt5_connected": self.is_connected_mt5,
                        "bot_active": self.is_bot_active
                    })
                    
                    # Check if server responded to last heartbeat
                    if self.last_heartbeat_response:
                        time_since = (datetime.utcnow() - self.last_heartbeat_response).total_seconds()
                        if time_since > CONNECTION_TIMEOUT:
                            logger.warning(f"No heartbeat response for {time_since:.0f}s - reconnecting...")
                            self.log_to_gui(f"⚠️ Connection lost - reconnecting...")
                            self.is_connected_server = False
                
                await asyncio.sleep(HEARTBEAT_INTERVAL)
                
            except Exception as e:
                logger.error(f"Heartbeat error: {e}")
                await asyncio.sleep(HEARTBEAT_INTERVAL)
    
    async def data_loop(self):
        """Send market data to server"""
        while self.is_running:
            try:
                if not self.is_connected_server or not self.is_connected_mt5 or not self.mt5:
                    await asyncio.sleep(2)
                    continue
                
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
                symbol = self.config.get('symbol', 'XAUUSD')
                tick = self.mt5.symbol_info_tick(symbol)
                if tick:
                    await self.send_message("price_update", {
                        "symbol": symbol,
                        "bid": tick.bid,
                        "ask": tick.ask,
                        "spread": round((tick.ask - tick.bid) * 100, 1),
                        "time": datetime.fromtimestamp(tick.time).isoformat(),
                        "volume": tick.volume
                    })
                
                await asyncio.sleep(2)
                
            except Exception as e:
                logger.error(f"Data loop error: {e}")
                await asyncio.sleep(5)
    
    async def message_loop(self):
        """Listen for server messages"""
        import websockets
        
        while self.is_running:
            try:
                if not self.ws or not self.is_connected_server:
                    await asyncio.sleep(1)
                    continue
                
                message = await asyncio.wait_for(self.ws.recv(), timeout=30)
                data = json.loads(message)
                await self.handle_message(data)
                
            except asyncio.TimeoutError:
                # No message received - that's ok, heartbeat handles connection
                continue
            except websockets.exceptions.ConnectionClosed as e:
                logger.warning(f"WebSocket connection closed: {e}")
                self.log_to_gui("⚠️ WebSocket connection closed")
                self.is_connected_server = False
                await asyncio.sleep(2)
            except Exception as e:
                logger.error(f"Message loop error: {e}")
                await asyncio.sleep(1)
    
    async def handle_message(self, message: dict):
        """Handle incoming server messages"""
        msg_type = message.get("type")
        
        if msg_type == "connected":
            logger.info("Server acknowledged connection")
            self.log_to_gui("✅ Server acknowledged connection")
            
        elif msg_type == "heartbeat_ack":
            self.last_heartbeat_response = datetime.utcnow()
            
        elif msg_type == "ping":
            # Respond to server ping
            await self.send_message("pong")
            
        elif msg_type == "bot_control":
            action = message.get("action")
            if action == "start":
                self.is_bot_active = True
                self.bot_settings = message.get("settings", {})
                logger.info("Trading bot STARTED")
                self.log_to_gui("🚀 AUTO TRADING STARTED!")
                self.show_notification('XAU Bot', '🚀 Auto-trading STARTED!')
            elif action == "stop":
                self.is_bot_active = False
                logger.info("Trading bot STOPPED")
                self.log_to_gui("⏹️ Auto trading stopped")
                self.show_notification('XAU Bot', '⏹️ Auto-trading stopped')
                
        elif msg_type == "error":
            error_msg = message.get("message", "Unknown error")
            logger.error(f"Server error: {error_msg}")
            self.log_to_gui(f"❌ Server error: {error_msg}")
            self.show_notification('XAU Bot Error', error_msg)
    
    async def reconnect_loop(self):
        """Handle reconnection when disconnected"""
        while self.is_running:
            try:
                if not self.is_connected_server and self.reconnect_attempts < self.max_reconnect_attempts:
                    self.reconnect_attempts += 1
                    logger.info(f"Reconnection attempt {self.reconnect_attempts}/{self.max_reconnect_attempts}")
                    self.log_to_gui(f"Reconnecting... (attempt {self.reconnect_attempts})")
                    
                    if await self.connect_server():
                        self.reconnect_attempts = 0
                    else:
                        wait_time = min(30, RECONNECT_DELAY * self.reconnect_attempts)
                        await asyncio.sleep(wait_time)
                else:
                    await asyncio.sleep(5)
                    
            except Exception as e:
                logger.error(f"Reconnect error: {e}")
                await asyncio.sleep(5)
    
    def run_bridge(self):
        """Main bridge loop in thread"""
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        
        try:
            self.loop.run_until_complete(self.async_main())
        except Exception as e:
            logger.error(f"Bridge error: {e}")
        finally:
            self.loop.close()
    
    async def async_main(self):
        """Async main entry point"""
        logger.info("=" * 50)
        logger.info("XAU Bot MT5 Bridge Starting...")
        logger.info("=" * 50)
        self.log_to_gui("Starting bridge...")
        
        self.is_running = True
        
        # Connect to MT5
        if not await self.connect_mt5():
            self.log_to_gui("⚠️ MT5 connection failed - will retry")
            # Continue anyway - server connection can work without MT5
        
        # Connect to server
        if not await self.connect_server():
            self.log_to_gui("⚠️ Server connection failed - will retry")
        
        # Run all loops
        try:
            await asyncio.gather(
                self.heartbeat_loop(),
                self.data_loop(),
                self.message_loop(),
                self.reconnect_loop()
            )
        except Exception as e:
            logger.error(f"Main loop error: {e}")
        finally:
            await self.cleanup()
    
    async def cleanup(self):
        """Clean up connections"""
        logger.info("Cleaning up...")
        self.log_to_gui("Cleaning up...")
        
        if self.ws:
            try:
                await self.ws.close()
            except:
                pass
        
        if self.mt5:
            try:
                self.mt5.shutdown()
            except:
                pass
        
        self.is_connected_mt5 = False
        self.is_connected_server = False
    
    def stop_bridge(self):
        """Stop the bridge"""
        logger.info("Stopping bridge...")
        self.log_to_gui("Stopping bridge...")
        self.is_running = False
        self.is_bot_active = False
        self.show_notification('XAU Bot', 'Bridge stopped')
    
    def run(self):
        """Main entry point - launches GUI immediately"""
        logger.info("XAU Bot MT5 Bridge initializing...")
        
        # Create and run GUI
        gui = self.create_gui()
        
        if gui:
            gui.mainloop()
        else:
            # Fallback to console mode
            logger.info("Running in console mode (no GUI available)")
            if self.config.get('terminal_id') and self.config.get('bridge_token'):
                self.run_bridge()
            else:
                print("Please configure Terminal ID and Bridge Token in config.json")
                print(f"Config file: {CONFIG_FILE}")


def main():
    """Main function"""
    bridge = MT5Bridge()
    bridge.run()


if __name__ == "__main__":
    main()
