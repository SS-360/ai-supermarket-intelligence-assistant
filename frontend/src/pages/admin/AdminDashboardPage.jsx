import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ErrorBanner, LoadingState, SuccessBanner } from "../../components/LoadingAndEmpty";
import { DataSourceBadge, SeverityBadge } from "../../components/StatusBadge";
import { api, getApiErrorMessage } from "../../services/api";

export default function AdminDashboardPage() {
  const [dataSource, setDataSource] = useState("all");
  const [overview, setOverview] = useState(null);
  const [salesSeries, setSalesSeries] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  const loadData = async (scope = dataSource) => {
    setLoading(true);
    setError("");
    try {
      const dsParam = scope === "all" ? undefined : scope;
      const [ovRes, salesRes, alertRes] = await Promise.all([
        api.get("/analytics/overview", { params: { data_source: dsParam } }),
        api.get("/analytics/sales", { params: { granularity: "daily", days: 30, data_source: dsParam } }),
        api.get("/alerts", { params: { status: "active" } }),
      ]);
      setOverview(ovRes.data);
      setSalesSeries(salesRes.data.series || []);
      setAlerts(alertRes.data || []);
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to load admin overview."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData(dataSource);
  }, [dataSource]);

  const handleResolveAlert = async (alertId) => {
    setMsg("");
    try {
      await api.post(`/alerts/${alertId}/resolve`);
      setAlerts((prev) => prev.filter((a) => a.id !== alertId));
      setMsg("Alert marked as resolved.");
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not resolve alert."));
    }
  };

  if (loading && !overview) return <LoadingState message="Loading manager dashboard..." />;

  const kpis = overview
    ? [
        { label: "Total Products", value: overview.total_products },
        { label: "Categories", value: overview.total_categories },
        { label: "Total Sales", value: overview.total_sales },
        { label: "Total Revenue", value: `Rs.${overview.total_revenue.toLocaleString("en-IN")}` },
        { label: "Available Non-Expired Stock", value: overview.available_stock },
        { label: "Low-Stock Products", value: overview.low_stock_products, warn: overview.low_stock_products > 0 },
        { label: "Expiring Products", value: overview.expiring_products, warn: overview.expiring_products > 0 },
        { label: "Expired Batches Blocked", value: overview.expired_batches, danger: overview.expired_batches > 0 },
      ]
    : [];

  return (
    <div>
      <div className="section-header">
        <div>
          <h1>Store Manager Dashboard</h1>
          <p className="section-subtitle">
            Real-time inventory health, automated alerts, revenue trends, and demo vs. real data separation
          </p>
        </div>
        <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
          <label className="form-label" style={{ margin: 0 }} htmlFor="ov-scope">Data Scope:</label>
          <select
            id="ov-scope"
            className="form-control"
            style={{ width: "auto" }}
            value={dataSource}
            onChange={(e) => setDataSource(e.target.value)}
          >
            <option value="all">All (Real + Demo)</option>
            <option value="real">Real Store Data Only</option>
            <option value="demo">Demo Dataset Only</option>
          </select>
        </div>
      </div>

      {overview?.data_separation && (
        <div className="alert-box alert-info">
          <strong>Data Separation Active:</strong> Real Supermarket Records ({overview.data_separation.real_products} products,{" "}
          {overview.data_separation.real_sales} sales) • Synthetic Demo Records ({overview.data_separation.demo_products} products,{" "}
          {overview.data_separation.demo_sales} sales). Demo rows are never presented as genuine store transactions.
        </div>
      )}

      <ErrorBanner message={error} />
      <SuccessBanner message={msg} />

      <div className="grid-kpis" style={{ marginBottom: "1.5rem" }}>
        {kpis.map((k) => (
          <div key={k.label} className="card">
            <div style={{ fontSize: "0.8rem", color: "var(--text-subtle)", fontWeight: 600 }}>{k.label}</div>
            <div
              style={{
                fontSize: "1.6rem",
                fontWeight: 800,
                marginTop: "0.3rem",
                color: k.danger ? "var(--danger)" : k.warn ? "var(--accent)" : "var(--text)",
              }}
            >
              {k.value}
            </div>
          </div>
        ))}
      </div>

      <div className="grid-2" style={{ marginBottom: "1.5rem", alignItems: "start" }}>
        <div className="card">
          <div className="section-header" style={{ marginBottom: "0.8rem" }}>
            <h3>Daily Revenue (Last 30 Days)</h3>
            <Link to="/admin/sales" className="btn btn-secondary btn-sm">Full Analytics</Link>
          </div>
          {salesSeries.length === 0 ? (
            <p style={{ color: "var(--text-muted)" }}>No sales recorded for selected scope.</p>
          ) : (
            <div style={{ width: "100%", height: 270 }}>
              <ResponsiveContainer>
                <AreaChart data={salesSeries}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Area type="monotone" dataKey="revenue" stroke="#0f766e" fill="#ccfbf1" strokeWidth={2} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="card">
          <div className="section-header" style={{ marginBottom: "0.8rem" }}>
            <h3>Active Low-Stock & Expiry Alerts ({alerts.length})</h3>
            <Link to="/admin/ai-ml" className="btn btn-secondary btn-sm">Manage All</Link>
          </div>
          {alerts.length === 0 ? (
            <p style={{ color: "var(--text-muted)" }}>All active alerts resolved.</p>
          ) : (
            <div style={{ display: "grid", gap: "0.65rem", maxHeight: "270px", overflowY: "auto" }}>
              {alerts.slice(0, 8).map((a) => (
                <div
                  key={a.id}
                  style={{
                    border: "1px solid var(--border)",
                    borderRadius: "var(--radius-sm)",
                    padding: "0.65rem",
                    display: "flex",
                    justifyContent: "space-between",
                    gap: "0.75rem",
                    alignItems: "center",
                  }}
                >
                  <div>
                    <div style={{ display: "flex", gap: "0.4rem", alignItems: "center", marginBottom: "0.2rem" }}>
                      <SeverityBadge severity={a.severity} />
                      <span className="badge badge-neutral">{a.alert_type}</span>
                    </div>
                    <div style={{ fontSize: "0.84rem" }}>{a.message}</div>
                  </div>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() => handleResolveAlert(a.id)}
                  >
                    Resolve
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="card">
        <div className="section-header" style={{ marginBottom: "0.8rem" }}>
          <h3>Recent Transactions</h3>
          <Link to="/admin/sales" className="btn btn-secondary btn-sm">View All Sales</Link>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Transaction Code</th>
                <th>Date</th>
                <th>Channel</th>
                <th>Payment</th>
                <th>Items</th>
                <th>Total</th>
                <th>Source</th>
              </tr>
            </thead>
            <tbody>
              {(overview?.recent_transactions || []).map((tx) => (
                <tr key={tx.id}>
                  <td><code>{tx.transaction_code}</code></td>
                  <td>{new Date(tx.sale_date).toLocaleString()}</td>
                  <td>{tx.channel}</td>
                  <td>{tx.payment_method}</td>
                  <td>{tx.total_items}</td>
                  <td><strong>Rs.{tx.total_amount.toFixed(2)}</strong></td>
                  <td><DataSourceBadge source={tx.data_source} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
