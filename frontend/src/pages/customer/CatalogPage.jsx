import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import ProductCard from "../../components/ProductCard";
import { EmptyState, ErrorBanner, LoadingState } from "../../components/LoadingAndEmpty";
import { api, getApiErrorMessage } from "../../services/api";

export default function CatalogPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [categories, setCategories] = useState([]);
  const [products, setProducts] = useState([]);
  const [brands, setBrands] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const q = searchParams.get("q") || "";
  const categoryId = searchParams.get("category") || "";
  const brand = searchParams.get("brand") || "";
  const maxPrice = searchParams.get("max_price") || "";
  const sortBy = searchParams.get("sort") || "popularity";
  const onOfferOnly = searchParams.get("offers") === "true";
  const inStockOnly = searchParams.get("in_stock") === "true";
  const page = Number(searchParams.get("page") || 1);
  const pageSize = 20;

  useEffect(() => {
    api.get("/categories").then((res) => setCategories(res.data)).catch(() => {});
  }, []);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const params = {
          q: q || undefined,
          category_id: categoryId || undefined,
          brand: brand || undefined,
          max_price: maxPrice || undefined,
          sort_by: sortBy,
          on_offer_only: onOfferOnly || undefined,
          in_stock_only: inStockOnly || undefined,
          page,
          page_size: pageSize,
        };
        const { data } = await api.get("/products", { params });
        if (!active) return;
        setProducts(data.items);
        setTotal(data.total);
        setBrands(data.brands || []);
      } catch (err) {
        if (active) setError(getApiErrorMessage(err, "Failed to load catalog."));
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [q, categoryId, brand, maxPrice, sortBy, onOfferOnly, inStockOnly, page]);

  const updateParam = (key, value) => {
    const next = new URLSearchParams(searchParams);
    if (value === "" || value === false || value === null || value === undefined) {
      next.delete(key);
    } else {
      next.set(key, String(value));
    }
    if (key !== "page") next.set("page", "1");
    setSearchParams(next);
  };

  const resetFilters = () => setSearchParams({});
  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  return (
    <div className="container section">
      <div className="section-header">
        <div>
          <h1>Product Catalog</h1>
          <p className="section-subtitle">
            {total} product(s) matched • Live stock automatically excludes expired batches
          </p>
        </div>
      </div>

      <div className="card" style={{ marginBottom: "1.5rem" }}>
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
            gap: "0.85rem",
            alignItems: "end",
          }}
        >
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="filter-q">Search Name / Brand</label>
            <input
              id="filter-q"
              type="search"
              className="form-control"
              placeholder="e.g. Aavin, Rice, Bread"
              value={q}
              onChange={(e) => updateParam("q", e.target.value)}
            />
          </div>

          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="filter-cat">Category</label>
            <select
              id="filter-cat"
              className="form-control"
              value={categoryId}
              onChange={(e) => updateParam("category", e.target.value)}
            >
              <option value="">All Categories</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} ({c.product_count})
                </option>
              ))}
            </select>
          </div>

          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="filter-brand">Brand</label>
            <select
              id="filter-brand"
              className="form-control"
              value={brand}
              onChange={(e) => updateParam("brand", e.target.value)}
            >
              <option value="">All Brands</option>
              {brands.map((b) => (
                <option key={b} value={b}>
                  {b}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="filter-price">Max Price (Rs.)</label>
            <input
              id="filter-price"
              type="number"
              min="1"
              className="form-control"
              placeholder="e.g. 100"
              value={maxPrice}
              onChange={(e) => updateParam("max_price", e.target.value)}
            />
          </div>

          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="filter-sort">Sort By</label>
            <select
              id="filter-sort"
              className="form-control"
              value={sortBy}
              onChange={(e) => updateParam("sort", e.target.value)}
            >
              <option value="popularity">Popularity</option>
              <option value="price_asc">Price: Low to High</option>
              <option value="price_desc">Price: High to Low</option>
              <option value="name">Name (A-Z)</option>
            </select>
          </div>
        </div>

        <div style={{ display: "flex", gap: "1.25rem", marginTop: "0.9rem", flexWrap: "wrap", alignItems: "center" }}>
          <label style={{ display: "inline-flex", gap: "0.4rem", alignItems: "center", fontSize: "0.88rem" }}>
            <input
              type="checkbox"
              checked={onOfferOnly}
              onChange={(e) => updateParam("offers", e.target.checked)}
            />
            Active Offers Only
          </label>
          <label style={{ display: "inline-flex", gap: "0.4rem", alignItems: "center", fontSize: "0.88rem" }}>
            <input
              type="checkbox"
              checked={inStockOnly}
              onChange={(e) => updateParam("in_stock", e.target.checked)}
            />
            In Stock Only
          </label>
          <button type="button" className="btn btn-secondary btn-sm" onClick={resetFilters}>
            Reset Filters
          </button>
        </div>
      </div>

      <ErrorBanner message={error} />

      {loading ? (
        <LoadingState message="Searching products..." />
      ) : products.length === 0 ? (
        <EmptyState
          title="No matching products found"
          description="Try clearing a filter or ask our AI Assistant for alternatives."
          action={
            <button type="button" className="btn btn-primary" onClick={resetFilters}>
              Clear All Filters
            </button>
          }
        />
      ) : (
        <>
          <div className="grid-products">
            {products.map((item) => (
              <ProductCard key={item.id} product={item} />
            ))}
          </div>

          {totalPages > 1 && (
            <div style={{ display: "flex", justifyContent: "center", gap: "0.5rem", marginTop: "2rem" }}>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                disabled={page <= 1}
                onClick={() => updateParam("page", page - 1)}
              >
                Previous
              </button>
              <span style={{ alignSelf: "center", fontSize: "0.9rem", padding: "0 0.5rem" }}>
                Page {page} of {totalPages}
              </span>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                disabled={page >= totalPages}
                onClick={() => updateParam("page", page + 1)}
              >
                Next
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
