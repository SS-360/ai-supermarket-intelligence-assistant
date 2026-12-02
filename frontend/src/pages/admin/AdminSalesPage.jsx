import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ErrorBanner, LoadingState, SuccessBanner } from "../../components/LoadingAndEmpty";
import { DataSourceBadge } from "../../components/StatusBadge";
import { api, getApiErrorMessage } from "../../services/api";

export default function AdminSalesPage() {
  const [granularity, setGranularity] = useState("daily");
  const [days, setDays] = useState(30);
  const [dataSource, setDataSource] = useState("all");
  const [analytics, setAnalytics] = useState(null);
  const [sales, setSales] = useState([]);
  const [products, setProducts] = useState([]);
  const [posForm, setPosForm] = useState({ product_id: "", quantity: 1, payment_method: "UPI" });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  const loadData = async () => {
    setLoading(true);
    setError("");
    try {
      const ds = dataSource === "all" ? undefined : dataSource;
      const [aRes, sRes, pRes] = await Promise.all([
        api.get("/analytics/sales", { params: { granularity, days, data_source: ds } }),
        api.get("/sales", { params: { days, data_source: ds, limit: 40 } }),
        api.get("/products", { params: { in_stock_only: true, page_size: 150 } }),
      ]);
      setAnalytics(aRes.data);
      setSales(sRes.data);
      setProducts(pRes.data.items);
      if (!posForm.product_id && pRes.data.items.length > 0) {
        setPosForm((prev) => ({ ...prev, product_id: pRes.data.items[0].id }));
      }
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to load sales analytics."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [granularity, days, dataSource]);

  const handleRecordPosSale = async (e) => {
    e.preventDefault();
    setError("");
    setMsg("");
    try {
      const { data } = await api.post("/sales", {
        items: [{ product_id: Number(posForm.product_id), quantity: Number(posForm.quantity) }],
        payment_method: posForm.payment_method,
        channel: "in_store_pos",
        data_source: "real",
      });
      setMsg(`POS Sale recorded: ${data.transaction_code} (Rs.${data.total_amount.toFixed(2)})`);
      loadData();
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to record POS sale."));
    }
  };

  return (
    <div>
      <div className="section-header">
        <div>
          <h1>Sales History & Revenue Analytics</h1>
          <p className="section-subtitle">
            Daily, weekly, and monthly revenue breakdowns, top-performing products, and POS billing entry
          </p>
        </div>
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
          <select className="form-control" style={{ width: "auto" }} value={granularity} onChange={(e) => setGranularity(e.target.value)}>
            <option value="daily">Daily</option>
            <option value="weekly">Weekly</option>
            <option value="monthly">Monthly</option>
          </select>
          <select className="form-control" style={{ width: "auto" }} value={days} onChange={(e) => setDays(Number(e.target.value))}>
            <option value={14}>Last 14 Days</option>
            <option value={30}>Last 30 Days</option>
            <option value={90}>Last 90 Days</option>
            <option value={180}>Last 180 Days</option>
          </select>
          <select className="form-control" style={{ width: "auto" }} value={dataSource} onChange={(e) => setDataSource(e.target.value)}>
            <option value="all">All Sources</option>
            <option value="real">Real Data Only</option>
            <option value="demo">Demo Data Only</option>
          </select>
        </div>
      </div>

      <ErrorBanner message={error} />
      <SuccessBanner message={msg} />

      <form className="card" onSubmit={handleRecordPosSale} style={{ marginBottom: "1.5rem" }}>
        <h3>Record New Real POS Sale (Deducts Stock FEFO)</h3>
        <div style={{ display: "grid", gridTemplateColumns: "2fr 1fr 1fr auto", gap: "0.75rem", alignItems: "end" }}>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label">Product</label>
            <select
              className="form-control"
              value={posForm.product_id}
              onChange={(e) => setPosForm({ ...posForm, product_id: e.target.value })}
            >
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} (Rs.{p.discounted_price} | Stock: {p.available_quantity})
                </option>
              ))}
            </select>
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label">Quantity</label>
            <input
              type="number"
              min="1"
              className="form-control"
              value={posForm.quantity}
              onChange={(e) => setPosForm({ ...posForm, quantity: e.target.value })}
            />
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label">Payment</label>
            <select
              className="form-control"
              value={posForm.payment_method}
              onChange={(e) => setPosForm({ ...posForm, payment_method: e.target.value })}
            >
              <option value="UPI">UPI</option>
              <option value="Card">Card</option>
              <option value="Cash">Cash</option>
            </select>
          </div>
          <button type="submit" className="btn btn-primary">Record Sale</button>
        </div>
      </form>

      {loading ? (
        <LoadingState message="Analyzing sales data..." />
      ) : (
        <>
          <div className="grid-2" style={{ marginBottom: "1.5rem" }}>
            <div className="card">
              <h3>Revenue Trend ({granularity})</h3>
              <div style={{ width: "100%", height: 280 }}>
                <ResponsiveContainer>
                  <BarChart data={analytics?.series || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="revenue" fill="#0f766e" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card">
              <h3>Revenue by Category</h3>
              <div style={{ width: "100%", height: 280 }}>
                <ResponsiveContainer>
                  <BarChart data={analytics?.category_breakdown || []} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis type="number" tick={{ fontSize: 11 }} />
                    <YAxis dataKey="category" type="category" width={140} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="revenue" fill="#d97706" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="card" style={{ marginBottom: "1.5rem" }}>
            <h3>Top Selling Products</h3>
            <div className="table-wrap" style={{ marginTop: "0.75rem" }}>
              <table>
                <thead>
                  <tr>
                    <th>SKU</th>
                    <th>Product</th>
                    <th>Category</th>
                    <th>Units Sold</th>
                    <th>Revenue</th>
                    <th>Source</th>
                  </tr>
                </thead>
                <tbody>
                  {(analytics?.top_products || []).map((tp) => (
                    <tr key={tp.product_id}>
                      <td><code>{tp.sku}</code></td>
                      <td><strong>{tp.name}</strong></td>
                      <td>{tp.category_name}</td>
                      <td>{tp.units_sold}</td>
                      <td><strong>Rs.{tp.revenue.toFixed(2)}</strong></td>
                      <td><DataSourceBadge source={tp.data_source} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="card">
            <h3>Recent Sales Transactions</h3>
            <div className="table-wrap" style={{ marginTop: "0.75rem" }}>
              <table>
                <thead>
                  <tr>
                    <th>Transaction Code</th>
                    <th>Date</th>
                    <th>Items</th>
                    <th>Total Amount</th>
                    <th>Payment / Channel</th>
                    <th>Source</th>
                  </tr>
                </thead>
                <tbody>
                  {sales.map((s) => (
                    <tr key={s.id}>
                      <td><code>{s.transaction_code}</code></td>
                      <td>{new Date(s.sale_date).toLocaleString()}</td>
                      <td>{s.total_items}</td>
                      <td><strong>Rs.{s.total_amount.toFixed(2)}</strong></td>
                      <td>{s.payment_method} ({s.channel})</td>
                      <td><DataSourceBadge source={s.data_source} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
