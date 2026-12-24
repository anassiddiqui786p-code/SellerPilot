"""
SellerPilot AI - Localhost Runner (Backend Subdirectory)
Ensures parent directory is in sys.path and launches the application on 127.0.0.1:8000
"""

import sys
from pathlib import Path
import uvicorn

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

if __name__ == "__main__":
    print("==========================================================")
    print("           SELLERPILOT AI - MEESHO SELLER SUITE           ")
    print("                  Version 1.0.2 / 2.0 (Localhost)         ")
    print("==========================================================")
    print("Server running at: http://127.0.0.1:8000")
    print("API Documentation: http://127.0.0.1:8000/docs")
    print("Press Ctrl+C to stop.")
    print("==========================================================")
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=False)
