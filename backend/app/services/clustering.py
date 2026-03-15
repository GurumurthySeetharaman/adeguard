"""
ADEGuard - Clustering Service
Computes embeddings and clusters for ADE symptoms
"""

import numpy as np
from typing import List, Dict, Optional, Tuple
from loguru import logger
from sklearn.cluster import DBSCAN, KMeans
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
import time


class ClusteringService:
    """
    Clustering service for ADE symptom analysis.
    Uses PCA for dimensionality reduction and DBSCAN/KMeans for clustering.
    """
    
    def __init__(self):
        """Initialize clustering service."""
        self.embeddings: Optional[np.ndarray] = None
        self.reduced_embeddings: Optional[np.ndarray] = None
        self.cluster_labels: Optional[np.ndarray] = None
        self.texts: List[str] = []
        self.metadata: List[Dict] = []
        
        logger.info("ClusteringService initialized")
    
    def compute_embeddings(
        self, 
        texts: List[str],
        metadata: Optional[List[Dict]] = None
    ) -> np.ndarray:
        """
        Compute embeddings for texts using sentence-transformers.
        
        Args:
            texts: List of text strings
            metadata: Optional metadata for each text
            
        Returns:
            Numpy array of embeddings
        """
        from app.models import embeddings_model
        
        if not texts:
            return np.array([])
        
        start_time = time.time()
        logger.info(f"Computing embeddings for {len(texts)} texts...")
        
        # Load model if needed
        if not embeddings_model.is_loaded:
            embeddings_model.load()
        
        # Compute embeddings
        self.embeddings = embeddings_model.encode(texts, batch_size=32, show_progress=True)
        self.texts = texts
        self.metadata = metadata or [{} for _ in texts]
        
        elapsed = time.time() - start_time
        logger.info(f"Embeddings computed in {elapsed:.2f}s, shape: {self.embeddings.shape}")
        
        return self.embeddings
    
    def reduce_dimensions(
        self, 
        embeddings: Optional[np.ndarray] = None,
        n_components: int = 2,
        method: str = "pca"
    ) -> np.ndarray:
        """
        Reduce embedding dimensions for visualization.
        
        Args:
            embeddings: Embeddings to reduce (uses stored if None)
            n_components: Number of output dimensions
            method: Reduction method ("pca" or "umap")
            
        Returns:
            Reduced embeddings
        """
        if embeddings is None:
            embeddings = self.embeddings
        
        if embeddings is None or len(embeddings) == 0:
            return np.array([])
        
        start_time = time.time()
        logger.info(f"Reducing dimensions using {method}...")
        
        # Standardize
        scaler = StandardScaler()
        scaled = scaler.fit_transform(embeddings)
        
        if method == "pca":
            reducer = PCA(n_components=n_components, random_state=42)
            self.reduced_embeddings = reducer.fit_transform(scaled)
            logger.info(f"PCA explained variance: {sum(reducer.explained_variance_ratio_):.2%}")
        
        elif method == "umap":
            try:
                from umap import UMAP
                reducer = UMAP(
                    n_components=n_components,
                    n_neighbors=15,
                    min_dist=0.1,
                    metric='cosine',
                    random_state=42
                )
                self.reduced_embeddings = reducer.fit_transform(scaled)
            except ImportError:
                logger.warning("UMAP not installed, falling back to PCA")
                return self.reduce_dimensions(embeddings, n_components, method="pca")
        
        else:
            raise ValueError(f"Unknown method: {method}")
        
        elapsed = time.time() - start_time
        logger.info(f"Dimension reduction completed in {elapsed:.2f}s")
        
        return self.reduced_embeddings
    
    def cluster(
        self,
        embeddings: Optional[np.ndarray] = None,
        method: str = "dbscan",
        n_clusters: int = 5,
        eps: float = 0.5,
        min_samples: int = 5
    ) -> np.ndarray:
        """
        Cluster the embeddings.
        
        Args:
            embeddings: Embeddings to cluster (uses reduced if None)
            method: Clustering method ("dbscan" or "kmeans")
            n_clusters: Number of clusters for KMeans
            eps: DBSCAN epsilon parameter
            min_samples: DBSCAN min_samples parameter
            
        Returns:
            Cluster labels
        """
        if embeddings is None:
            embeddings = self.reduced_embeddings if self.reduced_embeddings is not None else self.embeddings
        
        if embeddings is None or len(embeddings) == 0:
            return np.array([])
        
        start_time = time.time()
        logger.info(f"Clustering using {method}...")
        
        # Standardize for clustering
        scaler = StandardScaler()
        scaled = scaler.fit_transform(embeddings)
        
        if method == "dbscan":
            clusterer = DBSCAN(eps=eps, min_samples=min_samples, metric='euclidean')
            self.cluster_labels = clusterer.fit_predict(scaled)
        
        elif method == "kmeans":
            clusterer = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
            self.cluster_labels = clusterer.fit_predict(scaled)
        
        else:
            raise ValueError(f"Unknown method: {method}")
        
        # Count clusters
        unique_labels = set(self.cluster_labels)
        n_clusters_found = len(unique_labels) - (1 if -1 in unique_labels else 0)
        n_noise = list(self.cluster_labels).count(-1)
        
        elapsed = time.time() - start_time
        logger.info(f"Clustering completed in {elapsed:.2f}s: {n_clusters_found} clusters, {n_noise} noise points")
        
        return self.cluster_labels
    
    def get_cluster_info(self) -> List[Dict]:
        """
        Get information about each cluster.
        
        Returns:
            List of cluster info dictionaries
        """
        if self.cluster_labels is None:
            return []
        
        cluster_info = []
        unique_labels = sorted(set(self.cluster_labels))
        
        for label in unique_labels:
            mask = self.cluster_labels == label
            indices = np.where(mask)[0]
            
            # Get texts in this cluster
            cluster_texts = [self.texts[i] for i in indices]
            cluster_meta = [self.metadata[i] for i in indices]
            
            # Count severity distribution
            severity_dist = {}
            age_dist = {}
            
            for meta in cluster_meta:
                sev = meta.get('severity', 'unknown')
                age = meta.get('age_group', 'unknown')
                severity_dist[sev] = severity_dist.get(sev, 0) + 1
                age_dist[age] = age_dist.get(age, 0) + 1
            
            # Extract common words
            from collections import Counter
            all_words = ' '.join(cluster_texts).lower().split()
            # Filter out common words
            stopwords = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 
                        'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'been',
                        'be', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
                        'could', 'should', 'may', 'might', 'must', 'shall', 'can', 'need',
                        'after', 'patient', 'reported', 'experienced', 'also', 'that', 'this'}
            filtered_words = [w for w in all_words if w not in stopwords and len(w) > 2]
            top_terms = [word for word, _ in Counter(filtered_words).most_common(5)]
            
            cluster_info.append({
                'cluster_id': int(label),
                'size': int(len(indices)),
                'top_terms': top_terms,
                'severity_distribution': severity_dist,
                'age_distribution': age_dist,
                'is_noise': label == -1
            })
        
        return cluster_info
    
    def get_visualization_data(self) -> Dict:
        """
        Get data formatted for frontend visualization.
        
        Returns:
            Dictionary with points and cluster info
        """
        if self.reduced_embeddings is None or self.cluster_labels is None:
            return {'points': [], 'clusters': [], 'total_points': 0, 'num_clusters': 0}
        
        points = []
        for i in range(len(self.reduced_embeddings)):
            point = {
                'id': str(i),
                'x': float(self.reduced_embeddings[i, 0]),
                'y': float(self.reduced_embeddings[i, 1]),
                'cluster_id': int(self.cluster_labels[i]),
                'text': self.texts[i][:200] if i < len(self.texts) else '',
                'severity': self.metadata[i].get('severity', 'unknown') if i < len(self.metadata) else 'unknown',
                'age_group': self.metadata[i].get('age_group', 'unknown') if i < len(self.metadata) else 'unknown',
            }
            points.append(point)
        
        clusters = self.get_cluster_info()
        num_clusters = len([c for c in clusters if not c.get('is_noise', False)])
        
        return {
            'points': points,
            'clusters': clusters,
            'total_points': len(points),
            'num_clusters': num_clusters
        }


# Global instance
clustering_service = ClusteringService()