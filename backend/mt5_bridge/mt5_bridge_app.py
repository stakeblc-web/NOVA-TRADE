"""
XAU Bot MT5 Bridge - Standalone Windows Application
====================================================
ONE-CLICK executable - No Python installation required!

Pre-configured with MT5 credentials:
- Login: 261865470
- Password: Mohyuddin@1107
- Server: Exness-MT5Trial16

Features:
- Auto-connect on launch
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

# Default configuration with pre-filled MT5 credentials
DEFAULT_CONFIG = {
    "terminal_id": "",
    "bridge_token": "",
    "server_url": "wss://jeltzz-m0cw8m-8001.preview.emergentagent.com/api/ws/bridge",
    "mt5_login": 261865470,
    "mt5_password": "Mohyuddin@1107",
    "mt5_server": "Exness-MT5Trial16",
    "symbol": "XAUUSD",
    "timeframe": "M15",
    "auto_connect": True,
    "first_run": True
}

# Constants
HEARTBEAT_INTERVAL = 5  # seconds
CONNECTION_TIMEOUT = 15  # seconds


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
        self.max_reconnect_attempts = 10
        
        # Bot state
        self.is_bot_active = False
        self.bot_settings = {}
        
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
        except Exception as e:
            logger.error(f"Error saving config: {e}")
    
    def show_notification(self, title, message):
        """Show Windows notification"""
        logger.info(f"[NOTIFICATION] {title}: {message}")
        if self.toaster:
            try:
                self.toaster.show_toast(title, message, duration=3, threaded=True)
            except:
                pass
    
    def create_tray_icon(self):
        """Create system tray icon"""
        try:
            from PIL import Image
            import pystray
            
            def create_icon_image(connected):
                """Create colored icon based on connection status"""
                color = (0, 200, 0) if connected else (200, 0, 0)
                img = Image.new('RGB', (64, 64), color)
                return img
            
            def on_start(icon, item):
                if not self.is_running:
                    threading.Thread(target=self.run_bridge, daemon=True).start()
            
            def on_stop(icon, item):
                self.stop_bridge()
            
            def on_configure(icon, item):
                self.show_config_dialog()
            
            def on_view_logs(icon, item):
                if sys.platform == 'win32':
                    os.startfile(str(LOG_FILE))
            
            def on_exit(icon, item):
                self.stop_bridge()
                icon.stop()
                sys.exit(0)
            
            def get_status():
                if self.is_connected_mt5 and self.is_connected_server:
                    return "✓ Connected"
                elif self.is_connected_mt5:
                    return "⚠ MT5 OK, Server Disconnected"
                elif self.is_connected_server:
                    return "⚠ Server OK, MT5 Disconnected"
                else:
                    return "✗ Disconnected"
            
            menu = pystray.Menu(
                pystray.MenuItem(lambda text: f"Status: {get_status()}", None, enabled=False),
                pystray.MenuItem("─" * 25, None, enabled=False),
                pystray.MenuItem("Start Connection", on_start),
                pystray.MenuItem("Stop Connection", on_stop),
                pystray.MenuItem("─" * 25, None, enabled=False),
                pystray.MenuItem("Configure...", on_configure),
                pystray.MenuItem("View Logs", on_view_logs),
                pystray.MenuItem("─" * 25, None, enabled=False),
                pystray.MenuItem("Exit", on_exit)
            )
            
            self.icon = pystray.Icon(
                'XAU Bot Bridge',
                create_icon_image(False),
                'XAU Bot MT5 Bridge',
                menu
            )
            
            return self.icon
            
        except ImportError as e:
            logger.error(f"Could not create tray icon: {e}")
            return None
    
    def update_tray_icon(self):
        """Update tray icon based on connection status"""
        if self.icon:
            try:
                from PIL import Image
                connected = self.is_connected_mt5 and self.is_connected_server
                color = (0, 200, 0) if connected else (200, 0, 0)
                self.icon.icon = Image.new('RGB', (64, 64), color)
            except:
                pass
    
    def show_config_dialog(self):
        """Show configuration dialog"""
        try:
            import tkinter as tk
            from tkinter import ttk, messagebox
            
            root = tk.Tk()
            root.title('XAU Bot Bridge - Configuration')
            root.geometry('550x500')
            root.resizable(False, False)
            
            # Center window
            root.eval('tk::PlaceWindow . center')
            
            # Header
            header = ttk.Label(root, text='XAU Bot MT5 Bridge', font=('Segoe UI', 18, 'bold'))
            header.pack(pady=15)
            
            # Status indicator
            status_frame = ttk.Frame(root)
            status_frame.pack(fill='x', padx=20)
            
            status_text = "✓ Connected" if (self.is_connected_mt5 and self.is_connected_server) else "✗ Disconnected"
            status_color = 'green' if (self.is_connected_mt5 and self.is_connected_server) else 'red'
            status_label = ttk.Label(status_frame, text=f"Status: {status_text}", 
                                    foreground=status_color, font=('Segoe UI', 11, 'bold'))
            status_label.pack()
            
            # Form frame
            frame = ttk.Frame(root, padding=20)
            frame.pack(fill='both', expand=True)
            
            # Server Connection
            ttk.Label(frame, text='── Server Connection ──', font=('Segoe UI', 10, 'bold')).grid(
                row=0, column=0, columnspan=2, pady=(0, 10))
            
            ttk.Label(frame, text='Terminal ID:').grid(row=1, column=0, sticky='w', pady=3)
            terminal_id_var = tk.StringVar(value=self.config.get('terminal_id', ''))
            ttk.Entry(frame, textvariable=terminal_id_var, width=45).grid(row=1, column=1, pady=3)
            
            ttk.Label(frame, text='Bridge Token:').grid(row=2, column=0, sticky='w', pady=3)
            bridge_token_var = tk.StringVar(value=self.config.get('bridge_token', ''))
            ttk.Entry(frame, textvariable=bridge_token_var, width=45, show='*').grid(row=2, column=1, pady=3)
            
            # MT5 Connection
            ttk.Label(frame, text='── MT5 Credentials ──', font=('Segoe UI', 10, 'bold')).grid(
                row=3, column=0, columnspan=2, pady=(15, 10))
            
            ttk.Label(frame, text='MT5 Login:').grid(row=4, column=0, sticky='w', pady=3)
            mt5_login_var = tk.StringVar(value=str(self.config.get('mt5_login', '')))
            ttk.Entry(frame, textvariable=mt5_login_var, width=45).grid(row=4, column=1, pady=3)
            
            ttk.Label(frame, text='MT5 Password:').grid(row=5, column=0, sticky='w', pady=3)
            mt5_password_var = tk.StringVar(value=self.config.get('mt5_password', ''))
            ttk.Entry(frame, textvariable=mt5_password_var, width=45, show='*').grid(row=5, column=1, pady=3)
            
            ttk.Label(frame, text='MT5 Server:').grid(row=6, column=0, sticky='w', pady=3)
            mt5_server_var = tk.StringVar(value=self.config.get('mt5_server', ''))
            ttk.Entry(frame, textvariable=mt5_server_var, width=45).grid(row=6, column=1, pady=3)
            
            # Test status
            test_status_var = tk.StringVar(value='')
            test_label = ttk.Label(frame, textvariable=test_status_var, wraplength=400)
            test_label.grid(row=7, column=0, columnspan=2, pady=10)
            
            def test_mt5():
                test_status_var.set('Testing MT5 connection...')
                root.update()
                
                if not self.mt5:
                    test_status_var.set('✗ MetaTrader5 module not installed')
                    test_label.configure(foreground='red')
                    return
                
                try:
                    result = self.mt5.initialize(
                        login=int(mt5_login_var.get()),
                        password=mt5_password_var.get(),
                        server=mt5_server_var.get()
                    )
                    
                    if result:
                        info = self.mt5.account_info()
                        self.mt5.shutdown()
                        test_status_var.set(f'✓ MT5 Connected! Balance: ${info.balance:.2f}')
                        test_label.configure(foreground='green')
                    else:
                        error = self.mt5.last_error()
                        test_status_var.set(f'✗ MT5 Failed: {error}')
                        test_label.configure(foreground='red')
                except Exception as e:
                    test_status_var.set(f'✗ Error: {str(e)}')
                    test_label.configure(foreground='red')
            
            def save_and_close():
                self.config['terminal_id'] = terminal_id_var.get().strip()
                self.config['bridge_token'] = bridge_token_var.get().strip()
                self.config['mt5_login'] = int(mt5_login_var.get()) if mt5_login_var.get() else 0
                self.config['mt5_password'] = mt5_password_var.get()
                self.config['mt5_server'] = mt5_server_var.get()
                self.config['first_run'] = False
                self.save_config()
                messagebox.showinfo('Saved', 'Configuration saved! Bridge will auto-connect.')
                root.destroy()
            
            def save_and_connect():
                save_and_close()
                if not self.is_running:
                    threading.Thread(target=self.run_bridge, daemon=True).start()
            
            # Buttons
            btn_frame = ttk.Frame(frame)
            btn_frame.grid(row=8, column=0, columnspan=2, pady=15)
            
            ttk.Button(btn_frame, text='Test MT5', command=test_mt5, width=15).pack(side='left', padx=5)
            ttk.Button(btn_frame, text='Save', command=save_and_close, width=15).pack(side='left', padx=5)
            ttk.Button(btn_frame, text='Save & Connect', command=save_and_connect, width=15).pack(side='left', padx=5)
            
            root.mainloop()
            
        except Exception as e:
            logger.error(f"Config dialog error: {e}")
    
    async def connect_mt5(self):
        """Connect to MetaTrader 5"""
        if not self.mt5:
            logger.error("MT5 module not available")
            return False
        
        logger.info("Connecting to MetaTrader 5...")
        
        try:
            result = self.mt5.initialize(
                login=self.config['mt5_login'],
                password=self.config['mt5_password'],
                server=self.config['mt5_server']
            )
            
            if result:
                info = self.mt5.account_info()
                logger.info(f"MT5 Connected: Account {info.login}, Balance: ${info.balance:.2f}")
                self.is_connected_mt5 = True
                self.update_tray_icon()
                self.show_notification('XAU Bot', f'MT5 Connected - Balance: ${info.balance:.2f}')
                return True
            else:
                error = self.mt5.last_error()
                logger.error(f"MT5 connection failed: {error}")
                self.is_connected_mt5 = False
                return False
                
        except Exception as e:
            logger.error(f"MT5 connection error: {e}")
            self.is_connected_mt5 = False
            return False
    
    async def connect_server(self):
        """Connect to XAU Bot server via WebSocket"""
        import websockets
        
        if not self.config.get('terminal_id') or not self.config.get('bridge_token'):
            logger.error("Terminal ID or Bridge Token not configured")
            return False
        
        url = f"{self.config['server_url']}/{self.config['terminal_id']}?token={self.config['bridge_token']}"
        logger.info(f"Connecting to server: {self.config['server_url']}")
        
        try:
            self.ws = await asyncio.wait_for(
                websockets.connect(url, ping_interval=None),
                timeout=10
            )
            self.is_connected_server = True
            self.reconnect_attempts = 0
            self.last_heartbeat_response = datetime.utcnow()
            self.update_tray_icon()
            logger.info("Server connected successfully!")
            self.show_notification('XAU Bot', 'Server Connected - Ready to trade!')
            return True
            
        except asyncio.TimeoutError:
            logger.error("Server connection timed out")
            self.is_connected_server = False
            return False
        except Exception as e:
            logger.error(f"Server connection failed: {e}")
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
                            self.is_connected_server = False
                            self.update_tray_icon()
                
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
                
                # Candle data (every 10 seconds to reduce load)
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
            except websockets.exceptions.ConnectionClosed:
                logger.warning("WebSocket connection closed")
                self.is_connected_server = False
                self.update_tray_icon()
                await asyncio.sleep(2)
            except Exception as e:
                logger.error(f"Message loop error: {e}")
                await asyncio.sleep(1)
    
    async def handle_message(self, message: dict):
        """Handle incoming server messages"""
        msg_type = message.get("type")
        
        if msg_type == "connected":
            logger.info("Server acknowledged connection")
            
        elif msg_type == "heartbeat_ack":
            self.last_heartbeat_response = datetime.utcnow()
            
        elif msg_type == "bot_control":
            action = message.get("action")
            if action == "start":
                self.is_bot_active = True
                self.bot_settings = message.get("settings", {})
                logger.info("Trading bot STARTED")
                self.show_notification('XAU Bot', '🚀 Auto-trading STARTED!')
            elif action == "stop":
                self.is_bot_active = False
                logger.info("Trading bot STOPPED")
                self.show_notification('XAU Bot', '⏹ Auto-trading stopped')
                
        elif msg_type == "error":
            error_msg = message.get("message", "Unknown error")
            logger.error(f"Server error: {error_msg}")
            self.show_notification('XAU Bot Error', error_msg)
    
    async def reconnect_loop(self):
        """Handle reconnection when disconnected"""
        while self.is_running:
            try:
                if not self.is_connected_server and self.reconnect_attempts < self.max_reconnect_attempts:
                    self.reconnect_attempts += 1
                    logger.info(f"Reconnection attempt {self.reconnect_attempts}/{self.max_reconnect_attempts}")
                    
                    if await self.connect_server():
                        self.reconnect_attempts = 0
                    else:
                        wait_time = min(30, 5 * self.reconnect_attempts)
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
        
        self.is_running = True
        
        # Connect to MT5
        if not await self.connect_mt5():
            self.show_notification('XAU Bot', 'Failed to connect to MT5')
            # Continue anyway - server connection can work without MT5
        
        # Connect to server
        if not await self.connect_server():
            self.show_notification('XAU Bot', 'Failed to connect to server - will retry')
        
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
        self.update_tray_icon()
    
    def stop_bridge(self):
        """Stop the bridge"""
        logger.info("Stopping bridge...")
        self.is_running = False
        self.show_notification('XAU Bot', 'Bridge stopped')
    
    def run(self):
        """Main entry point"""
        logger.info("XAU Bot MT5 Bridge initializing...")
        
        # Show config dialog if first run or credentials missing
        if self.config.get('first_run') or not self.config.get('terminal_id'):
            self.show_config_dialog()
        
        # Create tray icon
        icon = self.create_tray_icon()
        
        # Auto-connect if configured
        if self.config.get('terminal_id') and self.config.get('bridge_token'):
            logger.info("Auto-connecting...")
            threading.Thread(target=self.run_bridge, daemon=True).start()
        
        # Run tray icon (blocks)
        if icon:
            icon.run()
        else:
            # No tray - run in console mode
            logger.info("Running in console mode (no system tray)")
            self.run_bridge()


def main():
    """Main function"""
    bridge = MT5Bridge()
    bridge.run()


if __name__ == "__main__":
    main()
