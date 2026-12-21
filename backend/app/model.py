"""Rebuilds the notebook's CNN and loads the trained weights (best_weights.h5)."""
import io
import logging
import time

import numpy as np
from PIL import Image, UnidentifiedImageError

from . import config

log = logging.getLogger("app.model")


class NotAnImage(ValueError):
    pass


def decode(data: bytes) -> np.ndarray:
    """Bytes -> float32 RGB array (H, W, 3) with values 0..255."""
    try:
        img = Image.open(io.BytesIO(data)).convert("RGB")
    except (UnidentifiedImageError, OSError) as e:
        raise NotAnImage("File is not a valid image") from e
    return np.asarray(img, dtype="float32")


def build_model():
    """Same layers as the training notebook (the random-augmentation layers have no weights
    and do nothing at inference, so they are left out). Rescaling(1/255) is INSIDE the model."""
    import tensorflow as tf

    L = tf.keras.layers
    h, w = config.IMAGE_SIZE
    return tf.keras.Sequential([
        L.Input(shape=(h, w, 3)),
        L.Rescaling(1.0 / 255),
        L.Conv2D(32, (3, 3), padding="same", activation="relu"), L.MaxPooling2D((2, 2)),
        L.Conv2D(96, (3, 3), padding="same", activation="relu"), L.MaxPooling2D((2, 2)),
        L.Conv2D(256, (3, 3), padding="same", activation="relu"), L.MaxPooling2D((2, 2)),
        L.Conv2D(512, (3, 3), padding="same", activation="relu"), L.MaxPooling2D((2, 2)),
        L.GlobalAveragePooling2D(),
        L.Dense(256, activation="relu"),
        L.Dropout(0.2),
        L.Dense(1, activation="sigmoid"),
    ])


class Classifier:
    def __init__(self) -> None:
        self.model = None
        self.loaded_from = None
        self.size = config.IMAGE_SIZE

    def load(self) -> None:
        path = config.WEIGHTS_PATH
        if not path.exists():
            raise FileNotFoundError(f"Weights file not found: {path}")
        log.info("Building model and loading weights from %s", path)
        model = build_model()
        model.load_weights(str(path))
        self.model = model
        self.loaded_from = path.name
        log.info("Model ready (%d parameters)", model.count_params())

    @property
    def ready(self) -> bool:
        return self.model is not None

    def predict(self, data: bytes) -> dict:
        import tensorflow as tf

        arr = decode(data)
        # same resize as image_dataset_from_directory in the notebook (bilinear)
        x = tf.image.resize(arr[None, ...], self.size).numpy()
        start = time.perf_counter()
        out = float(np.asarray(self.model(x, training=False)).reshape(-1)[0])
        ms = (time.perf_counter() - start) * 1000
        low, high = config.CLASS_NAMES[0], config.CLASS_NAMES[1]
        label = high if out >= config.THRESHOLD else low
        return {"label": label, "confidence": round(max(out, 1 - out), 4),
                "probabilities": {low: round(1 - out, 4), high: round(out, 4)},
                "inference_ms": round(ms, 1)}
