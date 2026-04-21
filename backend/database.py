from pathlib import Path
from datetime import datetime

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"
HISTORY_FILE = DATASET_DIR / "prediction_history.csv"

HISTORY_COLUMNS = [
    "Timestamp",
    "Symbol",
    "Open",
    "High",
    "Low",
    "Close",
    "Volume",
    "News_Score",
    "Social_Score",
    "Prediction",
    "Movement",
    "Confidence",
    "Horizon_Days",
]


def ensure_history_file() -> None:
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    if not HISTORY_FILE.exists():
        pd.DataFrame(columns=HISTORY_COLUMNS).to_csv(HISTORY_FILE, index=False)


def append_history(record: dict) -> None:
    ensure_history_file()
    df = pd.read_csv(HISTORY_FILE)
    row = {
        "Timestamp": datetime.utcnow().isoformat(),
        **record,
    }
    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    df.to_csv(HISTORY_FILE, index=False)


def read_history() -> pd.DataFrame:
    ensure_history_file()
    return pd.read_csv(HISTORY_FILE)
