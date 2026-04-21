import { useCallback, useEffect, useState } from "react";
import { historyRequest } from "../api/api";
import "../styles/history.css";

export default function History() {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await historyRequest();
      setRows(Array.isArray(data.data) ? data.data : []);
    } catch (err) {
      setRows([]);
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Could not load history."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="page-inner">
      <div className="history-header">
        <div>
          <h2 className="page-heading">History</h2>
          <p className="page-lead">Predictions saved by the backend to CSV.</p>
        </div>
        <button type="button" className="btn btn-secondary" onClick={load} disabled={loading}>
          {loading ? "Loading…" : "Refresh"}
        </button>
      </div>

      {error ? <div className="alert alert-error">{error}</div> : null}

      <div className="panel table-wrap">
        {loading && !rows.length ? (
          <p className="empty-state">Loading…</p>
        ) : !rows.length ? (
          <p className="empty-state">No predictions yet. Run a prediction from the Predict page.</p>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Time</th>
                <th>Symbol</th>
                <th>Close</th>
                <th>News</th>
                <th>Social</th>
                <th>Outcome</th>
                <th>Confidence</th>
              </tr>
            </thead>
            <tbody>
              {[...rows].reverse().map((r, i) => (
                <tr key={`${r.Timestamp}-${i}`}>
                  <td>{r.Timestamp}</td>
                  <td>{r.Symbol}</td>
                  <td>{r.Close}</td>
                  <td>{r.News_Score}</td>
                  <td>{r.Social_Score}</td>
                  <td>
                    <span
                      className={
                        r.Movement === "Rise" ? "pill-rise" : "pill-decline"
                      }
                    >
                      {r.Movement}
                    </span>
                  </td>
                  <td>{r.Confidence}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
