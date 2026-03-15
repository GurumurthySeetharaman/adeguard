"""
ADEGuard - Explainability Router
LIME explanations for severity predictions
"""

from fastapi import APIRouter, HTTPException
from loguru import logger
from pydantic import BaseModel, Field
from typing import List, Optional

from app.models import severity_explainer

router = APIRouter()


class ExplainRequest(BaseModel):
    """Request model for explanation."""
    text: str = Field(..., description="Text to explain", min_length=1)
    num_features: int = Field(default=10, description="Number of features to show", ge=1, le=20)


class FeatureImportance(BaseModel):
    """Feature importance entry."""
    feature: str
    importance: float
    direction: str


class ExplainResponse(BaseModel):
    """Response model for explanation."""
    text: str
    prediction: str
    confidence: float
    features: List[FeatureImportance]
    processing_time_ms: Optional[float] = None
    error: Optional[str] = None


@router.post("/explain", response_model=ExplainResponse)
async def explain_prediction(request: ExplainRequest):
    """
    Generate LIME explanation for severity prediction.
    
    Shows which words contributed most to the classification.
    """
    try:
        logger.info(f"Explaining: {request.text[:50]}...")
        
        result = severity_explainer.explain(
            text=request.text,
            num_features=request.num_features
        )
        
        if "error" in result and result["error"]:
            raise HTTPException(status_code=500, detail=result["error"])
        
        return ExplainResponse(
            text=result.get("text", request.text),
            prediction=result.get("prediction", "unknown"),
            confidence=result.get("confidence", 0.0),
            features=[FeatureImportance(**f) for f in result.get("features", [])],
            processing_time_ms=result.get("processing_time_ms")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Explanation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/explain/health")
async def explain_health():
    """Check explainer status."""
    return {
        "explainer_loaded": severity_explainer.is_loaded,
        "status": "ready" if severity_explainer.is_loaded else "not loaded"
    }