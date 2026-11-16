import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api.users import router as users_router
from api.stats import router as stats_router
from api.movies import router as movies_router
from api.meetings import router as meetings_router
from api.cache import router as cache_router
from api.nominators import router as nominators_router
from api.pages import router as pages_router

FRONTEND_DIST = Path(__file__).resolve().parent / "frontend" / "dist"

app = FastAPI(title="OnlyCinephiles API")

_cors_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,"
    "http://localhost:5174,http://127.0.0.1:5174",
).split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _cors_origins if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users_router)
app.include_router(stats_router)
app.include_router(movies_router)
app.include_router(meetings_router)
app.include_router(nominators_router)
app.include_router(cache_router)
app.include_router(pages_router)


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/api")
def api_root():
    return {"message": "OnlyCinephiles API", "docs": "/docs"}


if FRONTEND_DIST.is_dir():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/")
    def spa_index():
        return FileResponse(FRONTEND_DIST / "index.html")

    @app.get("/{full_path:path}")
    def spa_fallback(full_path: str):
        candidate = FRONTEND_DIST / full_path
        if candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
else:

    @app.get("/")
    def root():
        return {"message": "OnlyCinephiles API", "docs": "/docs"}
