import React, { useEffect, useState } from "react";
import { ErrorBanner, SuccessBanner } from "../../components/LoadingAndEmpty";
import { useAuth } from "../../context/AuthContext";
import { api, getApiErrorMessage } from "../../services/api";

export default function ProfilePage() {
  const { user, updateProfile } = useAuth();
  const [form, setForm] = useState({
    full_name: user?.full_name || "",
    phone: user?.phone || "",
    address: user?.address || "",
    current_password: "",
    new_password: "",
  });
  const [orders, setOrders] = useState([]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    if (user) {
      setForm((prev) => ({
        ...prev,
        full_name: user.full_name || "",
        phone: user.phone || "",
        address: user.address || "",
      }));
    }
    api.get("/sales/my").then((res) => setOrders(res.data || [])).catch(() => {});
  }, [user]);

  const handleSave = async (e) => {
    e.preventDefault();
    setError("");
    setSuccess("");
    setSaving(true);
    try {
      const payload = {
        full_name: form.full_name,
        phone: form.phone,
        address: form.address,
      };
      if (form.new_password) {
        payload.current_password = form.current_password;
        payload.new_password = form.new_password;
      }
      await updateProfile(payload);
      setSuccess("Profile updated successfully.");
      setForm((prev) => ({ ...prev, current_password: "", new_password: "" }));
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to update profile."));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="container section">
      <h1>My Profile & Orders</h1>
      <div className="grid-2" style={{ alignItems: "start", marginTop: "1rem" }}>
        <div className="card">
          <h3>Account Information</h3>
          <p style={{ fontSize: "0.86rem", color: "var(--text-subtle)", marginBottom: "1rem" }}>
            Signed in as <strong>{user?.email}</strong> ({user?.role})
          </p>
          <ErrorBanner message={error} />
          <SuccessBanner message={success} />

          <form onSubmit={handleSave}>
            <div className="form-group">
              <label className="form-label">Full Name</label>
              <input
                type="text"
                required
                className="form-control"
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label className="form-label">Phone</label>
              <input
                type="text"
                className="form-control"
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label className="form-label">Address</label>
              <input
                type="text"
                className="form-control"
                value={form.address}
                onChange={(e) => setForm({ ...form, address: e.target.value })}
              />
            </div>
            <hr style={{ border: "none", borderTop: "1px solid var(--border)", margin: "1rem 0" }} />
            <div className="form-group">
              <label className="form-label">Current Password (only to change password)</label>
              <input
                type="password"
                className="form-control"
                value={form.current_password}
                onChange={(e) => setForm({ ...form, current_password: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label className="form-label">New Password (min 8 chars)</label>
              <input
                type="password"
                minLength={8}
                className="form-control"
                value={form.new_password}
                onChange={(e) => setForm({ ...form, new_password: e.target.value })}
              />
            </div>
            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving ? "Saving..." : "Update Profile"}
            </button>
          </form>
        </div>

        <div className="card">
          <h3>My Reserved Store Pickup Orders</h3>
          {orders.length === 0 ? (
            <p style={{ color: "var(--text-muted)" }}>No pickup orders placed yet.</p>
          ) : (
            <div style={{ display: "grid", gap: "0.75rem", marginTop: "0.75rem" }}>
              {orders.map((o) => (
                <div
                  key={o.id}
                  style={{
                    border: "1px solid var(--border)",
                    borderRadius: "var(--radius-sm)",
                    padding: "0.85rem",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between" }}>
                    <strong>{o.transaction_code}</strong>
                    <strong style={{ color: "var(--primary)" }}>Rs.{o.total_amount.toFixed(2)}</strong>
                  </div>
                  <div style={{ fontSize: "0.8rem", color: "var(--text-subtle)", marginBottom: "0.4rem" }}>
                    {new Date(o.sale_date).toLocaleString()} • {o.total_items} items • {o.payment_method}
                  </div>
                  <ul style={{ margin: 0, paddingLeft: "1.1rem", fontSize: "0.85rem" }}>
                    {o.items.map((it) => (
                      <li key={it.id}>
                        {it.product_name} x {it.quantity} (Rs.{it.line_total.toFixed(2)})
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
