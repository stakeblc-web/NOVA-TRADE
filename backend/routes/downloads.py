from fastapi import APIRouter
from fastapi.responses import FileResponse, StreamingResponse
from pathlib import Path
import os
import zipfile
import io
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/download", tags=["Downloads"])

# Path to MT5 bridge files
BRIDGE_DIR = Path(__file__).parent.parent / "mt5_bridge"

@router.get("/mt5-bridge")
async def download_mt5_bridge():
    """Download the MT5 Bridge as a ZIP file"""
    
    # Files to include in the ZIP
    files_to_include = [
        "mt5_bridge_app.py",
        "requirements.txt",
        "config.json",
        "build_exe.bat",
        "README.md"
    ]
    
    # Create ZIP in memory
    zip_buffer = io.BytesIO()
    
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for filename in files_to_include:
            file_path = BRIDGE_DIR / filename
            if file_path.exists():
                zip_file.write(file_path, filename)
                logger.info(f"Added {filename} to ZIP")
            else:
                logger.warning(f"File not found: {file_path}")
    
    zip_buffer.seek(0)
    
    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={
            "Content-Disposition": "attachment; filename=XAUBot_MT5_Bridge.zip"
        }
    )
