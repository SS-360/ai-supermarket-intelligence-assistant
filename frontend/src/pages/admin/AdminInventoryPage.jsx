import React, { useEffect, useState } from "react";
import { ErrorBanner, LoadingState, SuccessBanner } from "../../components/LoadingAndEmpty";
import { DataSourceBadge, StockBadge } from "../../components/StatusBadge";
import { api, getApiErrorMessage } from "../../services/api";

export default function AdminInventoryPage() {
  const [items, setItems] = useState([]);
  const [movements, setMovements] = useState([]);
  const [lowOnly, setLowOnly] = useState(false);
  const [edits, setEdits] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  const loadData = async (onlyLow = lowOnly) => {
    setLoading(true);
    setError("");
    try {
      const [invRes, movRes] = await Promise.all([
        api.get("/inventory", { params: { low_stock_only: onlyLow } }),
        api.get("/inventory/movements", { params: { limit: 40 } }),
      ]);
      setItems(invRes.data);
      setMovements(movRes.data);
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to load inventory."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData(lowOnly);
  }, [lowOnly]);

  const handleSaveRow = async (item) => {
    setError("");
    setMsg("");
    const edit = edits[item.product_id] || {};
    try {
      await api.put(`/inventory/${item.product_id}`, {
        available_quantity: edit.qty !== undefined ? Number(edit.qty) : item.available_quantity,
        reorder_level: edit.reorder !== undefined ? Number(edit.reorder) : item.reorder_level,
        reference_note: "Admin dashboard stock update",
      });
      setMsg(`Updated stock for ${item.product_name}.`);
      loadData(lowOnly);
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to update inventory."));
    }
  };

  return (
    <div>
      <div className="section-header">
        <div>
          <h1>Inventory & Stock History</h1>
          <p className="section-subtitle">
            Track live non-expired stock quantities, adjust reorder thresholds, and audit stock movements
          </p>
        </div>
        <label style={{ display: "inline-flex", gap: "0.45rem", alignItems: "center" }}>
          <input
            type="checkbox"
            checked={lowOnly}
            onChange={(e) => setLowOnly(e.target.checked)}
          />
          Show Low Stock Only
        </label>
      </div>

      <ErrorBanner message={error} />
      <SuccessBanner message={msg} />

      {loading ? (
        <LoadingState message="Loading inventory..." />
      ) : (
        <>
          <div className="table-wrap" style={{ marginBottom: "1.75rem" }}>
            <table>
              <thead>
                <tr>
                  <th>SKU</th>
                  <th>Product</th>
                  <th>Status</th>
                  <th>Available Stock</th>
                  <th>Reorder Level</th>
                  <th>Source</th>
                  <th>Save</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => {
                  const rowEdit = edits[item.product_id] || {};
                  return (
                    <tr key={item.product_id}>
                      <td><code>{item.sku}</code></td>
                      <td>
                        <strong>{item.product_name}</strong>
                        <div style={{ fontSize: "0.78rem", color: "var(--text-subtle)" }}>{item.category_name}</div>
                      </td>
                      <td><StockBadge available={item.available_quantity} reorderLevel={item.reorder_level} /></td>
                      <td>
                        <input
                          type="number"
                          min="0"
                          className="form-control"
                          style={{ width: "90px" }}
                          value={rowEdit.qty ?? item.available_quantity}
                          onChange={(e) =>
                            setEdits((prev) => ({
                              ...prev,
                              [item.product_id]: { ...prev[item.product_id], qty: e.target.value },
                            }))
                          }
                        />
                      </td>
                      <td>
                        <input
                          type="number"
                          min="0"
                          className="form-control"
                          style={{ width: "90px" }}
                          value={rowEdit.reorder ?? item.reorder_level}
                          onChange={(e) =>
                            setEdits((prev) => ({
                              ...prev,
                              [item.product_id]: { ...prev[item.product_id], reorder: e.target.value },
                            }))
                          }
                        />
                      </td>
                      <td><DataSourceBadge source={item.data_source} /></td>
                      <td>
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          onClick={() => handleSaveRow(item)}
                        >
                          Update
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <h3>Recent Stock Movement Audit Trail</h3>
          <div className="table-wrap" style={{ marginTop: "0.75rem" }}>
            <table>
              <thead>
                <tr>
                  <th>Timestamp</th>
                  <th>Product</th>
                  <th>Type</th>
                  <th>Change</th>
                  <th>Balance After</th>
                  <th>Note</th>
                </tr>
              </thead>
              <tbody>
                {movements.map((m) => (
                  <tr key={m.id}>
                    <td>{new Date(m.created_at).toLocaleString()}</td>
                    <td>{m.product_name || `#${m.product_id}`}</td>
                    <td><span className="badge badge-neutral">{m.movement_type}</span></td>
                    <td style={{ color: m.quantity_change < 0 ? "var(--danger)" : "var(--success)", fontWeight: 700 }}>
                      {m.quantity_change > 0 ? `+${m.quantity_change}` : m.quantity_change}
                    </td>
                    <td>{m.quantity_after}</td>
                    <td>{m.reference_note}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
