# Stock Market Prediction via Multi-Source Learning

A full-stack web application that predicts whether a selected stock is likely to **Rise** or **Decline** using:

- Historical stock data (OHLCV)
- News sentiment score
- Social sentiment score
- XGBoost machine learning models

## Tech Stack

- **Frontend:** React, React Router, Axios, CSS
- **Backend:** FastAPI, Pydantic
- **ML:** XGBoost, scikit-learn, pandas, yfinance
- **Storage:** CSV files (`dataset/`)

## Project Structure

```text
stock-market-app/
├── frontend/
├── backend/
├── dataset/
├── requirements.txt
└── README.md
```

## Features

- Demo login (`admin` / `admin`)
- Dashboard with stats and train-model button
- Predict page with clean form and result badge
- History page from CSV prediction logs
- Per-stock model training (separate model per symbol)

## Supported Stocks

- `INFY.NS`
- `RELIANCE.NS`
- `TCS.NS`
- `HDFCBANK.NS`
- `ICICIBANK.NS`

## Backend API

- `POST /login`
- `POST /predict`
- `GET /history`
- `POST /train-model`

Base URL (local): `http://127.0.0.1:8000`

## Dataset and Model Files

- Training data: `dataset/merged_stock_data.csv`
- Prediction history: `dataset/prediction_history.csv`
- Per-stock models: `backend/ml/models/`
- Metadata: `backend/ml/model_metadata.pkl`
- Legacy fallback model: `backend/ml/xgb_model.pkl`

## Setup and Run (Windows / PowerShell)

### 1) Install Python dependencies

From project root:

```powershell
python -m pip install -r requirements.txt
```

### 2) (Optional) Regenerate dataset

```powershell
python backend/ml/create_dataset.py
```

### 3) Train models

```powershell
python backend/ml/train.py
```

### 4) Start backend

```powershell
cd backend
python -m uvicorn main:app --reload
```

Backend runs at `http://127.0.0.1:8000`

### 5) Start frontend (new terminal)

If PowerShell blocks `npm`, use `npm.cmd`:

```powershell
cd frontend
npm.cmd install
npm.cmd start
```

Frontend runs at `http://localhost:3000`

## Demo Credentials

- Username: `admin`
- Password: `admin`

## End-to-End Flow

1. Generate dataset (`create_dataset.py`)
2. Train per-stock XGBoost models (`train.py`)
3. Start FastAPI backend
4. Start React frontend
5. Login from UI
6. Submit prediction form
7. Backend returns Rise/Decline + confidence
8. Prediction is saved to `prediction_history.csv`
9. History page displays saved predictions

## Notes

- Accuracy for next-day stock direction is usually moderate in realistic setups.
- The project is intended for learning and demonstration, not financial advice.

