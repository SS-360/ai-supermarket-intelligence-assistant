import React, { useEffect, useState } from "react";
import { ErrorBanner, LoadingState, SuccessBanner } from "../../components/LoadingAndEmpty";
import { api, getApiErrorMessage } from "../../services/api";

export default function AdminExpiryPage() {
  const [batches, setBatches] = useState([]);
  const [products, setProducts] = useState([]);
  const [statusFilter, setStatusFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [form, setForm] = useState({
    product_id: "",
    batch_number: "",
    quantity: 20,
    expiry_date: "",
  });

  const loadData = async (statusVal = statusFilter) => {
    setLoading(true);
    setError("");
    try {
      const [bRes, pRes] = await Promise.all([
        api.get("/batches", { params: { expiry_status: statusVal === "all" ? undefined : statusVal } }),
        api.get("/products", { params: { page_size: 200 } }),
      ]);
      setBatches(bRes.data);
      setProducts(pRes.data.items);
      if (!form.product_id && pRes.data.items.length > 0) {
        setForm((prev) => ({ ...prev, product_id: pRes.data.items[0].id }));
      }
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to load batch expiry data."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData(statusFilter);
  }, [statusFilter]);

  const handleAddBatch = async (e) => {
    e.preventDefault();
    setError("");
    setMsg("");
    try {
      await api.post("/batches", {
        product_id: Number(form.product_id),
        batch_number: form.batch_number,
        quantity: Number(form.quantity),
        expiry_date: form.expiry_date,
      });
      setMsg(`Batch ${form.batch_number} added.`);
      setForm((prev) => ({ ...prev, batch_number: "", quantity: 20, expiry_date: "" }));
      loadData(statusFilter);
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to add batch."));
    }
  };

  const handleWriteoff = async (batch) => {
    setError("");
    setMsg("");
    try {
      const { data } = await api.post(`/batches/${batch.id}/writeoff`);
      setMsg(data.message);
      loadData(statusFilter);
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not write off batch."));
    }
  };

  return (
    <div>
      <div className="section-header">
        <div>
          <h1>Expiry & Batch Tracking (FEFO)</h1>
          <p className="section-subtitle">
            Expired batches are automatically excluded from sellable inventory and blocked from checkout.
          </p>
        </div>
        <select
          className="form-control"
          style={{ width: "auto" }}
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
        >
          <option value="all">All Active Batches</option>
          <option value="expired">Expired Only</option>
          <option value="expiring_soon">Expiring Soon (&le; 14 days)</option>
          <option value="healthy">Healthy Stock</option>
        </select>
      </div>

      <ErrorBanner message={error} />
      <SuccessBanner message={msg} />

      <form className="card" onSubmit={handleAddBatch} style={{ marginBottom: "1.5rem" }}>
        <h3>Receive New Product Batch</h3>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "0.75rem", alignItems: "end" }}>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label">Product</label>
            <select
              className="form-control"
              value={form.product_id}
              onChange={(e) => setForm({ ...form, product_id: e.target.value })}
            >
              {products.map((p) => (
                <option key={p.id} value={p.id}>{p.sku} - {p.name}</option>
              ))}
            </select>
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label">Batch Number</label>
            <input
              type="text"
              required
              className="form-control"
              placeholder="e.g. B-2026-12A"
              value={form.batch_number}
              onChange={(e) => setForm({ ...form, batch_number: e.target.value })}
            />
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label">Quantity</label>
            <input
              type="number"
              min="1"
              required
              className="form-control"
              value={form.quantity}
              onChange={(e) => setForm({ ...form, quantity: e.target.value })}
            />
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label">Expiry Date</label>
            <input
              type="date"
              required
              className="form-control"
              value={form.expiry_date}
              onChange={(e) => setForm({ ...form, expiry_date: e.target.value })}
            />
          </div>
          <button type="submit" className="btn btn-primary">Add Batch</button>
        </div>
      </form>

      {loading ? (
        <LoadingState message="Loading batches..." />
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Batch #</th>
                <th>Product</th>
                <th>Remaining Qty</th>
                <th>Expiry Date</th>
                <th>Days Remaining</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {batches.map((b) => (
                <tr key={b.id}>
                  <td><code>{b.batch_number}</code></td>
                  <td>
                    <strong>{b.product_name}</strong>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-subtle)" }}>{b.sku}</div>
                  </td>
                  <td>{b.quantity}</td>
                  <td>{b.expiry_date}</td>
                  <td>{b.days_to_expiry}</td>
                  <td>
                    {b.expiry_status === "expired" ? (
                      <span className="badge badge-danger">Expired (Excluded)</span>
                    ) : b.expiry_status === "expiring_soon" ? (
                      <span className="badge badge-warning">Expiring Soon</span>
                    ) : (
                      <span className="badge badge-success">Healthy</span>
                    )}
                  </td>
                  <td>
                    {b.expiry_status !== "healthy" && (
                      <button
                        type="button"
                        className="btn btn-danger btn-sm"
                        onClick={() => handleWriteoff(b)}
                      >
                        Write Off
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
