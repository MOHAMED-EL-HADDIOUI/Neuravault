import os
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_UPLOADS_DIR = BACKEND_ROOT / "uploads"
UPLOADS_DIR = str(Path(os.getenv("UPLOADS_DIR", str(DEFAULT_UPLOADS_DIR))).resolve())

# Ensure the uploads directory exists before file operations use it.
Path(UPLOADS_DIR).mkdir(parents=True, exist_ok=True, mode=0o755)
