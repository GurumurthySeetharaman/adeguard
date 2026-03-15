"""
ADEGuard - Clusters Router
Clustering visualization endpoints
"""

from fastapi import APIRouter, HTTPException, Query
from loguru import logger
from typing import Optional

from app.schemas import ClusterResponse, ClusterPoint, ClusterInfo
from app.services import clustering_service, vaers_loader

router = APIRouter()

# Cache for clustering results
_clustering_computed = False
_cached_cluster_data = None


async def compute_clustering(
    sample_size: int = 1000,
    method: str = "kmeans",
    n_clusters: int = 6
):
    """Compute clustering on VAERS data."""
    global _clustering_computed, _cached_cluster_data
    
    logger.info(f"Computing clustering with sample_size={sample_size}, method={method}")
    
    # Get data from VAERS loader
    if vaers_loader.merged_data is None:
        logger.warning("VAERS data not loaded, using sample texts")
        # Use sample data
        texts = [
            "Patient experienced headache and fatigue after vaccination.",
            "Severe allergic reaction with hives and swelling.",
            "Mild injection site pain and redness.",
            "Fever and chills reported within 24 hours.",
            "Nausea and vomiting following vaccine administration.",
        ] * 200  # Repeat for demo
        metadata = [{'severity': 'mild', 'age_group': 'adult'}] * len(texts)
    else:
        # Sample from real data
        df = vaers_loader.merged_data.sample(n=min(sample_size, len(vaers_loader.merged_data)), random_state=42)
        
        texts = df['SYMPTOM_TEXT'].fillna('').tolist()
        metadata = [
            {
                'severity': row.get('SEVERITY', 'unknown'),
                'age_group': row.get('AGE_GROUP', 'unknown'),
                'vaccine': row.get('VAX_TYPE', 'unknown'),
            }
            for _, row in df.iterrows()
        ]
    
    # Filter out empty texts
    filtered = [(t, m) for t, m in zip(texts, metadata) if t.strip()]
    if not filtered:
        raise HTTPException(status_code=400, detail="No valid texts to cluster")
    
    texts, metadata = zip(*filtered)
    texts = list(texts)
    metadata = list(metadata)
    
    logger.info(f"Clustering {len(texts)} texts...")
    
    # Compute embeddings
    clustering_service.compute_embeddings(texts, metadata)
    
    # Reduce dimensions
    clustering_service.reduce_dimensions(method="pca", n_components=2)
    
    # Cluster
    if method == "kmeans":
        clustering_service.cluster(method="kmeans", n_clusters=n_clusters)
    else:
        clustering_service.cluster(method="dbscan", eps=0.5, min_samples=5)
    
    # Get visualization data
    _cached_cluster_data = clustering_service.get_visualization_data()
    _clustering_computed = True
    
    logger.info(f"Clustering complete: {_cached_cluster_data['num_clusters']} clusters found")
    
    return _cached_cluster_data


@router.get("/clusters", response_model=ClusterResponse)
async def get_clusters(
    refresh: bool = Query(False, description="Force recompute clustering"),
    sample_size: int = Query(1000, description="Number of samples to cluster", ge=100, le=5000),
    method: str = Query("kmeans", description="Clustering method: kmeans or dbscan"),
    n_clusters: int = Query(6, description="Number of clusters for kmeans", ge=2, le=20)
):
    """
    Get clustering visualization data.
    
    Returns points with x,y coordinates and cluster assignments.
    """
    global _clustering_computed, _cached_cluster_data
    
    try:
        if not _clustering_computed or refresh:
            await compute_clustering(sample_size, method, n_clusters)
        
        if _cached_cluster_data is None:
            raise HTTPException(status_code=500, detail="Clustering not computed")
        
        return ClusterResponse(
            points=[ClusterPoint(**p) for p in _cached_cluster_data['points']],
            clusters=[ClusterInfo(**c) for c in _cached_cluster_data['clusters']],
            total_points=_cached_cluster_data['total_points'],
            num_clusters=_cached_cluster_data['num_clusters']
        )
    
    except Exception as e:
        logger.error(f"Clustering failed: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Clustering failed: {str(e)}")


@router.get("/clusters/status")
async def get_cluster_status():
    """Check clustering computation status."""
    return {
        "computed": _clustering_computed,
        "total_points": _cached_cluster_data['total_points'] if _cached_cluster_data else 0,
        "num_clusters": _cached_cluster_data['num_clusters'] if _cached_cluster_data else 0,
    }


@router.post("/clusters/recompute")
async def recompute_clusters(
    sample_size: int = Query(1000, ge=100, le=5000),
    method: str = Query("kmeans"),
    n_clusters: int = Query(6, ge=2, le=20)
):
    """Force recompute clustering."""
    global _clustering_computed
    _clustering_computed = False
    
    result = await compute_clustering(sample_size, method, n_clusters)
    
    return {
        "success": True,
        "total_points": result['total_points'],
        "num_clusters": result['num_clusters']
    }