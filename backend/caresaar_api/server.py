"""ASGI entrypoint for uvicorn (`python -m uvicorn caresaar_api.server:app`)."""

from caresaar_api.app import create_app

app = create_app()
