import { useState } from "react";
import { predictRequest } from "../api/api";
import { STOCK_SYMBOLS } from "../constants/stocks";
import "../styles/predict.css";

const initialForm = {
  symbol: STOCK_SYMBOLS[0],
  open: "",
  high: "",
  low: "",
  close: "",
  volume: "",
  news_score: "0",
  social_score: "0",
};

export default function Predict() {
  const [form, setForm] = useState(initialForm);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  function updateField(name, value) {
    setForm((f) => ({ ...f, [name]: value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setResult(null);
    setLoading(true);
    const payload = {
      symbol: form.symbol,
      open: Number(form.open),
      high: Number(form.high),
      low: Number(form.low),
      close: Number(form.close),
      volume: Number(form.volume),
      news_score: Number(form.news_score),
      social_score: Number(form.social_score),
    };
    try {
      const { data } = await predictRequest(payload);
      setResult(data.result);
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(
        typeof detail === "string"
          ? detail
          : err.message || "Prediction failed."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page-inner">
      <h2 className="page-heading">Predict</h2>
      <p className="page-lead">
        Enter today’s OHLCV and sentiment scores. The backend returns Rise or Decline
        for the trained horizon (usually next day).
      </p>

      <div className="panel">
        {error ? <div className="alert alert-error">{error}</div> : null}
        <form onSubmit={handleSubmit}>
          <div className="form-grid">
            <div className="form-field">
              <label htmlFor="symbol">Symbol</label>
              <select
                id="symbol"
                value={form.symbol}
                onChange={(e) => updateField("symbol", e.target.value)}
              >
                {STOCK_SYMBOLS.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
            <div className="form-field">
              <label htmlFor="open">Open</label>
              <input
                id="open"
                type="number"
                step="any"
                min="0"
                required
                value={form.open}
                onChange={(e) => updateField("open", e.target.value)}
              />
            </div>
            <div className="form-field">
              <label htmlFor="high">High</label>
              <input
                id="high"
                type="number"
                step="any"
                min="0"
                required
                value={form.high}
                onChange={(e) => updateField("high", e.target.value)}
              />
            </div>
            <div className="form-field">
              <label htmlFor="low">Low</label>
              <input
                id="low"
                type="number"
                step="any"
                min="0"
                required
                value={form.low}
                onChange={(e) => updateField("low", e.target.value)}
              />
            </div>
            <div className="form-field">
              <label htmlFor="close">Close</label>
              <input
                id="close"
                type="number"
                step="any"
                min="0"
                required
                value={form.close}
                onChange={(e) => updateField("close", e.target.value)}
              />
            </div>
            <div className="form-field">
              <label htmlFor="volume">Volume</label>
              <input
                id="volume"
                type="number"
                step="1"
                min="0"
                required
                value={form.volume}
                onChange={(e) => updateField("volume", e.target.value)}
              />
            </div>
            <div className="form-field">
              <label htmlFor="news_score">News score (−1 to 1)</label>
              <input
                id="news_score"
                type="number"
                step="0.01"
                min="-1"
                max="1"
                required
                value={form.news_score}
                onChange={(e) => updateField("news_score", e.target.value)}
              />
            </div>
            <div className="form-field">
              <label htmlFor="social_score">Social score (−1 to 1)</label>
              <input
                id="social_score"
                type="number"
                step="0.01"
                min="-1"
                max="1"
                required
                value={form.social_score}
                onChange={(e) => updateField("social_score", e.target.value)}
              />
            </div>
          </div>
          <button type="submit" className="btn btn-primary predict-submit" disabled={loading}>
            {loading ? "Predicting…" : "Predict"}
          </button>
        </form>

        {result ? (
          <div
            className={`result-badge ${
              result.movement === "Rise" ? "result-rise" : "result-decline"
            }`}
          >
            {result.movement === "Rise" ? "Rise" : "Decline"}
            <span className="result-meta">
              · confidence {(result.confidence * 100).toFixed(1)}% · horizon{" "}
              {result.horizon_days}d
            </span>
          </div>
        ) : null}
      </div>
    </div>
  );
}
