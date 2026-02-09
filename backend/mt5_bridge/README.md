# XAU Bot MT5 Bridge

## Quick Start (Windows)

### Option 1: Run Python Script
1. Install Python 3.10+ from python.org
2. Open Command Prompt in this folder
3. Run: `pip install -r requirements.txt`
4. Run: `python mt5_bridge_app.py`

### Option 2: Build Standalone .exe
1. Install Python 3.10+ from python.org
2. Double-click `build_exe.bat`
3. Find the .exe in the `dist` folder
4. Double-click `XAUBot_Bridge.exe` to run

## Configuration

The bridge is pre-configured with your MT5 credentials:
- **Login**: 261865470
- **Password**: Mohyuddin@1107  
- **Server**: Exness-MT5Trial16

You need to enter:
- **Terminal ID**: From the XAU Bot website
- **Bridge Token**: From the XAU Bot website

## Features

- ✅ Double-click to launch GUI immediately
- ✅ Auto-connect with saved credentials
- ✅ Heartbeat every 5 seconds
- ✅ Auto-reconnect on disconnection
- ✅ Real-time status display
- ✅ Activity log

## Troubleshooting

1. **MT5 not connecting**: Make sure MT5 is installed and credentials are correct
2. **Server not connecting**: Check Terminal ID and Bridge Token from the website
3. **"Already connected" error**: The terminal is connected elsewhere. Disconnect first.

## Files

- `mt5_bridge_app.py` - Main bridge application
- `config.json` - Configuration file (auto-created)
- `requirements.txt` - Python dependencies
- `build_exe.bat` - Script to build standalone .exe
