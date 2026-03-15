"""
ADEGuard - Statistics Router
Dashboard statistics and metrics from VAERS data
"""

from fastapi import APIRouter, Query
from loguru import logger
from datetime import datetime
from pathlib import Path

from app.schemas import (
    StatisticsResponse,
    SeverityStats,
    AgeGroupStats,
    TopADE,
)
from app.services import vaers_loader

router = APIRouter()

# Flag to track if real data is loaded
_real_data_loaded = False
_cached_stats = None

# Mock data for fallback
MOCK_STATS = {
    "total_records": 15847,
    "severity_distribution": {"mild": 8234, "moderate": 5123, "severe": 2104, "unknown": 386},
    "age_distribution": {"infant": 423, "child": 1256, "adolescent": 987, "adult": 10234, "elderly": 2534, "unknown": 413},
    "top_ades": [
        {"name": "headache", "count": 3421, "percentage": 21.6},
        {"name": "fatigue", "count": 2987, "percentage": 18.8},
        {"name": "injection site", "count": 2654, "percentage": 16.7},
        {"name": "fever", "count": 2341, "percentage": 14.8},
        {"name": "nausea", "count": 1876, "percentage": 11.8},
    ],
    "top_drugs": [
        {"name": "COVID19", "count": 6234, "percentage": 39.3},
        {"name": "INFLUENZA", "count": 1234, "percentage": 7.8},
    ],
    "last_updated": datetime.now().isoformat()
}


def load_real_data(years: list = None, max_rows: int = 10000):
    """
    Attempt to load real VAERS data with performance limits.
    
    Args:
        years: List of years to load (default: [2025] for fast loading)
        max_rows: Max rows per year file (default: 10000 for fast loading)
    """
    global _real_data_loaded, _cached_stats
    
    # Default to only 2025 with 10k row limit for fast loading
    if years is None:
        years = [2025]
    
    current_file = Path(__file__).resolve()
    data_dir = current_file.parent.parent.parent.parent / "data"
    
    logger.info(f"Looking for VAERS data in: {data_dir}")
    logger.info(f"Loading years: {years}, max_rows: {max_rows}")
    
    if not data_dir.exists():
        logger.warning(f"Data directory does not exist: {data_dir}")
        return False
    
    files = list(data_dir.glob("*.csv"))
    logger.info(f"Found {len(files)} CSV files")
    
    try:
        vaers_loader.data_dir = data_dir
        
        # Load with limits for fast startup
        if vaers_loader.load_all_years(years=years, max_rows_per_year=max_rows):
            vaers_loader.merge_data()
            vaers_loader.merged_data = vaers_loader.clean_data()
            
            _cached_stats = vaers_loader.get_statistics()
            _real_data_loaded = True
            
            logger.info(f"VAERS data loaded: {_cached_stats['total_records']} records")
            return True
    except Exception as e:
        logger.error(f"Failed to load VAERS data: {e}")
        import traceback
        traceback.print_exc()
    
    return False


@router.get("/statistics", response_model=StatisticsResponse)
async def get_statistics():
    """Get dashboard statistics."""
    global _cached_stats
    
    if not _real_data_loaded:
        load_real_data()
    
    stats = _cached_stats if _real_data_loaded else MOCK_STATS
    
    return StatisticsResponse(
        total_records=stats["total_records"],
        severity_distribution=SeverityStats(**stats["severity_distribution"]),
        age_distribution=AgeGroupStats(**stats["age_distribution"]),
        top_ades=[TopADE(**ade) for ade in stats["top_ades"]],
        top_drugs=[TopADE(**drug) for drug in stats["top_drugs"]],
        last_updated=stats.get("last_updated", datetime.now().isoformat())
    )


@router.get("/statistics/data-status")
async def get_data_status():
    """Check if real VAERS data is loaded."""
    if not _real_data_loaded:
        load_real_data()
    
    return {
        "real_data_loaded": _real_data_loaded,
        "data_source": "VAERS" if _real_data_loaded else "Mock Data",
        "records_loaded": _cached_stats["total_records"] if _cached_stats else 0,
    }


@router.post("/statistics/reload")
async def reload_data(
    years: str = Query(default="2025", description="Comma-separated years, e.g., '2024,2025'"),
    max_rows: int = Query(default=10000, description="Max rows per year (0 for all)", ge=0)
):
    """Reload VAERS data with custom parameters."""
    global _real_data_loaded, _cached_stats
    
    _real_data_loaded = False
    _cached_stats = None
    
    year_list = [int(y.strip()) for y in years.split(",") if y.strip().isdigit()]
    if not year_list:
        year_list = [2025]
    
    actual_max = None if max_rows == 0 else max_rows
    
    success = load_real_data(years=year_list, max_rows=actual_max)
    
    return {
        "success": success,
        "records_loaded": _cached_stats["total_records"] if _cached_stats else 0,
        "years": year_list,
        "max_rows": max_rows
    }