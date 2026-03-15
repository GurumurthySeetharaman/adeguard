"""
ADEGuard - Main Application
AI-powered Adverse Drug Event Detection System
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.routers import analyze, statistics, clusters, explain, batch, evaluate
from app.models import ner_model


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    logger.info("Starting ADEGuard API...")
    
    # Load NER model on startup
    logger.info("Loading NER model (SciSpacy/spaCy)...")
    ner_model.load()
    logger.info(f"NER model loaded: {ner_model.get_model_info()}")
    
    logger.info("Embeddings and LIME explainer will be loaded on first use")
    logger.info("Severity classifier will load transformer on first use")
    logger.info("ADEGuard API is ready!")
    
    yield
    
    logger.info("Shutting down ADEGuard API...")


app = FastAPI(
    title="ADEGuard API",
    description="AI-powered Adverse Drug Event Detection System",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(analyze.router, prefix="/api", tags=["analysis"])
app.include_router(statistics.router, prefix="/api", tags=["statistics"])
app.include_router(clusters.router, prefix="/api", tags=["clustering"])
app.include_router(explain.router, prefix="/api", tags=["explainability"])
app.include_router(batch.router, prefix="/api", tags=["batch"])
app.include_router(evaluate.router, prefix="/api", tags=["evaluation"])


@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "healthy", "service": "ADEGuard API"}


@app.get("/health")
async def health():
    """Detailed health check."""
    from app.models import severity_classifier, embeddings_model
    
    return {
        "status": "healthy",
        "version": "1.0.0",
        "models": {
            "ner": ner_model.get_model_info(),
            "severity": severity_classifier.get_model_info(),
            "embeddings": embeddings_model.get_model_info(),
        }
    }