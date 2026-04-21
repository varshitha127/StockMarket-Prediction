from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import yfinance as yf

BASE_DIR = Path(__file__).resolve().parents[2]
METADATA_FILE = BASE_DIR / "backend" / "ml" / "model_metadata.pkl"


def _compute_rsi(close_series: pd.Series, window: int = 14) -> float:
    delta = close_series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(window).mean()
    avg_loss = loss.rolling(window).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return float(rsi.iloc[-1]) if not rsi.empty else 50.0


def _build_feature_row(payload: dict, feature_columns: list[str]) -> pd.DataFrame:
    symbol = payload["symbol"]
    today = datetime.utcnow().date()

    history = yf.download(
        symbol,
        period="90d",
        progress=False,
        auto_adjust=False,
    )

    if isinstance(history.columns, pd.MultiIndex):
        history.columns = history.columns.get_level_values(0)

    close_series = history["Close"].dropna().copy() if not history.empty else pd.Series(dtype=float)
    if close_series.empty:
        close_series = pd.Series([payload["close"]], dtype=float)

    extended_close = pd.concat([close_series, pd.Series([payload["close"]])], ignore_index=True)

    sma_5 = float(extended_close.rolling(5).mean().iloc[-1])
    sma_10 = float(extended_close.rolling(10).mean().iloc[-1])
    ema_10 = float(extended_close.ewm(span=10, adjust=False).mean().iloc[-1])
    rsi_14 = _compute_rsi(extended_close, window=14)
    momentum_5 = float(extended_close.iloc[-1] - extended_close.shift(5).iloc[-1])
    volatility_10 = float(extended_close.pct_change().rolling(10).std().iloc[-1])
    prev_close = float(extended_close.shift(1).iloc[-1])
    prev_return_1 = float(extended_close.pct_change(1).iloc[-1])
    prev_return_3 = float(extended_close.pct_change(3).iloc[-1])

    row = {
        "Open": float(payload["open"]),
        "High": float(payload["high"]),
        "Low": float(payload["low"]),
        "Close": float(payload["close"]),
        "Volume": float(payload["volume"]),
        "News_Score": float(payload["news_score"]),
        "Social_Score": float(payload["social_score"]),
        "SMA_5": sma_5,
        "SMA_10": sma_10,
        "EMA_10": ema_10,
        "RSI_14": rsi_14,
        "Momentum_5": momentum_5,
        "Volatility_10": volatility_10,
        "Prev_Close": prev_close,
        "Prev_Return_1": prev_return_1,
        "Prev_Return_3": prev_return_3,
        "Year": int(today.year),
        "Month": int(today.month),
        "Day": int(today.day),
        "Weekday": int(today.weekday()),
    }

    for col in feature_columns:
        if col not in row:
            row[col] = 0.0

    feature_df = pd.DataFrame([row])[feature_columns]
    feature_df = feature_df.fillna(0.0)
    return feature_df


def predict_next_day(payload: dict):
    if not METADATA_FILE.exists():
        raise FileNotFoundError("Model metadata not found. Please train model first.")

    metadata = joblib.load(METADATA_FILE)
    feature_columns = metadata.get("feature_columns", [])
    stocks_meta = metadata.get("stocks", {})
    symbol = payload["symbol"]

    if symbol not in stocks_meta:
        raise ValueError(f"No trained model found for symbol: {symbol}")

    model_path = Path(stocks_meta[symbol]["model_file"])
    if not model_path.exists():
        raise FileNotFoundError(f"Model file not found for symbol: {symbol}")

    model = joblib.load(model_path)
    feature_row = _build_feature_row(payload, feature_columns)

    pred_label = int(model.predict(feature_row)[0])
    if hasattr(model, "predict_proba"):
        probabilities = model.predict_proba(feature_row)[0]
        confidence = float(max(probabilities))
    else:
        confidence = 0.5

    movement = "Rise" if pred_label == 1 else "Decline"
    return {
        "symbol": symbol,
        "prediction": pred_label,
        "movement": movement,
        "confidence": round(confidence, 4),
        "horizon_days": int(stocks_meta[symbol].get("horizon_days", 1)),
    }
