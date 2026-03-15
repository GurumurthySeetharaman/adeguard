"""
ADEGuard - Routers Module
"""

from .analyze import router as analyze_router
from .statistics import router as statistics_router
from .clusters import router as clusters_router
from .explain import router as explain_router
from .batch import router as batch_router

__all__ = [
    "analyze_router",
    "statistics_router",
    "clusters_router",
    "explain_router",
    "batch_router",
]