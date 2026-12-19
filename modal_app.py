"""Deploy the Evidence Check API on Modal.

Deploy:  modal deploy modal_app.py
The `evidence-check-fireworks` secret must hold FIREWORKS_API_KEY (and optionally FIREWORKS_MODEL).
ALLOWED_ORIGINS and DAILY_CALL_CAP are read from the deploying shell's environment.
"""

import os

import modal

image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("fastapi", "uvicorn", "pydantic>=2", "python-dotenv", "pypdf", "python-docx", "python-multipart", "openpyxl")
    .add_local_python_source("src")
)

app = modal.App("evidence-check-api")
fireworks_secret = modal.Secret.from_name("evidence-check-fireworks")


@app.function(
    image=image,
    secrets=[fireworks_secret],
    min_containers=0,
    timeout=300,
    env={
        "ALLOWED_ORIGINS": os.environ.get("ALLOWED_ORIGINS", "*"),
        "DAILY_CALL_CAP": os.environ.get("DAILY_CALL_CAP", "300"),
    },
)
@modal.asgi_app()
def api():
    from src.api import app as fastapi_app

    return fastapi_app
