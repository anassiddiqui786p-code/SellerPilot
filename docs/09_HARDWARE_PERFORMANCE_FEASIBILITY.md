# 09. HARDWARE AND PERFORMANCE FEASIBILITY ASSESSMENT
**Document:** `SP-DOC-09`  
**Phase:** Phase 0 (Research & Architecture)  
**System Profile:** Standard Windows Desktop / Laptop  

---

## 1. HARDWARE PROFILES AND COMPATIBILITY

SellerPilot AI is engineered to run smoothly on standard consumer PC hardware commonly used by Indian e-commerce business owners.

| Hardware Tier | Specifications | Operational Capabilities | AI Provider Configuration |
|---|---|---|---|
| **Tier 1: Minimal** | 8 GB RAM, Intel Core i3 / Ryzen 3, Integrated GPU, SSD | Full CRUD, Pricing Engine, Catalogue Builder, Image Studio (WebP crop/resize), Sales Analytics. | **Google Gemini Flash API** (Cloud) strictly. Local Ollama disabled. |
| **Tier 2: Recommended** | 16 GB RAM, Intel Core i5 / Ryzen 5, Integrated GPU, SSD | Everything above + Fast background removal via `rembg` CPU + Ollama `llama3.2:3b` offline text generation. | **Dual:** Gemini Flash primary + Ollama 3B local fallback. |
| **Tier 3: Power / Enthusiast** | 16–32 GB RAM, RTX 3060+ (6GB+ VRAM) or Apple M-Series | Everything above + Real-time local vision processing via Ollama `qwen2-vl:7b` with zero cloud calls. | **Full Local Ollama** or Gemini Flash. |

---

## 2. MEMORY AND STORAGE FOOTPRINT

```
+-------------------------------------------------------------------------+
|                  PROCESS MEMORY ALLOCATION (RECOMMENDED TIER)           |
+-------------------------------------------------------------------------+
| FastAPI + Uvicorn Backend Process:             ~65 MB                   |
| Node.js / Vite Dev Server:                     ~95 MB                   |
| SQLite Database Cache (WAL mode):              ~15 MB                   |
| In-Memory Image Buffer (during PIL resize):    ~40 MB (transient)       |
| Total Application Baseline Footprint:          ~215 MB RAM              |
+-------------------------------------------------------------------------+
| Optional Local AI (Ollama with Llama 3.2 3B):  ~2,400 MB (2.4 GB) RAM   |
+-------------------------------------------------------------------------+
```

### Storage Consumption Projections
* **Application Core Code & Dependencies:** ~450 MB (Python virtual environment + node_modules).
* **Database (`sellerpilot.db`):** ~5 MB per 1,000 products with full historical snapshots.
* **Product Images (`data/images/`):** Compressed WebP format averaging 180 KB per high-resolution image $\implies$ ~180 MB per 1,000 product images.
* **Database Backups:** Daily compressed rotation capped at 250 MB total.

---

## 3. LATENCY BENCHMARKS AND TARGETS

| Operation | Target Response Time | Architecture Strategy |
|---|---|---|
| **Page Navigation & Dashboard Load** | < 150 ms | Indexed SQLite queries; lightweight React components. |
| **CRUD Product Save / Edit** | < 50 ms | Local SQLite transactional write with WAL mode. |
| **Pricing Calculation Update** | < 5 ms | Pure in-memory mathematical evaluation in Python/JS. |
| **Image Background Removal (CPU)** | 1.5 – 3.5 seconds | Asynchronous background task; progress indicator in UI. |
| **Gemini Flash AI Catalogue Generation** | 1.2 – 2.5 seconds | Streaming or async REST call with Pydantic JSON schema. |
| **Local Ollama 3B Catalogue Generation** | 3.5 – 7.0 seconds | Local quantized GGUF inference on modern multi-core CPU. |
| **Meesho Settlement CSV Import (5,000 rows)** | < 1.8 seconds | Bulk insert via SQLAlchemy Core `insert().values()`. |
