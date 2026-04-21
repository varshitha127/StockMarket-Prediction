import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Card from "../components/Card";
import { historyRequest, trainModelRequest } from "../api/api";
import "../styles/dashboard.css";

export default function Dashboard() {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [trainLoading, setTrainLoading] = useState(false);
  const [trainMsg, setTrainMsg] = useState(null);
  const [trainErr, setTrainErr] = useState(null);

  const loadHistory = useCallback(async () => {
    setLoading(true);
    try {
      const { data } = await historyRequest();
      setRows(Array.isArray(data.data) ? data.data : []);
    } catch {
      setRows([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const rises = rows.filter((r) => r.Movement === "Rise").length;
  const declines = rows.filter((r) => r.Movement === "Decline").length;
  const last = rows.length ? rows[rows.length - 1] : null;

  async function handleTrain() {
    setTrainErr(null);
    setTrainMsg(null);
    setTrainLoading(true);
    try {
      const { data } = await trainModelRequest();
      setTrainMsg(
        data.metrics
          ? `Trained ${data.metrics.stocks_trained || 0} stock models. Overall test accuracy: ${(
              (data.metrics.overall_accuracy || 0) * 100
            ).toFixed(2)}%`
          : "Training finished."
      );
    } catch (err) {
      const detail = err.response?.data?.detail;
      setTrainErr(
        typeof detail === "string"
          ? detail
          : err.message || "Training failed."
      );
    } finally {
      setTrainLoading(false);
    }
  }

  return (
    <div className="page-inner">
      <h2 className="page-heading">Dashboard</h2>
      <p className="page-lead">
        Overview of saved predictions. Train the model after updating the dataset.
      </p>

      <div className="stat-grid">
        <Card
          title="Total predictions"
          value={loading ? "…" : String(rows.length)}
          subtitle="Rows in history CSV"
        />
        <Card title="Rise" value={loading ? "…" : String(rises)} subtitle="Predicted up" />
        <Card
          title="Decline"
          value={loading ? "…" : String(declines)}
          subtitle="Predicted down"
        />
        <Card
          title="Last symbol"
          value={last ? last.Symbol : "—"}
          subtitle={last ? last.Movement : "No history yet"}
        />
      </div>

      <div className="panel dashboard-actions">
        <h3 className="panel-title">Actions</h3>
        <div className="quick-links">
          <Link to="/predict">Go to Predict</Link>
          <Link to="/history">View History</Link>
        </div>
        <div className="train-row">
          <button
            type="button"
            className="btn btn-secondary"
            onClick={handleTrain}
            disabled={trainLoading}
          >
            {trainLoading ? "Training…" : "Train model (API)"}
          </button>
          <span className="train-note">
            Runs backend training; may take a minute.
          </span>
        </div>
        {trainErr ? <div className="alert alert-error">{trainErr}</div> : null}
        {trainMsg ? <div className="alert alert-success">{trainMsg}</div> : null}
      </div>
    </div>
  );
}
