from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import catalogs, downloads, search, tiles

app = FastAPI(title=settings.app_title, version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(catalogs.router)
app.include_router(search.router)
app.include_router(downloads.router)
app.include_router(tiles.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
