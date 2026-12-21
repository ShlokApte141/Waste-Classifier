import os
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
CLASS_NAMES = [c.strip() for c in os.getenv("CLASS_NAMES", "Organic,Recyclable").split(",")]
THRESHOLD = float(os.getenv("THRESHOLD", "0.5"))
MAX_UPLOAD_BYTES = int(float(os.getenv("MAX_UPLOAD_MB", "5")) * 1024 * 1024)
MAX_BATCH = 10
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
LOG_MAX_BYTES = int(float(os.getenv("LOG_MAX_MB", "5")) * 1024 * 1024)
LOG_BACKUPS = int(os.getenv("LOG_BACKUPS", "5"))
LOG_DIR = Path(os.getenv("LOG_DIR", "logs"))
WEIGHTS_PATH = Path(os.getenv("WEIGHTS_PATH", HERE / "models" / "best_weights.h5"))
IMAGE_SIZE = (128, 128)  # (height, width) used in training
