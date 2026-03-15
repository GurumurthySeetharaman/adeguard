"""
ADEGuard - Pydantic Schemas
Request and Response models for API endpoints
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum


# ========================================
# Enums
# ========================================

class SeverityLevel(str, Enum):
    """Severity classification levels."""
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"
    UNKNOWN = "unknown"


class AgeGroup(str, Enum):
    """Patient age group categories."""
    INFANT = "infant"          # 0-2 years
    CHILD = "child"            # 3-12 years
    ADOLESCENT = "adolescent"  # 13-17 years
    ADULT = "adult"            # 18-64 years
    ELDERLY = "elderly"        # 65+ years
    UNKNOWN = "unknown"


class EntityType(str, Enum):
    """Named entity types."""
    ADE = "ADE"
    DRUG = "DRUG"
    MODIFIER = "MODIFIER"
    ANATOMY = "ANATOMY"


# ========================================
# Entity Models
# ========================================

class Entity(BaseModel):
    """Extracted named entity."""
    text: str = Field(..., description="Entity text span")
    label: EntityType = Field(..., description="Entity type")
    start: int = Field(..., description="Start character position")
    end: int = Field(..., description="End character position")
    confidence: float = Field(default=1.0, description="Confidence score")


class ModifierInfo(BaseModel):
    """Modifier information for ADE."""
    intensity: Optional[str] = Field(None, description="Intensity modifier (mild, moderate, severe)")
    duration: Optional[str] = Field(None, description="Duration modifier (acute, chronic)")
    frequency: Optional[str] = Field(None, description="Frequency modifier (occasional, frequent)")


# ========================================
# Analysis Request/Response
# ========================================

class AnalyzeRequest(BaseModel):
    """Request model for text analysis."""
    text: str = Field(..., description="Free-text symptom description to analyze", min_length=1)
    patient_age: Optional[float] = Field(None, description="Patient age in years", ge=0, le=120)
    include_explanation: bool = Field(default=False, description="Include LIME explanation")

    class Config:
        json_schema_extra = {
            "example": {
                "text": "Patient experienced severe headache and mild nausea after receiving COVID-19 vaccine",
                "patient_age": 45,
                "include_explanation": False
            }
        }


class AnalyzeResponse(BaseModel):
    """Response model for text analysis."""
    original_text: str = Field(..., description="Original input text")
    entities: List[Entity] = Field(default=[], description="Extracted entities")
    severity: SeverityLevel = Field(..., description="Overall severity classification")
    severity_confidence: float = Field(..., description="Severity prediction confidence")
    age_group: AgeGroup = Field(..., description="Patient age group")
    modifiers: ModifierInfo = Field(default_factory=ModifierInfo, description="Extracted modifiers")
    summary: str = Field(..., description="Analysis summary")
    processing_time_ms: float = Field(..., description="Processing time in milliseconds")


# ========================================
# Batch Analysis
# ========================================

class BatchAnalyzeRequest(BaseModel):
    """Request model for batch analysis."""
    texts: List[str] = Field(..., description="List of texts to analyze", min_items=1, max_items=100)
    patient_ages: Optional[List[Optional[float]]] = Field(None, description="Corresponding patient ages")


class BatchAnalyzeResponse(BaseModel):
    """Response model for batch analysis."""
    results: List[AnalyzeResponse] = Field(..., description="Analysis results")
    total_processed: int = Field(..., description="Total texts processed")
    total_time_ms: float = Field(..., description="Total processing time")


# ========================================
# Clustering
# ========================================

class ClusterPoint(BaseModel):
    """Single point in cluster visualization."""
    id: str = Field(..., description="Record identifier")
    x: float = Field(..., description="X coordinate (dimensionality reduced)")
    y: float = Field(..., description="Y coordinate (dimensionality reduced)")
    cluster_id: int = Field(..., description="Cluster assignment (-1 for noise)")
    text: str = Field(..., description="Original text snippet")
    severity: SeverityLevel = Field(..., description="Severity level")
    age_group: AgeGroup = Field(..., description="Age group")


class ClusterInfo(BaseModel):
    """Cluster metadata."""
    cluster_id: int = Field(..., description="Cluster identifier")
    size: int = Field(..., description="Number of points in cluster")
    top_terms: List[str] = Field(..., description="Most common terms in cluster")
    severity_distribution: Dict[str, int] = Field(..., description="Severity breakdown")
    age_distribution: Dict[str, int] = Field(..., description="Age group breakdown")


class ClusterResponse(BaseModel):
    """Response model for clustering endpoint."""
    points: List[ClusterPoint] = Field(..., description="All data points")
    clusters: List[ClusterInfo] = Field(..., description="Cluster metadata")
    total_points: int = Field(..., description="Total number of points")
    num_clusters: int = Field(..., description="Number of clusters (excluding noise)")


# ========================================
# Statistics
# ========================================

class SeverityStats(BaseModel):
    """Severity distribution statistics."""
    mild: int = 0
    moderate: int = 0
    severe: int = 0
    unknown: int = 0


class AgeGroupStats(BaseModel):
    """Age group distribution statistics."""
    infant: int = 0
    child: int = 0
    adolescent: int = 0
    adult: int = 0
    elderly: int = 0
    unknown: int = 0


class TopADE(BaseModel):
    """Top adverse drug event."""
    name: str = Field(..., description="ADE name")
    count: int = Field(..., description="Occurrence count")
    percentage: float = Field(..., description="Percentage of total")


class StatisticsResponse(BaseModel):
    """Response model for statistics endpoint."""
    total_records: int = Field(..., description="Total records analyzed")
    severity_distribution: SeverityStats = Field(..., description="Severity breakdown")
    age_distribution: AgeGroupStats = Field(..., description="Age group breakdown")
    top_ades: List[TopADE] = Field(..., description="Most common ADEs")
    top_drugs: List[TopADE] = Field(..., description="Most common drugs")
    last_updated: str = Field(..., description="Last update timestamp")


# ========================================
# Explainability
# ========================================

class FeatureImportance(BaseModel):
    """Single feature importance."""
    feature: str = Field(..., description="Feature/word")
    importance: float = Field(..., description="Importance score")
    direction: str = Field(..., description="positive or negative contribution")


class ExplainRequest(BaseModel):
    """Request model for explanation."""
    text: str = Field(..., description="Text to explain")
    prediction_type: str = Field(default="severity", description="What to explain: severity, ade, drug")


class ExplainResponse(BaseModel):
    """Response model for explanation."""
    text: str = Field(..., description="Original text")
    prediction: str = Field(..., description="Model prediction")
    confidence: float = Field(..., description="Prediction confidence")
    feature_importance: List[FeatureImportance] = Field(..., description="Feature importances")
    explanation_html: Optional[str] = Field(None, description="HTML visualization")