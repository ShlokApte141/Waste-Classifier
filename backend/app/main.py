import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from . import config, logging_config
from .model import Classifier, NotAnImage
from .schemas import BatchItem, BatchResponse, Prediction

logging_config.setup()
log = logging.getLogger("app")
classifier = Classifier()


@asynccontextmanager
async def lifespan(_: FastAPI):
    log.info("API starting")
    try:
        classifier.load()
        log.info("API ready")
    except Exception:
        log.exception("Model could not be loaded")
    yield
    log.info("API stopping")


app = FastAPI(title="Waste Classifier API", lifespan=lifespan)


async def _classify(file: UploadFile) -> dict:
    data = await file.read()
    name = file.filename or "upload"
    if not data:
        log.warning("Rejected %s: empty file", name)
        raise HTTPException(400, "Empty file")
    if len(data) > config.MAX_UPLOAD_BYTES:
        log.warning("Rejected %s: too large (%d bytes)", name, len(data))
        raise HTTPException(413, f"File larger than {config.MAX_UPLOAD_BYTES // 1024 // 1024} MB")
    if not classifier.ready:
        raise HTTPException(503, "Model is not loaded")
    try:
        result = classifier.predict(data)
    except NotAnImage as e:
        log.warning("Rejected %s: not an image", name)
        raise HTTPException(422, str(e)) from e
    log.info("Prediction file=%s label=%s confidence=%.4f time_ms=%.1f", name, result["label"],
             result["confidence"], result["inference_ms"])
    return result


@app.get("/health")
def health():
    body = {"status": "ok" if classifier.ready else "model_not_loaded",
            "model_loaded": classifier.ready, "loaded_from": classifier.loaded_from,
            "classes": config.CLASS_NAMES, "threshold": config.THRESHOLD,
            "input_size": list(classifier.size)}
    return JSONResponse(body, status_code=200 if classifier.ready else 503)


@app.post("/predict", response_model=Prediction)
async def predict(file: UploadFile = File(...)):
    return await _classify(file)


@app.post("/predict/batch", response_model=BatchResponse)
async def predict_batch(files: list[UploadFile] = File(...)):
    if len(files) > config.MAX_BATCH:
        raise HTTPException(400, f"At most {config.MAX_BATCH} files per request")
    items = []
    for f in files:
        try:
            items.append(BatchItem(filename=f.filename or "upload", result=await _classify(f)))
        except HTTPException as e:
            items.append(BatchItem(filename=f.filename or "upload", error=e.detail,
                                   status=e.status_code))
    return BatchResponse(results=items)
