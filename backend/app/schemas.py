from pydantic import BaseModel


class Prediction(BaseModel):
    label: str
    confidence: float
    probabilities: dict[str, float]
    inference_ms: float


class BatchItem(BaseModel):
    filename: str
    result: Prediction | None = None
    error: str | None = None
    status: int = 200


class BatchResponse(BaseModel):
    results: list[BatchItem]
