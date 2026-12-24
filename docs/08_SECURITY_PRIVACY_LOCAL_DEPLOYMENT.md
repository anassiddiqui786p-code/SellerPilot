# 08. SECURITY, PRIVACY AND LOCAL DEPLOYMENT ARCHITECTURE
**Document:** `SP-DOC-08`  
**Phase:** Phase 0 (Research & Architecture)  
**Security Model:** Private Single-Owner Local Sandbox  

---

## 1. LOCALHOST NETWORK ISOLATION

To prevent unauthorized local network discovery or Wi-Fi interception:
1. **Strict 127.0.0.1 Binding:** Uvicorn and Vite servers bind exclusively to `127.0.0.1`. Binding to `0.0.0.0` is prohibited by default.
2. **CORS Restrictions:** FastAPI CORS middleware permits requests strictly from `http://localhost:5173` and `http://127.0.0.1:5173`.
3. **No External Analytics Telemetry:** The application makes zero outbound telemetry calls, tracking pings, or marketing analytics. External network access occurs strictly when contacting user-configured AI APIs (Google Gemini / OpenAI) or fetching public listing metadata requested by the user.

---

## 2. CREDENTIAL MANAGEMENT

1. **Local `.env` Storage:** All sensitive API keys (e.g., `GEMINI_API_KEY`) reside in a local `.env` file within the application root directory.
2. **Exclusion from Version Control:** `.gitignore` permanently excludes `.env`, `*.db`, `*.sqlite`, `data/images/`, and `data/backups/`.
3. **Log Sanitization:** A custom logging filter strips any occurrence of authorization headers, tokens, or API keys from backend console logs and disk logs.

---

## 3. SECURE FILE UPLOAD & STORAGE

```
[ Upload Request (Multipart) ]
              |
              v
[ Step 1: File Size Check ] ---> (If > 15MB: Reject HTTP 413)
              |
              v
[ Step 2: Magic Byte Header Check ] ---> (Verify bytes match PNG/JPEG/WEBP; Reject scripts)
              |
              v
[ Step 3: Filename Sanitization ] ---> (Discard client filename; Generate uuid4.ext)
              |
              v
[ Step 4: Path Traversal Elimination ] ---> (Resolve absolute path strictly inside `data/images/`)
              |
              v
[ Write to Disk & Generate Thumbnail ]
```

### Path Traversal Defense Code Blueprint
```python
import os
import uuid
from pathlib import Path
from fastapi import HTTPException, UploadFile

ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
UPLOAD_DIR = Path("data/images").resolve()

def save_uploaded_image(file: UploadFile, image_bytes: bytes) -> Path:
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(status_code=400, detail="Invalid image format. Allowed: JPEG, PNG, WEBP.")
    
    # Verify header magic bytes
    if not (image_bytes.startswith(b"\xff\xd8\xff") or  # JPEG
            image_bytes.startswith(b"\x89PNG\r\n\x1a\n") or  # PNG
            image_bytes.startswith(b"RIFF")):  # WEBP
        raise HTTPException(status_code=400, detail="Corrupt or disguised file header.")
        
    ext = file.filename.split(".")[-1].lower() if file.filename else "jpg"
    safe_filename = f"{uuid.uuid4().hex}.{ext}"
    target_path = (UPLOAD_DIR / safe_filename).resolve()
    
    # Enforce path containment
    if not str(target_path).startswith(str(UPLOAD_DIR)):
        raise HTTPException(status_code=403, detail="Illegal directory traversal attempt.")
        
    with open(target_path, "wb") as f:
        f.write(image_bytes)
        
    return target_path
```

---

## 4. DATABASE BACKUP AND RECOVERY

1. **Automated Snapshot on Startup:** Every time SellerPilot boots, an automated snapshot of `sellerpilot.db` is archived to `data/backups/sellerpilot_YYYYMMDD_HHMMSS.db`.
2. **Vacuum & Prune Routine:** Backups older than 30 days are automatically pruned, keeping storage usage under control.
3. **Emergency Restore CLI:** A lightweight CLI utility `python -m backend.tools.restore <backup_file>` allows restoring previous database states with zero data loss.

---

## 5. SINGLE-CLICK STARTUP AND SHUTDOWN

A PowerShell launcher (`start-sellerpilot.ps1`) coordinates the full local stack:
```powershell
# start-sellerpilot.ps1
Write-Host "Starting SellerPilot AI Local Stack..." -ForegroundColor Cyan

# 1. Activate Python virtual environment and run migrations
& .\.venv\Scripts\Activate.ps1
python -m alembic upgrade head

# 2. Launch FastAPI Backend in background
$backend = Start-Process python -ArgumentList "-m uvicorn backend.main:app --host 127.0.0.1 --port 8000" -PassThru

# 3. Launch Vite Frontend
Set-Location frontend
$frontend = Start-Process npm -ArgumentList "run dev" -PassThru

Write-Host "SellerPilot AI is running at http://localhost:5173" -ForegroundColor Green
Write-Host "Press Ctrl+C to terminate all services."

# Register graceful process cleanup
Register-EngineEvent PowerShell.Exiting -Action {
    Stop-Process -Id $backend.Id -Force
    Stop-Process -Id $frontend.Id -Force
}
```
