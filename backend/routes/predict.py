from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from database import append_history
from ml.predict import predict_next_day
from ml.train import train_model as run_training

router = APIRouter()


class PredictRequest(BaseModel):
    symbol: str
    open: float = Field(gt=0)
    high: float = Field(gt=0)
    low: float = Field(gt=0)
    close: float = Field(gt=0)
    volume: float = Field(gt=0)
    news_score: float = Field(ge=-1, le=1)
    social_score: float = Field(ge=-1, le=1)


@router.post("/predict")
def predict(payload: PredictRequest):
    try:
        result = predict_next_day(payload.model_dump())
        append_history(
            {
                "Symbol": payload.symbol,
                "Open": payload.open,
                "High": payload.high,
                "Low": payload.low,
                "Close": payload.close,
                "Volume": payload.volume,
                "News_Score": payload.news_score,
                "Social_Score": payload.social_score,
                "Prediction": result["prediction"],
                "Movement": result["movement"],
                "Confidence": result["confidence"],
                "Horizon_Days": result["horizon_days"],
            }
        )
        return {"status": "success", "result": result}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {exc}") from exc


@router.post("/train-model")
def train_model_route():
    try:
        metrics = run_training()
        return {"status": "success", "metrics": metrics}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Training failed: {exc}") from exc
