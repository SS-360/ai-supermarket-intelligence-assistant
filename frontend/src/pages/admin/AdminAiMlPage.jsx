import React, { useEffect, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ErrorBanner, LoadingState, SuccessBanner } from "../../components/LoadingAndEmpty";
import { SeverityBadge } from "../../components/StatusBadge";
import { api, getApiErrorMessage } from "../../services/api";

export default function AdminAiMlPage() {
  const [products, setProducts] = useState([]);
  const [selectedProductId, setSelectedProductId] = useState("");
  const [forecastData, setForecastData] = useState(null);
  const [aprioriRules, setAprioriRules] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [loadingForecast, setLoadingForecast] = useState(false);
  const [busyAction, setBusyAction] = useState(false);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  const loadBase = async () => {
    setError("");
    try {
      const [pRes, rRes, aRes] = await Promise.all([
        api.get("/products", { params: { sort_by: "popularity", page_size: 150 } }),
        api.get("/recommendations/rules", { params: { limit: 40 } }),
        api.get("/alerts", { params: { status: "active" } }),
      ]);
      const items = pRes.data.items || [];
      setProducts(items);
      setAprioriRules(rRes.data || []);
      setAlerts(aRes.data || []);
      if (items.length > 0 && !selectedProductId) {
        setSelectedProductId(String(items[0].id));
      }
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to load AI/ML workspace."));
    }
  };

  useEffect(() => {
    loadBase();
  }, []);

  const loadForecastForProduct = async (pid, retrain = false) => {
    if (!pid) return;
    setLoadingForecast(true);
    setError("");
    try {
      const { data } = await api.get(`/forecasts/${pid}`, {
        params: { horizon_days: 14, retrain },
      });
      setForecastData(data);
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to compute forecast."));
    } finally {
      setLoadingForecast(false);
    }
  };

  useEffect(() => {
    if (selectedProductId) {
      loadForecastForProduct(selectedProductId, false);
    }
  }, [selectedProductId]);

  const handleRetrainProduct = async () => {
    setBusyAction(true);
    setMsg("");
    await loadForecastForProduct(selectedProductId, true);
    setMsg("Model retrained and evaluated on chronological test split.");
    setBusyAction(false);
  };

  const handleRecomputeApriori = async () => {
    setBusyAction(true);
    setError("");
    setMsg("");
    try {
      const { data } = await api.post("/recommendations/recompute", null, {
        params: { data_source: "demo" },
      });
      setMsg(
        `Apriori completed: ${data.transactions_analyzed} baskets -> ${data.rules_saved} association rules saved.`
      );
      const rRes = await api.get("/recommendations/rules", { params: { limit: 40 } });
      setAprioriRules(rRes.data || []);
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to recompute Apriori rules."));
    } finally {
      setBusyAction(false);
    }
  };

  const handleResolveAlert = async (alertId) => {
    try {
      await api.post(`/alerts/${alertId}/resolve`);
      setAlerts((prev) => prev.filter((a) => a.id !== alertId));
      setMsg("Alert resolved.");
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to resolve alert."));
    }
  };

  // Merge recent actuals + 14-day forecast into one timeline chart
  const combinedChartData = forecastData
    ? [
        ...(forecastData.recent_actuals || []).map((a) => ({
          date: a.date,
          actual: a.actual,
          predicted: null,
        })),
        ...(forecastData.forecasts || []).map((f) => ({
          date: f.forecast_date,
          actual: null,
          predicted: f.predicted_quantity,
          upper: f.upper_bound,
          lower: f.lower_bound,
        })),
      ]
    : [];

  return (
    <div>
      <h1>AI & Machine Learning Operations</h1>
      <p className="section-subtitle" style={{ marginBottom: "1.25rem" }}>
        XGBoost vs. Ridge Demand Forecasting (chronological backtest), Apriori Market Basket Rules, and Automated Alerts
      </p>

      <ErrorBanner message={error} />
      <SuccessBanner message={msg} />

      {/* 1. Demand Forecasting Section */}
      <div className="card" style={{ marginBottom: "1.5rem" }}>
        <div className="section-header" style={{ marginBottom: "1rem" }}>
          <div>
            <h2>Demand Forecasting</h2>
            <p className="section-subtitle">
              Chronological train/test split with RMSE, MAE, and zero-safe MAPE metrics
            </p>
          </div>
          <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", flexWrap: "wrap" }}>
            <select
              className="form-control"
              style={{ width: "260px" }}
              value={selectedProductId}
              onChange={(e) => setSelectedProductId(e.target.value)}
            >
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.sku} — {p.name}
                </option>
              ))}
            </select>
            <button
              type="button"
              className="btn btn-primary"
              disabled={busyAction || loadingForecast}
              onClick={handleRetrainProduct}
            >
              Retrain Model
            </button>
          </div>
        </div>

        {loadingForecast || !forecastData ? (
          <LoadingState message="Training / loading demand forecast..." />
        ) : (
          <>
            {forecastData.is_experimental && (
              <div className="alert-box alert-info">{forecastData.experimental_note}</div>
            )}

            <div className="grid-kpis" style={{ marginBottom: "1rem" }}>
              <div className="card" style={{ background: "var(--bg)" }}>
                <div style={{ fontSize: "0.78rem", color: "var(--text-subtle)" }}>Selected Model</div>
                <strong style={{ fontSize: "1.1rem" }}>{forecastData.model_name}</strong>
              </div>
              <div className="card" style={{ background: "var(--bg)" }}>
                <div style={{ fontSize: "0.78rem", color: "var(--text-subtle)" }}>14-Day Forecast Total</div>
                <strong style={{ fontSize: "1.25rem", color: "var(--primary)" }}>
                  {forecastData.total_predicted_demand} units
                </strong>
              </div>
              <div className="card" style={{ background: "var(--bg)" }}>
                <div style={{ fontSize: "0.78rem", color: "var(--text-subtle)" }}>RMSE / MAE</div>
                <strong style={{ fontSize: "1.1rem" }}>
                  {forecastData.metrics?.rmse ?? "N/A"} / {forecastData.metrics?.mae ?? "N/A"}
                </strong>
              </div>
              <div className="card" style={{ background: "var(--bg)" }}>
                <div style={{ fontSize: "0.78rem", color: "var(--text-subtle)" }}>MAPE (non-zero days)</div>
                <strong style={{ fontSize: "1.1rem" }}>
                  {forecastData.metrics?.mape !== null && forecastData.metrics?.mape !== undefined
                    ? `${forecastData.metrics.mape}%`
                    : "Experimental"}
                </strong>
              </div>
            </div>

            <div className="grid-2">
              <div>
                <h4>30-Day Actual Demand + 14-Day Forecast</h4>
                <div style={{ width: "100%", height: 270 }}>
                  <ResponsiveContainer>
                    <LineChart data={combinedChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend />
                      <Line type="monotone" dataKey="actual" name="Historical Actual" stroke="#2563eb" strokeWidth={2} dot={false} />
                      <Line type="monotone" dataKey="predicted" name="Forecasted Demand" stroke="#0f766e" strokeWidth={2.5} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div>
                <h4>Chronological Test Split: Actual vs Predicted</h4>
                {forecastData.validation_comparison?.length > 0 ? (
                  <div style={{ width: "100%", height: 270 }}>
                    <ResponsiveContainer>
                      <LineChart data={forecastData.validation_comparison}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Legend />
                        <Line type="monotone" dataKey="actual" name="Actual Test" stroke="#0f172a" strokeWidth={2} />
                        <Line type="monotone" dataKey="predicted" name="Model Pred" stroke="#d97706" strokeWidth={2} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                ) : (
                  <p style={{ color: "var(--text-muted)" }}>
                    Not enough historical data for holdout evaluation chart.
                  </p>
                )}
              </div>
            </div>
          </>
        )}
      </div>

      {/* 2. Apriori Recommendations */}
      <div className="card" style={{ marginBottom: "1.5rem" }}>
        <div className="section-header" style={{ marginBottom: "1rem" }}>
          <div>
            <h2>Market Basket Analysis (Apriori Rules)</h2>
            <p className="section-subtitle">
              Support, Confidence, and Lift mined strictly from real transaction baskets
            </p>
          </div>
          <button
            type="button"
            className="btn btn-primary btn-sm"
            disabled={busyAction}
            onClick={handleRecomputeApriori}
          >
            Re-Run Apriori Mining
          </button>
        </div>

        <div className="table-wrap" style={{ maxHeight: "340px", overflowY: "auto" }}>
          <table>
            <thead>
              <tr>
                <th>If Customer Buys (Antecedent)</th>
                <th>Recommend (Consequent)</th>
                <th>Support</th>
                <th>Confidence</th>
                <th>Lift</th>
              </tr>
            </thead>
            <tbody>
              {aprioriRules.map((r) => (
                <tr key={r.id}>
                  <td><strong>{r.antecedent_name}</strong></td>
                  <td><strong>{r.consequent_name}</strong></td>
                  <td>{(r.support * 100).toFixed(2)}%</td>
                  <td>{(r.confidence * 100).toFixed(1)}%</td>
                  <td><span className="badge badge-success">{r.lift.toFixed(2)}x</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* 3. Active Alerts */}
      <div className="card">
        <h3>Active Low-Stock & Expiry Alerts ({alerts.length})</h3>
        <div className="table-wrap" style={{ marginTop: "0.75rem" }}>
          <table>
            <thead>
              <tr>
                <th>Type</th>
                <th>Severity</th>
                <th>Product</th>
                <th>Message</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {alerts.map((a) => (
                <tr key={a.id}>
                  <td><span className="badge badge-neutral">{a.alert_type}</span></td>
                  <td><SeverityBadge severity={a.severity} /></td>
                  <td><strong>{a.product_name}</strong></td>
                  <td>{a.message}</td>
                  <td>
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => handleResolveAlert(a.id)}
                    >
                      Resolve
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
