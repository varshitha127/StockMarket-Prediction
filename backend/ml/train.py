from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from xgboost import XGBClassifier

# -----------------------------------
# PATH SETTINGS
# -----------------------------------
BASE_DIR = Path(__file__).resolve().parents[2]

DATASET_FILE = BASE_DIR / "dataset" / "merged_stock_data.csv"
MODEL_FILE = BASE_DIR / "backend" / "ml" / "xgb_model.pkl"
MODEL_DIR = BASE_DIR / "backend" / "ml" / "models"
METADATA_FILE = BASE_DIR / "backend" / "ml" / "model_metadata.pkl"

FEATURE_COLUMNS = [
    "Open",
    "High",
    "Low",
    "Close",
    "Volume",
    "News_Score",
    "Social_Score",
    "SMA_5",
    "SMA_10",
    "EMA_10",
    "RSI_14",
    "Momentum_5",
    "Volatility_10",
    "Prev_Close",
    "Prev_Return_1",
    "Prev_Return_3",
    "Year",
    "Month",
    "Day",
    "Weekday",
]
THRESHOLD_CANDIDATES = [0.003, 0.005, 0.0075, 0.01]
HORIZON_CANDIDATES = [1]

PARAM_GRID = [
    {
        "n_estimators": 300,
        "max_depth": 3,
        "learning_rate": 0.03,
        "subsample": 0.85,
        "colsample_bytree": 0.85,
        "min_child_weight": 1,
        "gamma": 0.0,
    },
    {
        "n_estimators": 500,
        "max_depth": 4,
        "learning_rate": 0.03,
        "subsample": 0.85,
        "colsample_bytree": 0.85,
        "min_child_weight": 3,
        "gamma": 0.2,
    },
    {
        "n_estimators": 800,
        "max_depth": 5,
        "learning_rate": 0.02,
        "subsample": 0.9,
        "colsample_bytree": 0.9,
        "min_child_weight": 5,
        "gamma": 0.3,
    },
]


def add_technical_features(df: pd.DataFrame) -> pd.DataFrame:
    """Build technical and lag features per symbol."""
    grouped = df.groupby("Symbol", group_keys=False)

    df["SMA_5"] = grouped["Close"].transform(lambda s: s.rolling(5).mean())
    df["SMA_10"] = grouped["Close"].transform(lambda s: s.rolling(10).mean())
    df["EMA_10"] = grouped["Close"].transform(lambda s: s.ewm(span=10, adjust=False).mean())

    delta = grouped["Close"].transform(lambda s: s.diff())
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.groupby(df["Symbol"]).transform(lambda s: s.rolling(14).mean())
    avg_loss = loss.groupby(df["Symbol"]).transform(lambda s: s.rolling(14).mean())
    rs = avg_gain / avg_loss.replace(0, np.nan)
    df["RSI_14"] = 100 - (100 / (1 + rs))

    df["Momentum_5"] = grouped["Close"].transform(lambda s: s - s.shift(5))
    df["Volatility_10"] = grouped["Close"].transform(
        lambda s: s.pct_change().rolling(10).std()
    )

    df["Prev_Close"] = grouped["Close"].transform(lambda s: s.shift(1))
    df["Prev_Return_1"] = grouped["Close"].transform(lambda s: s.pct_change(1))
    df["Prev_Return_3"] = grouped["Close"].transform(lambda s: s.pct_change(3))

    return df


def prepare_symbol_dataframe(
    symbol_df: pd.DataFrame, threshold: float, horizon_days: int
) -> pd.DataFrame:
    """Prepare one stock dataframe with engineered features and labels."""
    df = symbol_df.copy()
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").reset_index(drop=True)

    future_close = df["Close"].shift(-horizon_days)
    next_return = (future_close - df["Close"]) / df["Close"]
    df["Label"] = np.where(
        next_return > threshold,
        1,
        np.where(next_return < -threshold, 0, np.nan),
    )

    df = add_technical_features(df)
    df["Year"] = df["Date"].dt.year
    df["Month"] = df["Date"].dt.month
    df["Day"] = df["Date"].dt.day
    df["Weekday"] = df["Date"].dt.weekday

    df["Label"] = pd.to_numeric(df["Label"], errors="coerce")
    df = df.dropna(subset=FEATURE_COLUMNS + ["Label"]).copy()
    df["Label"] = df["Label"].astype(int)
    return df


def train_with_params(X_train, y_train, params):
    model = XGBClassifier(
        random_state=42,
        eval_metric="logloss",
        n_jobs=-1,
        **params,
    )
    model.fit(X_train, y_train)
    return model


def tune_single_stock(symbol_df: pd.DataFrame, symbol: str):
    best_trial = None
    for horizon_days in HORIZON_CANDIDATES:
        for threshold in THRESHOLD_CANDIDATES:
            prepared_df = prepare_symbol_dataframe(symbol_df, threshold, horizon_days)
            if prepared_df.empty:
                continue

            X = prepared_df[FEATURE_COLUMNS]
            y = prepared_df["Label"]
            train_end = prepared_df["Date"].quantile(0.70)
            val_end = prepared_df["Date"].quantile(0.85)

            train_mask = prepared_df["Date"] < train_end
            val_mask = (prepared_df["Date"] >= train_end) & (prepared_df["Date"] < val_end)
            test_mask = prepared_df["Date"] >= val_end

            X_train, y_train = X[train_mask], y[train_mask]
            X_val, y_val = X[val_mask], y[val_mask]
            X_test, y_test = X[test_mask], y[test_mask]

            if X_train.empty or X_val.empty or X_test.empty:
                continue
            if y_train.nunique() < 2 or y_val.nunique() < 2 or y_test.nunique() < 2:
                continue

            for params in PARAM_GRID:
                model = train_with_params(X_train, y_train, params)
                val_acc = accuracy_score(y_val, model.predict(X_val))
                trial = {
                    "symbol": symbol,
                    "horizon_days": horizon_days,
                    "threshold": threshold,
                    "params": params,
                    "val_acc": float(val_acc),
                    "train_end": train_end,
                    "val_end": val_end,
                    "X_train": X_train,
                    "y_train": y_train,
                    "X_val": X_val,
                    "y_val": y_val,
                    "X_test": X_test,
                    "y_test": y_test,
                }
                if best_trial is None or trial["val_acc"] > best_trial["val_acc"]:
                    best_trial = trial
                    print(
                        f"{symbol}: new best -> horizon={horizon_days}d, "
                        f"threshold={threshold}, val_acc={val_acc:.4f}, params={params}"
                    )
    return best_trial


def train_model():
    raw_df = pd.read_csv(DATASET_FILE)
    raw_df["Date"] = pd.to_datetime(raw_df["Date"])
    raw_df = raw_df.sort_values(["Symbol", "Date"]).reset_index(drop=True)

    print("Dataset Loaded Successfully")
    print("Shape:", raw_df.shape)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    stock_results = {}
    overall_true = []
    overall_pred = []

    for symbol in sorted(raw_df["Symbol"].astype(str).unique().tolist()):
        symbol_df = raw_df[raw_df["Symbol"].astype(str) == symbol].copy()
        print(f"\nTuning + training for {symbol} ...")
        best_trial = tune_single_stock(symbol_df, symbol)
        if best_trial is None:
            print(f"{symbol}: skipped (not enough valid rows after feature engineering).")
            continue

        final_X_train = pd.concat([best_trial["X_train"], best_trial["X_val"]], axis=0)
        final_y_train = pd.concat([best_trial["y_train"], best_trial["y_val"]], axis=0)
        final_X_test = best_trial["X_test"]
        final_y_test = best_trial["y_test"]

        model = train_with_params(final_X_train, final_y_train, best_trial["params"])
        y_pred = model.predict(final_X_test)

        test_acc = accuracy_score(final_y_test, y_pred)
        safe_symbol = symbol.replace(".", "_")
        model_path = MODEL_DIR / f"xgb_model_{safe_symbol}.pkl"
        joblib.dump(model, model_path)

        overall_true.extend(final_y_test.tolist())
        overall_pred.extend(y_pred.tolist())

        print(f"{symbol}: Final Test Accuracy = {test_acc * 100:.2f}%")
        print(f"{symbol}: Confusion Matrix:")
        print(confusion_matrix(final_y_test, y_pred))

        stock_results[symbol] = {
            "model_file": str(model_path),
            "test_accuracy": float(test_acc),
            "val_accuracy": float(best_trial["val_acc"]),
            "horizon_days": int(best_trial["horizon_days"]),
            "label_threshold": float(best_trial["threshold"]),
            "best_params": best_trial["params"],
            "train_end": str(best_trial["train_end"].date()),
            "val_end": str(best_trial["val_end"].date()),
            "train_rows": int(len(final_X_train)),
            "test_rows": int(len(final_X_test)),
        }

    if not stock_results:
        raise ValueError("No stock models were trained. Check dataset quality and size.")

    overall_acc = accuracy_score(overall_true, overall_pred)
    print("\nOverall (combined test rows) Accuracy:", round(overall_acc * 100, 2), "%")
    print("\nOverall Classification Report:\n")
    print(classification_report(overall_true, overall_pred))

    # Backward compatibility: point legacy model file to first stock model.
    first_symbol = sorted(stock_results.keys())[0]
    first_model_path = Path(stock_results[first_symbol]["model_file"])
    first_model = joblib.load(first_model_path)
    joblib.dump(first_model, MODEL_FILE)

    joblib.dump(
        {
            "mode": "per_stock",
            "feature_columns": FEATURE_COLUMNS,
            "stocks": stock_results,
            "default_symbol": first_symbol,
            "overall_accuracy": float(overall_acc),
        },
        METADATA_FILE,
    )

    print(f"\nPer-stock models saved in:\n{MODEL_DIR}")
    print(f"Legacy default model saved at:\n{MODEL_FILE}")
    print(f"Metadata saved successfully at:\n{METADATA_FILE}")

    return {
        "overall_accuracy": float(overall_acc),
        "stocks_trained": len(stock_results),
        "stocks": stock_results,
        "model_dir": str(MODEL_DIR),
        "metadata_file": str(METADATA_FILE),
    }


if __name__ == "__main__":
    train_model()
