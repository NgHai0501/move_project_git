"""
Git Migration Tool - FastAPI Application Entry Point.
"""
import logging
from fastapi import FastAPI, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import os

from app.auth import verify_credentials
from app.routers import source, destination, migration

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s"
)

# Create FastAPI app
app = FastAPI(
    title="Git Migration Tool",
    description="Công cụ chuyển repositories từ Git source sang Git destination",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(source.router)
app.include_router(destination.router)
app.include_router(migration.router)

# Static files directory
static_dir = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/")
async def serve_index(_user: str = Depends(verify_credentials)):
    """Serve the main HTML page."""
    return FileResponse(os.path.join(static_dir, "index.html"))


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "message": "Git Migration Tool đang hoạt động"}
