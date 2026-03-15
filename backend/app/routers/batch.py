"""
ADEGuard - Batch Processing Router
Upload CSV files for bulk ADE analysis
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from loguru import logger
from typing import Optional
import pandas as pd
import io
import uuid
from datetime import datetime

from app.models import ner_model, severity_classifier
from app.services import preprocessor

router = APIRouter()

# Store batch job results in memory (use Redis/DB in production)
batch_jobs = {}


class BatchProcessor:
    """Process batch uploads."""
    
    @staticmethod
    def process_dataframe(df: pd.DataFrame, text_column: str, age_column: Optional[str] = None) -> pd.DataFrame:
        """
        Process a DataFrame with symptom texts.
        
        Args:
            df: Input DataFrame
            text_column: Column containing symptom text
            age_column: Optional column containing patient age
            
        Returns:
            DataFrame with analysis results
        """
        results = []
        total = len(df)
        
        for idx, row in df.iterrows():
            try:
                text = str(row[text_column]) if pd.notna(row[text_column]) else ""
                age = float(row[age_column]) if age_column and pd.notna(row.get(age_column)) else None
                
                if not text.strip():
                    results.append({
                        'original_index': idx,
                        'text': text[:200],
                        'entities_count': 0,
                        'ade_count': 0,
                        'drug_count': 0,
                        'severity': 'unknown',
                        'severity_confidence': 0.0,
                        'age_group': 'unknown',
                        'status': 'empty'
                    })
                    continue
                
                # Preprocess
                preprocessed = preprocessor.preprocess(text)
                
                # Extract entities
                entities = ner_model.extract_entities(preprocessed["processed"])
                ade_count = sum(1 for e in entities if e.label.value == 'ADE')
                drug_count = sum(1 for e in entities if e.label.value == 'DRUG')
                
                # Classify severity
                severity, confidence = severity_classifier.classify_text(text)
                
                # Get age group
                if age is None:
                    age = preprocessed.get("extracted_age")
                age_group = preprocessor.get_age_group(age)
                
                results.append({
                    'original_index': idx,
                    'text': text[:200],
                    'entities_count': len(entities),
                    'ade_count': ade_count,
                    'drug_count': drug_count,
                    'ades': ', '.join(set(e.text for e in entities if e.label.value == 'ADE'))[:500],
                    'drugs': ', '.join(set(e.text for e in entities if e.label.value == 'DRUG'))[:200],
                    'severity': severity.value,
                    'severity_confidence': round(confidence, 3),
                    'age_group': age_group,
                    'status': 'success'
                })
                
                # Log progress every 100 records
                if (idx + 1) % 100 == 0:
                    logger.info(f"Processed {idx + 1}/{total} records")
                    
            except Exception as e:
                logger.error(f"Error processing row {idx}: {e}")
                results.append({
                    'original_index': idx,
                    'text': str(row.get(text_column, ''))[:200],
                    'entities_count': 0,
                    'ade_count': 0,
                    'drug_count': 0,
                    'severity': 'unknown',
                    'severity_confidence': 0.0,
                    'age_group': 'unknown',
                    'status': f'error: {str(e)}'
                })
        
        return pd.DataFrame(results)


def process_batch_job(job_id: str, df: pd.DataFrame, text_column: str, age_column: Optional[str]):
    """Background task to process batch job."""
    try:
        batch_jobs[job_id]['status'] = 'processing'
        batch_jobs[job_id]['started_at'] = datetime.now().isoformat()
        
        result_df = BatchProcessor.process_dataframe(df, text_column, age_column)
        
        # Calculate summary statistics
        severity_counts = result_df['severity'].value_counts().to_dict()
        
        batch_jobs[job_id].update({
            'status': 'completed',
            'completed_at': datetime.now().isoformat(),
            'total_records': len(result_df),
            'successful': len(result_df[result_df['status'] == 'success']),
            'failed': len(result_df[result_df['status'] != 'success']),
            'severity_distribution': severity_counts,
            'results': result_df.to_dict(orient='records')
        })
        
        logger.info(f"Batch job {job_id} completed: {len(result_df)} records processed")
        
    except Exception as e:
        logger.error(f"Batch job {job_id} failed: {e}")
        batch_jobs[job_id].update({
            'status': 'failed',
            'error': str(e),
            'completed_at': datetime.now().isoformat()
        })


@router.post("/batch/upload")
async def upload_batch(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    text_column: str = "SYMPTOM_TEXT",
    age_column: Optional[str] = None
):
    """
    Upload a CSV file for batch analysis.
    
    - **file**: CSV file with symptom texts
    - **text_column**: Column name containing symptom text (default: SYMPTOM_TEXT)
    - **age_column**: Optional column name containing patient age
    
    Returns a job_id to track progress.
    """
    # Validate file type
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")
    
    try:
        # Read CSV file
        contents = await file.read()
        df = pd.read_csv(io.BytesIO(contents), encoding='latin-1', low_memory=False)
        
        logger.info(f"Uploaded file: {file.filename}, {len(df)} rows, columns: {list(df.columns)}")
        
        # Validate text column exists
        if text_column not in df.columns:
            available = ', '.join(df.columns[:10])
            raise HTTPException(
                status_code=400, 
                detail=f"Column '{text_column}' not found. Available columns: {available}..."
            )
        
        # Validate age column if provided
        if age_column and age_column not in df.columns:
            raise HTTPException(
                status_code=400,
                detail=f"Age column '{age_column}' not found in CSV"
            )
        
        # Limit file size for demo (max 10,000 records)
        if len(df) > 10000:
            df = df.head(10000)
            logger.warning(f"File truncated to 10,000 records")
        
        # Create job
        job_id = str(uuid.uuid4())[:8]
        batch_jobs[job_id] = {
            'job_id': job_id,
            'filename': file.filename,
            'status': 'queued',
            'total_records': len(df),
            'created_at': datetime.now().isoformat(),
            'text_column': text_column,
            'age_column': age_column
        }
        
        # Start background processing
        background_tasks.add_task(process_batch_job, job_id, df, text_column, age_column)
        
        return {
            'job_id': job_id,
            'status': 'queued',
            'message': f'Processing {len(df)} records. Use /api/batch/status/{job_id} to check progress.',
            'total_records': len(df)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process file: {str(e)}")


@router.get("/batch/status/{job_id}")
async def get_batch_status(job_id: str):
    """
    Get status of a batch processing job.
    """
    if job_id not in batch_jobs:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    
    job = batch_jobs[job_id]
    
    # Return summary without full results for status check
    return {
        'job_id': job['job_id'],
        'status': job['status'],
        'filename': job.get('filename'),
        'total_records': job.get('total_records', 0),
        'successful': job.get('successful', 0),
        'failed': job.get('failed', 0),
        'severity_distribution': job.get('severity_distribution', {}),
        'created_at': job.get('created_at'),
        'started_at': job.get('started_at'),
        'completed_at': job.get('completed_at'),
        'error': job.get('error')
    }


@router.get("/batch/results/{job_id}")
async def get_batch_results(job_id: str, limit: int = 100, offset: int = 0):
    """
    Get results of a completed batch job.
    
    - **limit**: Maximum records to return (default: 100)
    - **offset**: Starting offset for pagination
    """
    if job_id not in batch_jobs:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    
    job = batch_jobs[job_id]
    
    if job['status'] != 'completed':
        raise HTTPException(
            status_code=400, 
            detail=f"Job is not completed. Current status: {job['status']}"
        )
    
    results = job.get('results', [])
    total = len(results)
    
    return {
        'job_id': job_id,
        'total_records': total,
        'limit': limit,
        'offset': offset,
        'results': results[offset:offset + limit]
    }


@router.get("/batch/download/{job_id}")
async def download_batch_results(job_id: str):
    """
    Download batch results as JSON.
    """
    if job_id not in batch_jobs:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    
    job = batch_jobs[job_id]
    
    if job['status'] != 'completed':
        raise HTTPException(
            status_code=400,
            detail=f"Job is not completed. Current status: {job['status']}"
        )
    
    return JSONResponse(
        content={
            'job_id': job_id,
            'filename': job.get('filename'),
            'total_records': job.get('total_records'),
            'severity_distribution': job.get('severity_distribution'),
            'results': job.get('results', [])
        },
        headers={
            'Content-Disposition': f'attachment; filename=adeguard_results_{job_id}.json'
        }
    )


@router.get("/batch/jobs")
async def list_batch_jobs():
    """
    List all batch jobs.
    """
    jobs = []
    for job_id, job in batch_jobs.items():
        jobs.append({
            'job_id': job_id,
            'filename': job.get('filename'),
            'status': job.get('status'),
            'total_records': job.get('total_records', 0),
            'created_at': job.get('created_at')
        })
    
    return {'jobs': sorted(jobs, key=lambda x: x.get('created_at', ''), reverse=True)}


@router.delete("/batch/jobs/{job_id}")
async def delete_batch_job(job_id: str):
    """
    Delete a batch job and its results.
    """
    if job_id not in batch_jobs:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    
    del batch_jobs[job_id]
    return {'message': f'Job {job_id} deleted successfully'}