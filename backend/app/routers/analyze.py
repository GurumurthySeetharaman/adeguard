"""
ADEGuard - Analysis Router
Main endpoint for text analysis (NER + Severity Classification)
"""

from fastapi import APIRouter, HTTPException
from loguru import logger
import time

from app.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    BatchAnalyzeRequest,
    BatchAnalyzeResponse,
    Entity,
    ModifierInfo,
    SeverityLevel,
    AgeGroup,
)
from app.models import ner_model, severity_classifier, embeddings_model
from app.services import preprocessor

router = APIRouter()


def get_age_group(age: float = None) -> AgeGroup:
    """Convert age to age group."""
    if age is None:
        return AgeGroup.UNKNOWN
    if age < 0:
        return AgeGroup.UNKNOWN
    elif age <= 2:
        return AgeGroup.INFANT
    elif age <= 12:
        return AgeGroup.CHILD
    elif age <= 17:
        return AgeGroup.ADOLESCENT
    elif age <= 64:
        return AgeGroup.ADULT
    else:
        return AgeGroup.ELDERLY


def generate_summary(
    entities: list,
    severity: SeverityLevel,
    age_group: AgeGroup
) -> str:
    """Generate a human-readable analysis summary."""
    
    # Count entities by type
    ades = [e for e in entities if e.label.value == "ADE"]
    drugs = [e for e in entities if e.label.value == "DRUG"]
    
    # Build summary
    parts = []
    
    if ades:
        ade_names = list(set([e.text.lower() for e in ades]))[:5]
        parts.append(f"Detected {len(ades)} adverse event(s): {', '.join(ade_names)}")
    else:
        parts.append("No specific adverse events detected")
    
    if drugs:
        drug_names = list(set([e.text.lower() for e in drugs]))[:3]
        parts.append(f"Related drug(s)/vaccine(s): {', '.join(drug_names)}")
    
    parts.append(f"Severity: {severity.value.upper()}")
    
    if age_group != AgeGroup.UNKNOWN:
        parts.append(f"Patient group: {age_group.value}")
    
    return ". ".join(parts) + "."


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_text(request: AnalyzeRequest):
    """
    Analyze free-text symptom description for ADEs.
    
    - Extracts ADE and DRUG entities using NER
    - Classifies severity (mild/moderate/severe)
    - Identifies age group and modifiers
    
    Returns structured analysis with entities and severity.
    """
    start_time = time.time()
    
    try:
        text = request.text.strip()
        
        if not text:
            raise HTTPException(status_code=400, detail="Text cannot be empty")
        
        logger.info(f"Analyzing text: {text[:100]}...")
        
        # Step 1: Preprocess text
        preprocessed = preprocessor.preprocess(text)
        
        # Step 2: Extract entities using NER
        entities = ner_model.extract_entities(preprocessed["processed"])
        
        # Step 3: Classify severity
        severity, severity_confidence = severity_classifier.classify_text(text)
        
        # Step 4: Determine age group
        age = request.patient_age or preprocessed.get("extracted_age")
        age_group = get_age_group(age)
        
        # Step 5: Extract modifiers
        modifiers_dict = preprocessed.get("modifiers", {})
        modifiers = ModifierInfo(
            intensity=modifiers_dict.get("intensity"),
            duration=modifiers_dict.get("duration"),
            frequency=modifiers_dict.get("frequency")
        )
        
        # Step 6: Generate summary
        summary = generate_summary(entities, severity, age_group)
        
        # Calculate processing time
        processing_time = (time.time() - start_time) * 1000
        
        logger.info(f"Analysis complete in {processing_time:.2f}ms. Found {len(entities)} entities, severity: {severity.value}")
        
        return AnalyzeResponse(
            original_text=text,
            entities=entities,
            severity=severity,
            severity_confidence=severity_confidence,
            age_group=age_group,
            modifiers=modifiers,
            summary=summary,
            processing_time_ms=round(processing_time, 2)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.post("/analyze/batch", response_model=BatchAnalyzeResponse)
async def analyze_batch(request: BatchAnalyzeRequest):
    """
    Analyze multiple texts in batch.
    
    Processes up to 100 texts in a single request.
    """
    start_time = time.time()
    
    try:
        texts = request.texts
        ages = request.patient_ages or [None] * len(texts)
        
        if len(ages) != len(texts):
            ages = ages + [None] * (len(texts) - len(ages))
        
        results = []
        
        for i, text in enumerate(texts):
            try:
                # Create individual request
                single_request = AnalyzeRequest(
                    text=text,
                    patient_age=ages[i] if i < len(ages) else None,
                    include_explanation=False
                )
                
                # Analyze
                result = await analyze_text(single_request)
                results.append(result)
                
            except Exception as e:
                logger.warning(f"Failed to analyze text {i}: {e}")
                # Add error result
                results.append(AnalyzeResponse(
                    original_text=text,
                    entities=[],
                    severity=SeverityLevel.UNKNOWN,
                    severity_confidence=0.0,
                    age_group=AgeGroup.UNKNOWN,
                    modifiers=ModifierInfo(),
                    summary=f"Analysis failed: {str(e)}",
                    processing_time_ms=0.0
                ))
        
        total_time = (time.time() - start_time) * 1000
        
        logger.info(f"Batch analysis complete: {len(results)} texts in {total_time:.2f}ms")
        
        return BatchAnalyzeResponse(
            results=results,
            total_processed=len(results),
            total_time_ms=round(total_time, 2)
        )
        
    except Exception as e:
        logger.error(f"Batch analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Batch analysis failed: {str(e)}")


@router.get("/analyze/health")
async def analyze_health():
    """Check health of analysis components."""
    return {
        "ner_model": ner_model.get_model_info(),
        "severity_classifier": "ready",
        "embeddings_model": embeddings_model.get_model_info()
    }