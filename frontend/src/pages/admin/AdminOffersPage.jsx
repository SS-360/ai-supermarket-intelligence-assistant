import React, { useEffect, useState } from "react";
import { ErrorBanner, LoadingState, SuccessBanner } from "../../components/LoadingAndEmpty";
import { api, getApiErrorMessage } from "../../services/api";

export default function AdminOffersPage() {
  const [offers, setOffers] = useState([]);
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [form, setForm] = useState({
    title: "",
    description: "",
    targetType: "product",
    product_id: "",
    category_id: "",
    discount_type: "percentage",
    discount_value: 10,
    start_date: new Date().toISOString().slice(0, 16),
    end_date: new Date(Date.now() + 7 * 86400000).toISOString().slice(0, 16),
  });

  const loadAll = async () => {
    setLoading(true);
    setError("");
    try {
      const [oRes, pRes, cRes] = await Promise.all([
        api.get("/offers", { params: { include_inactive: true } }),
        api.get("/products", { params: { page_size: 200 } }),
        api.get("/categories"),
      ]);
      setOffers(oRes.data);
      setProducts(pRes.data.items);
      setCategories(cRes.data);
      setForm((prev) => ({
        ...prev,
        product_id: prev.product_id || pRes.data.items[0]?.id || "",
        category_id: prev.category_id || cRes.data[0]?.id || "",
      }));
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to load offers."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    setError("");
    setMsg("");
    try {
      await api.post("/offers", {
        title: form.title,
        description: form.description,
        product_id: form.targetType === "product" ? Number(form.product_id) : null,
        category_id: form.targetType === "category" ? Number(form.category_id) : null,
        discount_type: form.discount_type,
        discount_value: Number(form.discount_value),
        start_date: form.start_date,
        end_date: form.end_date,
        is_active: true,
        data_source: "real",
      });
      setMsg("Offer created and active.");
      setForm((prev) => ({ ...prev, title: "", description: "" }));
      loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not create offer."));
    }
  };

  const toggleActive = async (offer) => {
    try {
      await api.put(`/offers/${offer.id}`, { is_active: !offer.is_active });
      loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not update offer."));
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.delete(`/offers/${id}`);
      setMsg("Offer deleted.");
      loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not delete offer."));
    }
  };

  return (
    <div>
      <h1>Offers & Promotions</h1>
      <p className="section-subtitle" style={{ marginBottom: "1rem" }}>
        Expired offers automatically deactivate when their end date passes.
      </p>

      <ErrorBanner message={error} />
      <SuccessBanner message={msg} />

      <form className="card" onSubmit={handleCreate} style={{ marginBottom: "1.5rem" }}>
        <h3>Create Offer</h3>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))", gap: "0.75rem" }}>
          <div className="form-group">
            <label className="form-label">Offer Title</label>
            <input
              type="text"
              required
              className="form-control"
              placeholder="e.g. Weekend Dairy Deal"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Apply To</label>
            <select
              className="form-control"
              value={form.targetType}
              onChange={(e) => setForm({ ...form, targetType: e.target.value })}
            >
              <option value="product">Specific Product</option>
              <option value="category">Entire Category</option>
            </select>
          </div>
          {form.targetType === "product" ? (
            <div className="form-group">
              <label className="form-label">Product</label>
              <select
                className="form-control"
                value={form.product_id}
                onChange={(e) => setForm({ ...form, product_id: e.target.value })}
              >
                {products.map((p) => (
                  <option key={p.id} value={p.id}>{p.name}</option>
                ))}
              </select>
            </div>
          ) : (
            <div className="form-group">
              <label className="form-label">Category</label>
              <select
                className="form-control"
                value={form.category_id}
                onChange={(e) => setForm({ ...form, category_id: e.target.value })}
              >
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </div>
          )}
          <div className="form-group">
            <label className="form-label">Discount Type</label>
            <select
              className="form-control"
              value={form.discount_type}
              onChange={(e) => setForm({ ...form, discount_type: e.target.value })}
            >
              <option value="percentage">Percentage (%)</option>
              <option value="flat">Flat Rs. Off</option>
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Value</label>
            <input
              type="number"
              step="0.5"
              min="1"
              required
              className="form-control"
              value={form.discount_value}
              onChange={(e) => setForm({ ...form, discount_value: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Start Date</label>
            <input
              type="datetime-local"
              required
              className="form-control"
              value={form.start_date}
              onChange={(e) => setForm({ ...form, start_date: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label className="form-label">End Date</label>
            <input
              type="datetime-local"
              required
              className="form-control"
              value={form.end_date}
              onChange={(e) => setForm({ ...form, end_date: e.target.value })}
            />
          </div>
        </div>
        <button type="submit" className="btn btn-primary">Create Offer</button>
      </form>

      {loading ? (
        <LoadingState message="Loading offers..." />
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Title</th>
                <th>Target</th>
                <th>Discount</th>
                <th>Validity Window</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {offers.map((o) => (
                <tr key={o.id}>
                  <td><strong>{o.title}</strong></td>
                  <td>{o.product_name || (o.category_name ? `Category: ${o.category_name}` : "All")}</td>
                  <td>
                    {o.discount_type === "percentage"
                      ? `${o.discount_value}%`
                      : `Rs.${o.discount_value}`}
                  </td>
                  <td style={{ fontSize: "0.8rem" }}>
                    {new Date(o.start_date).toLocaleDateString()} → {new Date(o.end_date).toLocaleDateString()}
                  </td>
                  <td>
                    {o.is_currently_valid ? (
                      <span className="badge badge-success">Active</span>
                    ) : (
                      <span className="badge badge-neutral">Inactive / Expired</span>
                    )}
                  </td>
                  <td>
                    <div style={{ display: "flex", gap: "0.35rem" }}>
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => toggleActive(o)}>
                        {o.is_active ? "Disable" : "Enable"}
                      </button>
                      <button type="button" className="btn btn-danger btn-sm" onClick={() => handleDelete(o.id)}>
                        Delete
                      </button>
                    </div>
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
