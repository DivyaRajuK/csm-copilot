"""Web API for CSM Copilot (FastAPI). Run locally with:

    uvicorn csm_copilot.api:create_app --factory --port 8000
"""

from .app import create_app

__all__ = ["create_app"]
