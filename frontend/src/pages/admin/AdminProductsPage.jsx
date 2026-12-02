import React, { useEffect, useState } from "react";
import { ErrorBanner, LoadingState, SuccessBanner } from "../../components/LoadingAndEmpty";
import { DataSourceBadge, StockBadge } from "../../components/StatusBadge";
import { api, getApiErrorMessage } from "../../services/api";

const INITIAL_FORM = {
  sku: "",
  name: "",
  brand: "",
  category_id: "",
  unit: "500 g",
  price: "",
  aisle_location: "Aisle 1 - General",
  reorder_level: 15,
  initial_stock: 25,
  initial_expiry_date: "",
  description: "",
  is_featured: false,
  data_source: "real",
};

export default function AdminProductsPage() {
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(INITIAL_FORM);
  const [newCategoryName, setNewCategoryName] = useState("");

  const loadAll = async (search = q) => {
    setLoading(true);
    setError("");
    try {
      const [pRes, cRes] = await Promise.all([
        api.get("/products", { params: { q: search || undefined, include_inactive: true, page_size: 150 } }),
        api.get("/categories"),
      ]);
      setProducts(pRes.data.items);
      setCategories(cRes.data);
      if (!form.category_id && cRes.data.length > 0) {
        setForm((prev) => ({ ...prev, category_id: cRes.data[0].id }));
      }
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to load products."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setMsg("");
    try {
      if (editingId) {
        await api.put(`/products/${editingId}`, {
          name: form.name,
          brand: form.brand,
          category_id: Number(form.category_id),
          unit: form.unit,
          price: Number(form.price),
          aisle_location: form.aisle_location,
          reorder_level: Number(form.reorder_level),
          description: form.description,
          is_featured: form.is_featured,
        });
        setMsg("Product updated successfully.");
      } else {
        await api.post("/products", {
          ...form,
          category_id: Number(form.category_id),
          price: Number(form.price),
          reorder_level: Number(form.reorder_level),
          initial_stock: Number(form.initial_stock),
          initial_expiry_date: form.initial_expiry_date || null,
        });
        setMsg(`Product ${form.sku.toUpperCase()} added successfully.`);
      }
      setEditingId(null);
      setForm({ ...INITIAL_FORM, category_id: categories[0]?.id || "" });
      loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to save product."));
    }
  };

  const handleEdit = (p) => {
    setEditingId(p.id);
    setForm({
      sku: p.sku,
      name: p.name,
      brand: p.brand,
      category_id: p.category_id,
      unit: p.unit,
      price: p.price,
      aisle_location: p.aisle_location,
      reorder_level: p.reorder_level,
      initial_stock: p.available_quantity,
      initial_expiry_date: "",
      description: p.description || "",
      is_featured: p.is_featured,
      data_source: p.data_source,
    });
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleDelete = async (p) => {
    setError("");
    setMsg("");
    try {
      const { data } = await api.delete(`/products/${p.id}`);
      setMsg(data.message);
      loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not delete product."));
    }
  };

  const handleImageUpload = async (productId, file) => {
    if (!file) return;
    setError("");
    setMsg("");
    const fd = new FormData();
    fd.append("file", file);
    try {
      await api.post(`/products/${productId}/image`, fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setMsg("Product image uploaded.");
      loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err, "Image upload failed."));
    }
  };

  const handleCreateCategory = async (e) => {
    e.preventDefault();
    if (!newCategoryName.trim()) return;
    try {
      await api.post("/categories", { name: newCategoryName.trim() });
      setNewCategoryName("");
      setMsg("Category added.");
      loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not add category."));
    }
  };

  return (
    <div>
      <h1>Products & Categories Management</h1>
      <p className="section-subtitle" style={{ marginBottom: "1rem" }}>
        Add, edit, upload images, manage prices, and separate real store SKUs from demo SKUs.
      </p>

      <ErrorBanner message={error} />
      <SuccessBanner message={msg} />

      <div className="grid-2" style={{ marginBottom: "1.5rem", alignItems: "start" }}>
        <form className="card" onSubmit={handleSubmit}>
          <h3>{editingId ? `Edit Product (${form.sku})` : "Add New Product"}</h3>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.75rem" }}>
            <div className="form-group">
              <label className="form-label">SKU</label>
              <input
                type="text"
                required
                disabled={Boolean(editingId)}
                className="form-control"
                value={form.sku}
                onChange={(e) => setForm({ ...form, sku: e.target.value })}
                placeholder="REAL-001"
              />
            </div>
            <div className="form-group">
              <label className="form-label">Brand</label>
              <input
                type="text"
                required
                className="form-control"
                value={form.brand}
                onChange={(e) => setForm({ ...form, brand: e.target.value })}
              />
            </div>
            <div className="form-group" style={{ gridColumn: "span 2" }}>
              <label className="form-label">Product Name</label>
              <input
                type="text"
                required
                className="form-control"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
              />
            </div>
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
            <div className="form-group">
              <label className="form-label">Price (Rs.)</label>
              <input
                type="number"
                step="0.01"
                min="0.5"
                required
                className="form-control"
                value={form.price}
                onChange={(e) => setForm({ ...form, price: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label className="form-label">Unit</label>
              <input
                type="text"
                className="form-control"
                value={form.unit}
                onChange={(e) => setForm({ ...form, unit: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label className="form-label">Aisle Location</label>
              <input
                type="text"
                required
                className="form-control"
                value={form.aisle_location}
                onChange={(e) => setForm({ ...form, aisle_location: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label className="form-label">Reorder Level</label>
              <input
                type="number"
                min="0"
                className="form-control"
                value={form.reorder_level}
                onChange={(e) => setForm({ ...form, reorder_level: e.target.value })}
              />
            </div>
            {!editingId && (
              <>
                <div className="form-group">
                  <label className="form-label">Initial Stock</label>
                  <input
                    type="number"
                    min="0"
                    className="form-control"
                    value={form.initial_stock}
                    onChange={(e) => setForm({ ...form, initial_stock: e.target.value })}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Initial Batch Expiry</label>
                  <input
                    type="date"
                    className="form-control"
                    value={form.initial_expiry_date}
                    onChange={(e) => setForm({ ...form, initial_expiry_date: e.target.value })}
                  />
                </div>
              </>
            )}
          </div>
          <div className="form-group">
            <label className="form-label">Description</label>
            <textarea
              rows={2}
              className="form-control"
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          </div>
          <div style={{ display: "flex", gap: "0.75rem", alignItems: "center", flexWrap: "wrap" }}>
            <label style={{ display: "inline-flex", gap: "0.35rem", alignItems: "center", fontSize: "0.88rem" }}>
              <input
                type="checkbox"
                checked={form.is_featured}
                onChange={(e) => setForm({ ...form, is_featured: e.target.checked })}
              />
              Featured Product
            </label>
            <button type="submit" className="btn btn-primary">
              {editingId ? "Save Changes" : "Add Product"}
            </button>
            {editingId && (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => {
                  setEditingId(null);
                  setForm({ ...INITIAL_FORM, category_id: categories[0]?.id || "" });
                }}
              >
                Cancel
              </button>
            )}
          </div>
        </form>

        <div className="card">
          <h3>Quick Category Manager</h3>
          <form onSubmit={handleCreateCategory} style={{ display: "flex", gap: "0.5rem", marginBottom: "1rem" }}>
            <input
              type="text"
              className="form-control"
              placeholder="New category name..."
              value={newCategoryName}
              onChange={(e) => setNewCategoryName(e.target.value)}
            />
            <button type="submit" className="btn btn-primary btn-sm">Add</button>
          </form>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.45rem" }}>
            {categories.map((c) => (
              <span key={c.id} className="badge badge-neutral">
                {c.name} ({c.product_count})
              </span>
            ))}
          </div>
        </div>
      </div>

      <div className="card" style={{ marginBottom: "1rem", display: "flex", gap: "0.6rem" }}>
        <input
          type="search"
          className="form-control"
          placeholder="Filter products by name, SKU, or brand..."
          value={q}
          onChange={(e) => {
            setQ(e.target.value);
            loadAll(e.target.value);
          }}
        />
      </div>

      {loading ? (
        <LoadingState message="Loading product catalog..." />
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>SKU</th>
                <th>Product</th>
                <th>Category</th>
                <th>Price</th>
                <th>Stock</th>
                <th>Source</th>
                <th>Image Upload</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {products.map((p) => (
                <tr key={p.id}>
                  <td><code>{p.sku}</code></td>
                  <td>
                    <strong>{p.name}</strong>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-subtle)" }}>
                      {p.brand} • {p.unit} • {p.aisle_location}
                    </div>
                  </td>
                  <td>{p.category_name}</td>
                  <td>Rs.{p.price.toFixed(2)}</td>
                  <td><StockBadge available={p.available_quantity} reorderLevel={p.reorder_level} /></td>
                  <td><DataSourceBadge source={p.data_source} /></td>
                  <td>
                    <input
                      type="file"
                      accept="image/png,image/jpeg,image/webp,image/svg+xml"
                      style={{ fontSize: "0.75rem", maxWidth: "160px" }}
                      onChange={(e) => handleImageUpload(p.id, e.target.files?.[0])}
                    />
                  </td>
                  <td>
                    <div style={{ display: "flex", gap: "0.35rem" }}>
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleEdit(p)}>
                        Edit
                      </button>
                      <button type="button" className="btn btn-danger btn-sm" onClick={() => handleDelete(p)}>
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
