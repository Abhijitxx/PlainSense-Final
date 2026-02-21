"""
Hybrid Legal Document Simplification & Risk Highlighting System
Main FastAPI Application Entry Point
"""

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from routers import document_router, simplification_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('app.log')
    ]
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup and shutdown events."""
    logger.info("Starting Legal Document Simplification System...")
    yield
    logger.info("Shutting down Legal Document Simplification System...")


# Create FastAPI application
app = FastAPI(
    title="Hybrid Legal Document Simplification & Risk Highlighting System",
    description="AI-powered legal document simplification with risk analysis",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(document_router.router, prefix="/api/document", tags=["Document Processing"])
app.include_router(simplification_router.router, prefix="/api/simplify", tags=["Simplification"])


@app.get("/")
async def root():
    """Root endpoint returning API information."""
    return {
        "message": "Hybrid Legal Document Simplification & Risk Highlighting System",
        "version": "1.0.0",
        "endpoints": {
            "upload": "/api/document/upload",
            "simplify": "/api/simplify/process",
            "health": "/health"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "legal-doc-simplifier"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
