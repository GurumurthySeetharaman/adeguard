"""
ADEGuard - Main FastAPI Application
AI-Powered Adverse Drug Event Detection System
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from loguru import logger
import sys

# Configure logging
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO"
)

# Import routers
from app.routers import analyze_router, statistics_router, clusters_router, explain_router, batch_router

# Import models for preloading
from app.models import ner_model, embeddings_model


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup and shutdown events."""
    # Startup
    logger.info("Starting ADEGuard API...")
    
    # Load NER model
    logger.info("Loading NER model (SciSpacy/spaCy)...")
    ner_model.load()
    logger.info(f"NER model loaded: {ner_model.get_model_info()}")
    
    # Embeddings and explainer will be loaded on first use (lazy loading)
    logger.info("Embeddings and LIME explainer will be loaded on first use")
    
    logger.info("ADEGuard API is ready!")
    
    yield
    
    # Shutdown
    logger.info("Shutting down ADEGuard API...")


# Initialize FastAPI app
app = FastAPI(
    title="ADEGuard API",
    description="AI-Powered Adverse Drug Event Detection System for VAERS Data Analysis",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "https://adeguard.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(analyze_router, prefix="/api", tags=["Analysis"])
app.include_router(statistics_router, prefix="/api", tags=["Statistics"])
app.include_router(clusters_router, prefix="/api", tags=["Clustering"])
app.include_router(explain_router, prefix="/api", tags=["Explainability"])
app.include_router(batch_router, prefix="/api", tags=["Batch Processing"])


@app.get("/", tags=["Health"])
async def root():
    """Root endpoint - API health check."""
    return {
        "status": "healthy",
        "message": "Welcome to ADEGuard API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Detailed health check endpoint."""
    return {
        "status": "healthy",
        "services": {
            "api": "running",
            "ner_model": ner_model.get_model_info(),
            "severity_classifier": "ready",
            "embeddings_model": embeddings_model.get_model_info()
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)