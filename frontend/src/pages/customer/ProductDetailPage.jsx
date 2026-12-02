import React, { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { DataSourceBadge, StockBadge } from "../../components/StatusBadge";
import { ErrorBanner, LoadingState, SuccessBanner } from "../../components/LoadingAndEmpty";
import { useAuth } from "../../context/AuthContext";
import { useCart } from "../../context/CartContext";
import { api, getApiErrorMessage } from "../../services/api";

export default function ProductDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { isAuthenticated } = useAuth();
  const { addItem } = useCart();

  const [product, setProduct] = useState(null);
  const [recommendations, setRecommendations] = useState([]);
  const [qty, setQty] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [cartMsg, setCartMsg] = useState("");
  const [cartErr, setCartErr] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError("");
      setCartMsg("");
      setCartErr("");
      try {
        const [pRes, recRes] = await Promise.all([
          api.get(`/products/${id}`),
          api.get(`/recommendations/product/${id}`),
        ]);
        if (!active) return;
        setProduct(pRes.data);
        setRecommendations(recRes.data || []);
        setQty(1);
      } catch (err) {
        if (active) setError(getApiErrorMessage(err, "Product not found."));
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [id]);

  const handleAddToCart = async () => {
    if (!isAuthenticated) {
      navigate("/login", { state: { from: `/products/${id}` } });
      return;
    }
    setCartErr("");
    setCartMsg("");
    try {
      await addItem(product.id, qty);
      setCartMsg(`Added ${qty} x ${product.name} to your cart.`);
    } catch (err) {
      setCartErr(getApiErrorMessage(err, "Unable to add item to cart."));
    }
  };

  if (loading) {
    return (
      <div className="container section">
        <LoadingState message="Loading product details..." />
      </div>
    );
  }

  if (error || !product) {
    return (
      <div className="container section">
        <ErrorBanner message={error || "Product unavailable."} />
        <Link to="/catalog" className="btn btn-secondary">
          Back to Catalog
        </Link>
      </div>
    );
  }

  const hasDiscount = product.discounted_price < product.price;
  const imgSrc = product.image_url || `/images/products/${product.sku}.svg`;

  return (
    <div className="container section">
      <div style={{ marginBottom: "1rem", fontSize: "0.88rem", color: "var(--text-subtle)" }}>
        <Link to="/catalog">Catalog</Link> / <span>{product.category_name}</span> / <strong>{product.name}</strong>
      </div>

      <div className="card grid-2" style={{ alignItems: "start" }}>
        <div style={{ background: "var(--surface-muted)", borderRadius: "var(--radius-md)", overflow: "hidden" }}>
          <img
            src={imgSrc}
            alt={product.name}
            style={{ width: "100%", display: "block", objectFit: "cover" }}
            onError={(e) => {
              e.currentTarget.src = "/images/products/DAI-001.svg";
            }}
          />
        </div>

        <div>
          <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginBottom: "0.65rem" }}>
            <span className="badge badge-neutral">{product.category_name}</span>
            <DataSourceBadge source={product.data_source} />
            {product.discount_badge && <span className="badge badge-warning">{product.discount_badge}</span>}
          </div>

          <h1>{product.name}</h1>
          <p style={{ color: "var(--text-muted)", marginBottom: "1rem" }}>
            Brand: <strong>{product.brand}</strong> • Pack Size: <strong>{product.unit}</strong> • SKU: <code>{product.sku}</code>
          </p>

          <div style={{ display: "flex", alignItems: "baseline", gap: "0.75rem", marginBottom: "0.9rem" }}>
            <span style={{ fontSize: "1.9rem", fontWeight: 800, color: "var(--primary)" }}>
              Rs.{product.discounted_price.toFixed(2)}
            </span>
            {hasDiscount && (
              <span style={{ fontSize: "1.1rem", color: "var(--text-subtle)", textDecoration: "line-through" }}>
                MRP Rs.{product.price.toFixed(2)}
              </span>
            )}
          </div>

          {product.active_offer && (
            <div className="alert-box alert-info">
              <strong>Active Offer: {product.active_offer.title}</strong> — Valid until{" "}
              {new Date(product.active_offer.end_date).toLocaleDateString()}
            </div>
          )}

          <div style={{ display: "grid", gap: "0.45rem", marginBottom: "1.1rem", fontSize: "0.92rem" }}>
            <div>
              <strong>Stock Availability:</strong>{" "}
              <StockBadge available={product.available_quantity} reorderLevel={product.reorder_level} />
            </div>
            <div>
              <strong>Aisle Location:</strong> {product.aisle_location}
            </div>
            {product.description && (
              <div style={{ color: "var(--text-muted)", marginTop: "0.35rem" }}>{product.description}</div>
            )}
          </div>

          <ErrorBanner message={cartErr} />
          <SuccessBanner message={cartMsg} />

          <div style={{ display: "flex", gap: "0.75rem", alignItems: "center", flexWrap: "wrap" }}>
            <label htmlFor="detail-qty" className="form-label" style={{ margin: 0 }}>
              Qty:
            </label>
            <input
              id="detail-qty"
              type="number"
              min="1"
              max={Math.max(1, product.available_quantity)}
              value={qty}
              onChange={(e) => setQty(Math.max(1, Number(e.target.value) || 1))}
              className="form-control"
              style={{ width: "85px" }}
              disabled={!product.in_stock}
            />
            <button
              type="button"
              className="btn btn-primary"
              disabled={!product.in_stock}
              onClick={handleAddToCart}
            >
              {product.in_stock ? "Add to Cart" : "Out of Stock"}
            </button>
            <Link
              to={`/assistant?q=${encodeURIComponent(`What can I buy along with ${product.name}?`)}`}
              className="btn btn-secondary"
            >
              Ask AI About This Item
            </Link>
          </div>
        </div>
      </div>

      <section className="section">
        <div className="section-header">
          <div>
            <h2>Frequently Bought Together</h2>
            <p className="section-subtitle">
              Real basket pairings discovered from store transactions via Apriori Market Basket Analysis
            </p>
          </div>
        </div>

        {recommendations.length === 0 ? (
          <div className="card" style={{ color: "var(--text-muted)" }}>
            No statistically significant basket pairing rules recorded yet for this product.
          </div>
        ) : (
          <div className="grid-products">
            {recommendations.map((rec) => (
              <article key={rec.product_id} className="product-card">
                <Link to={`/products/${rec.product_id}`} className="product-thumb">
                  <img
                    src={rec.image_url || `/images/products/${rec.sku}.svg`}
                    alt={rec.name}
                    onError={(e) => {
                      e.currentTarget.src = "/images/products/DAI-001.svg";
                    }}
                  />
                </Link>
                <div className="product-body">
                  <div className="product-meta">
                    <span>{rec.brand}</span>
                    <span>Lift {rec.lift.toFixed(2)}x</span>
                  </div>
                  <Link to={`/products/${rec.product_id}`}>
                    <h3 className="product-title">{rec.name}</h3>
                  </Link>
                  <div style={{ fontSize: "0.78rem", color: "var(--text-subtle)" }}>
                    Confidence: {(rec.confidence * 100).toFixed(1)}% • Support: {(rec.support * 100).toFixed(1)}%
                  </div>
                  <div className="price-row">
                    <span className="price-current">Rs.{rec.discounted_price.toFixed(2)}</span>
                    {rec.discounted_price < rec.price && (
                      <span className="price-strike">Rs.{rec.price.toFixed(2)}</span>
                    )}
                  </div>
                  <Link to={`/products/${rec.product_id}`} className="btn btn-secondary btn-sm">
                    View Product
                  </Link>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
