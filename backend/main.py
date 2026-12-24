import shutil
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import select

from backend.config import settings
from backend.core.logging import logger
from backend.core.errors import SellerPilotException, sellerpilot_exception_handler, generic_exception_handler
from backend.database import init_db, SessionLocal, engine
from backend.models.pricing import TaxRule
from backend.api.health import router as health_router
from backend.api.products import router as products_router
from backend.api.categories import router as categories_router
from backend.api.market import router as market_router
from backend.api.pricing import router as pricing_router
from backend.api.inventory import router as inventory_router
from backend.api.catalogue import router as catalogue_router
from backend.api.studio import router as studio_router
from backend.api.sales import router as sales_router
from backend.api.advisor import router as advisor_router
from backend.api.system import router as system_router
from backend.api.operations import router as operations_router
from backend.api.byok import router as byok_router
from backend.api.marketplaces import router as marketplaces_router
from backend.api.marketing import router as marketing_router
from pathlib import Path

def seed_default_tax_rules(db: Session):
    """Seed statutory default tax rules if not present, including Income-tax Act, 2025 updates."""
    from datetime import date
    from backend.core.tax_compliance import get_it_tds_statutory_details, get_gst_tcs_statutory_details

    existing_codes = {r.tax_code for r in db.execute(select(TaxRule)).scalars().all()}
    
    rules_to_seed = []
    if "GST_TCS" not in existing_codes:
        rules_to_seed.append(TaxRule(
            tax_code="GST_TCS",
            tax_name="GST Tax Collected at Source",
            rate=0.0050,  # 0.5%
            effective_date=date(2024, 7, 10),
            official_source="CBIC Notification No. 15/2024-Central Tax (Sec 52 CGST Act)",
            is_recoverable_credit=True,
            last_verified_date=date(2026, 11, 1)
        ))
    if "IT_TDS_SEC_393_1_TAB_8V" not in existing_codes:
        rules_to_seed.append(TaxRule(
            tax_code="IT_TDS_SEC_393_1_TAB_8V",
            tax_name="Income Tax TDS Sec 393(1) Table 8(v) (Income-tax Act, 2025)",
            rate=0.0010,  # 0.1%
            effective_date=date(2026, 4, 1),
            official_source="Income-tax Act, 2025, Section 393(1), Table 8(v)",
            is_recoverable_credit=True,
            last_verified_date=date(2026, 11, 1)
        ))
    if "IT_TDS_194O" not in existing_codes:
        rules_to_seed.append(TaxRule(
            tax_code="IT_TDS_194O",
            tax_name="Income Tax TDS Sec 194-O (Income-tax Act, 1961 - Historical)",
            rate=0.0010,  # 0.1%
            effective_date=date(2024, 10, 1),
            official_source="Finance (No. 2) Act 2024 / Section 194-O",
            is_recoverable_credit=True,
            last_verified_date=date(2026, 11, 1)
        ))
    if "GST_APPAREL_5" not in existing_codes:
        rules_to_seed.append(TaxRule(
            tax_code="GST_APPAREL_5",
            tax_name="GST on Apparel <= Rs 2,500",
            rate=0.0500,  # 5%
            effective_date=date(2017, 7, 1),
            official_source="GST Council HSN 6108",
            is_recoverable_credit=False,
            last_verified_date=date(2026, 11, 1)
        ))
    if "GST_LOGISTICS_18" not in existing_codes:
        rules_to_seed.append(TaxRule(
            tax_code="GST_LOGISTICS_18",
            tax_name="GST on Courier Logistics Services",
            rate=0.1800,  # 18%
            effective_date=date(2017, 7, 1),
            official_source="GST Council HSN 9968",
            is_recoverable_credit=True,
            last_verified_date=date(2026, 11, 1)
        ))
    
    if rules_to_seed:
        db.add_all(rules_to_seed)
        db.commit()
        logger.info("Statutory tax rules seeded successfully (TCS 0.5%, TDS 0.1%, GST 5%/18%).")

def create_startup_backup():
    """Create an automated timestamped backup of sellerpilot.db on boot."""
    db_file = settings.DATA_DIR / "sellerpilot.db"
    if db_file.exists():
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        backup_path = settings.BACKUPS_DIR / f"sellerpilot_boot_{timestamp}.db"
        shutil.copy2(db_file, backup_path)
        logger.info(f"Startup database snapshot created: {backup_path.name}")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION} on {settings.HOST}:{settings.PORT}")
    init_db()
    create_startup_backup()
    
    db = SessionLocal()
    try:
        seed_default_tax_rules(db)
        from backend.models.seed_categories import seed_categories_and_attributes
        seed_categories_and_attributes(db)
    finally:
        db.close()
        
    yield
    # Shutdown
    logger.info(f"Shutting down {settings.APP_NAME}...")

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Private AI-powered business intelligence & catalogue platform for Meesho sellers.",
    lifespan=lifespan
)

# CORS Middleware (Strict Localhost binding)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception Handlers
app.add_exception_handler(SellerPilotException, sellerpilot_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

# Static file serving for local product images
app.mount("/static/images", StaticFiles(directory=str(settings.IMAGES_DIR)), name="images")

# Routers
app.include_router(health_router, prefix="/api")
app.include_router(products_router, prefix="/api")
app.include_router(categories_router, prefix="/api")
app.include_router(market_router, prefix="/api")
app.include_router(pricing_router, prefix="/api")
app.include_router(inventory_router, prefix="/api")
app.include_router(catalogue_router, prefix="/api")
app.include_router(studio_router, prefix="/api")
app.include_router(sales_router, prefix="/api")
app.include_router(advisor_router, prefix="/api")
app.include_router(system_router, prefix="/api")
app.include_router(operations_router, prefix="/api")
app.include_router(byok_router, prefix="/api")
app.include_router(marketplaces_router, prefix="/api")
app.include_router(marketing_router, prefix="/api")

# Static frontend assets if built
frontend_dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if (frontend_dist / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(frontend_dist / "assets")), name="spa_assets")

@app.get("/")
def root(request: Request):
    accept = request.headers.get("accept", "")
    if "text/html" in accept and (frontend_dist / "index.html").exists():
        return FileResponse(str(frontend_dist / "index.html"))
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "online",
        "documentation": "/docs",
        "health": "/api/health"
    }

# SPA Fallback for client-side navigation
@app.get("/{full_path:path}")
def spa_fallback(full_path: str, request: Request):
    if full_path.startswith("api") or full_path.startswith("static") or full_path.startswith("docs") or full_path.startswith("openapi.json"):
        raise HTTPException(status_code=404, detail="Not Found")
    index_file = frontend_dist / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "path": full_path,
        "status": "online"
    }

if __name__ == "__main__":
    import uvicorn
    import sys
    from pathlib import Path
    _ROOT = Path(__file__).resolve().parent.parent
    if str(_ROOT) not in sys.path:
        sys.path.insert(0, str(_ROOT))
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=False)

