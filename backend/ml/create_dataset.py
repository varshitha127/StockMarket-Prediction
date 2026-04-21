from pathlib import Path
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus
from urllib.request import urlopen
import time
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
import yfinance as yf
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

# -----------------------------
# SETTINGS
# -----------------------------
STOCKS = [
    "INFY.NS",
    "RELIANCE.NS",
    "TCS.NS",
    "HDFCBANK.NS",
    "ICICIBANK.NS",
]

START_DATE = "2023-01-01"
END_DATE = "2026-04-01"

BASE_DIR = Path(__file__).resolve().parents[2]
DATASET_DIR = BASE_DIR / "dataset"
OUTPUT_FILE = DATASET_DIR / "merged_stock_data.csv"

SYMBOL_TO_COMPANY = {
    "INFY.NS": "Infosys",
    "RELIANCE.NS": "Reliance Industries",
    "TCS.NS": "Tata Consultancy Services",
    "HDFCBANK.NS": "HDFC Bank",
    "ICICIBANK.NS": "ICICI Bank",
}


# -----------------------------
# SENTIMENT HELPERS
# -----------------------------
def month_ranges(start_date: str, end_date: str):
    """Yield (month_start, month_end) date pairs."""
    start = datetime.strptime(start_date, "%Y-%m-%d").date().replace(day=1)
    end = datetime.strptime(end_date, "%Y-%m-%d").date()

    current = start
    while current <= end:
        if current.month == 12:
            next_month = current.replace(year=current.year + 1, month=1, day=1)
        else:
            next_month = current.replace(month=current.month + 1, day=1)
        yield current, min(next_month - timedelta(days=1), end)
        current = next_month


def fetch_google_rss_articles(query: str, start_dt, end_dt):
    """Fetch dated headlines from Google News RSS for a time window."""
    start_str = start_dt.strftime("%Y-%m-%d")
    end_str = (end_dt + timedelta(days=1)).strftime("%Y-%m-%d")
    full_query = f"{query} after:{start_str} before:{end_str}"
    url = (
        "https://news.google.com/rss/search?"
        f"q={quote_plus(full_query)}&hl=en-IN&gl=IN&ceid=IN:en"
    )

    for attempt in range(3):
        try:
            with urlopen(url, timeout=20) as response:
                xml_data = response.read()
            break
        except Exception:
            if attempt == 2:
                return []
            time.sleep(1.2 * (attempt + 1))
    else:
        return []

    root = ET.fromstring(xml_data)
    items = root.findall("./channel/item")
    articles = []
    for item in items:
        title = item.findtext("title") or ""
        description = item.findtext("description") or ""
        pub_date_raw = item.findtext("pubDate")
        if not pub_date_raw:
            continue
        try:
            pub_dt = parsedate_to_datetime(pub_date_raw).date()
        except Exception:
            continue
        articles.append(
            {
                "date": pub_dt,
                "text": f"{title}. {description}",
            }
        )
    return articles


def build_daily_sentiment(company_name: str, trading_dates: pd.Series, social: bool = False):
    """Build per-day sentiment scores from real headline text."""
    analyzer = SentimentIntensityAnalyzer()
    score_map = {}
    count_map = {}

    if social:
        base_query = (
            f'"{company_name}" (twitter OR reddit OR stocktwits OR social media) stock'
        )
    else:
        base_query = f'"{company_name}" stock market India'

    for start_dt, end_dt in month_ranges(START_DATE, END_DATE):
        articles = fetch_google_rss_articles(base_query, start_dt, end_dt)
        for article in articles:
            score = analyzer.polarity_scores(article["text"])["compound"]
            d = article["date"]
            score_map[d] = score_map.get(d, 0.0) + score
            count_map[d] = count_map.get(d, 0) + 1
        time.sleep(0.2)

    series_data = {}
    for d, total in score_map.items():
        series_data[d] = round(total / max(count_map[d], 1), 4)

    daily_scores = pd.Series(series_data, dtype=float)
    trading_idx = pd.to_datetime(trading_dates).dt.date
    aligned = daily_scores.reindex(trading_idx).ffill().fillna(0.0)
    return aligned.values


# -----------------------------
# CREATE LABELS
# -----------------------------
def create_labels(close_prices):
    """
    Tomorrow close > today close = 1.
    Else = 0.
    """
    labels = []

    for i in range(len(close_prices) - 1):
        if close_prices[i + 1] > close_prices[i]:
            labels.append(1)
        else:
            labels.append(0)

    labels.append(np.nan)
    return labels


# -----------------------------
# MAIN DATA COLLECTION
# -----------------------------
def create_dataset():
    all_data = []

    DATASET_DIR.mkdir(parents=True, exist_ok=True)

    for symbol in STOCKS:
        print(f"Downloading {symbol} ...")

        df = yf.download(
            symbol,
            start=START_DATE,
            end=END_DATE,
            progress=False,
            auto_adjust=False,
        )

        if df.empty:
            print(f"No data for {symbol}")
            continue

        # Newer yfinance versions can return MultiIndex columns.
        # Flattening keeps only the price field names (Open/High/Low/Close/Volume).
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        df.reset_index(inplace=True)

        # Keep needed columns
        df = df[["Date", "Open", "High", "Low", "Close", "Volume"]]

        # Add symbol
        df["Symbol"] = symbol

        # Add real sentiment signals from headline text.
        company_name = SYMBOL_TO_COMPANY.get(symbol, symbol.replace(".NS", ""))
        print(f"Collecting news sentiment for {company_name} ...")
        df["News_Score"] = build_daily_sentiment(company_name, df["Date"], social=False)
        print(f"Collecting social sentiment for {company_name} ...")
        df["Social_Score"] = build_daily_sentiment(company_name, df["Date"], social=True)

        # Add Label
        df["Label"] = create_labels(df["Close"].values)

        # Remove last row with NaN label
        df.dropna(inplace=True)

        all_data.append(df)

    if not all_data:
        raise ValueError("No stock data downloaded. Dataset was not created.")

    # Merge all stocks
    final_df = pd.concat(all_data, ignore_index=True)

    # Reorder columns
    final_df = final_df[
        [
            "Date",
            "Symbol",
            "Open",
            "High",
            "Low",
            "Close",
            "Volume",
            "News_Score",
            "Social_Score",
            "Label",
        ]
    ]

    # Save CSV
    final_df.to_csv(OUTPUT_FILE, index=False)

    print("\nDataset created successfully!")
    print(f"Saved as {OUTPUT_FILE}")
    print(final_df.head())


if __name__ == "__main__":
    create_dataset()
