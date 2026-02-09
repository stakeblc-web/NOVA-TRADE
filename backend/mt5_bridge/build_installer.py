"""
XAU Bot MT5 Bridge - Windows Installer Builder
==============================================
Creates a standalone .exe installer for the MT5 Bridge application.

Usage:
    python build_installer.py

This script:
1. Builds the Python application into a standalone .exe using PyInstaller
2. Creates a Windows installer using Inno Setup (if available)
3. Packages all necessary files

Prerequisites:
- Python 3.10+
- PyInstaller: pip install pyinstaller
- Inno Setup (optional, for installer): https://jrsoftware.org/isdl.php
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path

# Build configuration
APP_NAME = "XAUBot_MT5_Bridge"
APP_VERSION = "1.0.0"
APP_AUTHOR = "XAU Bot"
APP_DESCRIPTION = "MT5 Bridge for XAU Bot Auto-Trading System"

# Paths
SCRIPT_DIR = Path(__file__).parent
BUILD_DIR = SCRIPT_DIR / "build"
DIST_DIR = SCRIPT_DIR / "dist"
ICON_PATH = SCRIPT_DIR / "icon.ico"

# PyInstaller spec content
SPEC_CONTENT = f'''
# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ['mt5_bridge_app.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('config.json', '.'),
        ('trading_engine.py', '.'),
    ],
    hiddenimports=[
        'MetaTrader5',
        'websockets',
        'PIL',
        'PIL.Image',
        'pystray',
        'win10toast',
        'tkinter',
        'tkinter.ttk',
    ],
    hookspath=[],
    hooksconfig={{}},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='{APP_NAME}',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='icon.ico' if Path('icon.ico').exists() else None,
)
'''

# Inno Setup script content
INNO_SETUP_CONTENT = f'''
; XAU Bot MT5 Bridge Installer Script
; Created with Inno Setup

#define MyAppName "{APP_NAME}"
#define MyAppVersion "{APP_VERSION}"
#define MyAppPublisher "{APP_AUTHOR}"
#define MyAppExeName "{APP_NAME}.exe"

[Setup]
AppId={{{{8A3B9C5D-4E2F-1A0B-9C8D-7E6F5A4B3C2D}}}}
AppName={{#MyAppName}}
AppVersion={{#MyAppVersion}}
AppPublisher={{#MyAppPublisher}}
DefaultDirName={{autopf}}\\{{#MyAppName}}
DefaultGroupName={{#MyAppName}}
DisableProgramGroupPage=yes
OutputDir=installer
OutputBaseFilename={APP_NAME}_Setup_v{APP_VERSION}
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{{cm:CreateDesktopIcon}}"; GroupDescription: "{{cm:AdditionalIcons}}"; Flags: unchecked
Name: "quicklaunchicon"; Description: "{{cm:CreateQuickLaunchIcon}}"; GroupDescription: "{{cm:AdditionalIcons}}"; Flags: unchecked; OnlyBelowVersion: 6.1; Check: not IsAdminInstallMode
Name: "startupicon"; Description: "Start automatically with Windows"; GroupDescription: "{{cm:AdditionalIcons}}"; Flags: unchecked

[Files]
Source: "dist\\{{#MyAppExeName}}"; DestDir: "{{app}}"; Flags: ignoreversion
Source: "config.json"; DestDir: "{{app}}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{{app}}"; Flags: ignoreversion

[Icons]
Name: "{{autoprograms}}\\{{#MyAppName}}"; Filename: "{{app}}\\{{#MyAppExeName}}"
Name: "{{autodesktop}}\\{{#MyAppName}}"; Filename: "{{app}}\\{{#MyAppExeName}}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\\Microsoft\\Windows\\CurrentVersion\\Run"; ValueType: string; ValueName: "{{#MyAppName}}"; ValueData: "{{app}}\\{{#MyAppExeName}}"; Flags: uninsdeletevalue; Tasks: startupicon

[Run]
Filename: "{{app}}\\{{#MyAppExeName}}"; Description: "{{cm:LaunchProgram,{{#StringChange(MyAppName, '&', '&&')}}}}"; Flags: nowait postinstall skipifsilent
'''


def create_icon():
    """Create a simple icon if not exists"""
    if ICON_PATH.exists():
        return
    
    try:
        from PIL import Image
        
        # Create a simple gold-colored icon
        img = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
        
        # Draw a gold circle
        from PIL import ImageDraw
        draw = ImageDraw.Draw(img)
        
        # Gold gradient background
        for i in range(256):
            for j in range(256):
                dist = ((i - 128)**2 + (j - 128)**2) ** 0.5
                if dist < 120:
                    # Gold color with slight gradient
                    r = min(255, int(255 - dist * 0.3))
                    g = min(215, int(215 - dist * 0.3))
                    b = 0
                    img.putpixel((i, j), (r, g, b, 255))
        
        # Add "XB" text
        try:
            from PIL import ImageFont
            font = ImageFont.truetype("arial.ttf", 80)
        except:
            font = ImageFont.load_default()
        
        draw.text((78, 75), "XB", fill=(50, 30, 0), font=font)
        
        # Save as ICO
        img.save(ICON_PATH, format='ICO', sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)])
        print(f"Created icon: {ICON_PATH}")
        
    except Exception as e:
        print(f"Could not create icon: {e}")


def build_exe():
    """Build the executable using PyInstaller"""
    print("=" * 50)
    print("Building XAU Bot MT5 Bridge...")
    print("=" * 50)
    
    # Create icon
    create_icon()
    
    # Write spec file
    spec_file = SCRIPT_DIR / f"{APP_NAME}.spec"
    with open(spec_file, 'w') as f:
        f.write(SPEC_CONTENT)
    print(f"Created spec file: {spec_file}")
    
    # Run PyInstaller
    print("\nRunning PyInstaller...")
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--clean",
        "--noconfirm",
        str(spec_file)
    ]
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(result.stdout)
        print("\n✓ Executable built successfully!")
        print(f"  Location: {DIST_DIR / f'{APP_NAME}.exe'}")
    except subprocess.CalledProcessError as e:
        print(f"✗ Build failed: {e}")
        print(e.stderr)
        return False
    
    return True


def build_installer():
    """Build the Windows installer using Inno Setup"""
    print("\n" + "=" * 50)
    print("Building Windows Installer...")
    print("=" * 50)
    
    # Write Inno Setup script
    iss_file = SCRIPT_DIR / f"{APP_NAME}.iss"
    with open(iss_file, 'w') as f:
        f.write(INNO_SETUP_CONTENT)
    print(f"Created Inno Setup script: {iss_file}")
    
    # Check for Inno Setup
    inno_paths = [
        r"C:\\Program Files (x86)\\Inno Setup 6\\ISCC.exe",
        r"C:\\Program Files\\Inno Setup 6\\ISCC.exe",
        r"C:\\Program Files (x86)\\Inno Setup 5\\ISCC.exe",
    ]
    
    iscc_path = None
    for path in inno_paths:
        if Path(path).exists():
            iscc_path = path
            break
    
    if not iscc_path:
        print("\n⚠ Inno Setup not found. Skipping installer creation.")
        print("  Download from: https://jrsoftware.org/isdl.php")
        print(f"\n  Standalone EXE is available at: {DIST_DIR / f'{APP_NAME}.exe'}")
        return True
    
    # Create installer output directory
    installer_dir = SCRIPT_DIR / "installer"
    installer_dir.mkdir(exist_ok=True)
    
    # Run Inno Setup
    print(f"\nRunning Inno Setup: {iscc_path}")
    cmd = [iscc_path, str(iss_file)]
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(result.stdout)
        print("\n✓ Installer built successfully!")
        print(f"  Location: {installer_dir / f'{APP_NAME}_Setup_v{APP_VERSION}.exe'}")
    except subprocess.CalledProcessError as e:
        print(f"✗ Installer build failed: {e}")
        print(e.stderr)
        return False
    
    return True


def main():
    """Main build process"""
    print("╔" + "═" * 48 + "╗")
    print("║" + "  XAU Bot MT5 Bridge - Build Script".center(48) + "║")
    print("║" + f"  Version {APP_VERSION}".center(48) + "║")
    print("╚" + "═" * 48 + "╝")
    
    # Check Python version
    if sys.version_info < (3, 10):
        print("⚠ Warning: Python 3.10+ recommended")
    
    # Check for required packages
    try:
        import PyInstaller
        print(f"✓ PyInstaller {PyInstaller.__version__} found")
    except ImportError:
        print("✗ PyInstaller not installed. Installing...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"])
    
    # Build steps
    success = build_exe()
    
    if success:
        build_installer()
    
    print("\n" + "=" * 50)
    print("Build process complete!")
    print("=" * 50)
    
    # Summary
    exe_path = DIST_DIR / f"{APP_NAME}.exe"
    if exe_path.exists():
        print(f"\n📦 Standalone EXE: {exe_path}")
        print(f"   Size: {exe_path.stat().st_size / (1024*1024):.1f} MB")
    
    installer_path = SCRIPT_DIR / "installer" / f"{APP_NAME}_Setup_v{APP_VERSION}.exe"
    if installer_path.exists():
        print(f"\n📦 Installer: {installer_path}")
        print(f"   Size: {installer_path.stat().st_size / (1024*1024):.1f} MB")


if __name__ == "__main__":
    main()
