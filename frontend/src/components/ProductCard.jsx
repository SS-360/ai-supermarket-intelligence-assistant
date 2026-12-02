import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useCart } from "../context/CartContext";
import { StockBadge } from "./StatusBadge";

export default function ProductCard({ product }) {
  const { isAuthenticated } = useAuth();
  const { addItem } = useCart();
  const navigate = useNavigate();
  const [adding, setAdding] = useState(false);
  const [feedback, setFeedback] = useState("");

  const handleAdd = async (e) => {
    e.preventDefault();
    if (!isAuthenticated) {
      navigate("/login", { state: { from: `/products/${product.id}` } });
      return;
    }
    setAdding(true);
    setFeedback("");
    try {
      await addItem(product.id, 1);
      setFeedback("Added!");
      setTimeout(() => setFeedback(""), 1500);
    } catch (err) {
      setFeedback(err?.response?.data?.detail || "Unavailable");
    } finally {
      setAdding(false);
    }
  };

  const hasDiscount = product.discounted_price < product.price;
  const imgSrc = product.image_url || `/images/products/${product.sku}.svg`;

  return (
    <article className="product-card">
      <Link to={`/products/${product.id}`} className="product-thumb">
        <img
          src={imgSrc}
          alt={product.name}
          onError={(e) => {
            e.currentTarget.src = "/images/products/DAI-001.svg";
          }}
        />
        {product.discount_badge && (
          <span className="product-badge-top">{product.discount_badge}</span>
        )}
      </Link>
      <div className="product-body">
        <div className="product-meta">
          <span>{product.brand}</span>
          <span>{product.unit}</span>
        </div>
        <Link to={`/products/${product.id}`}>
          <h3 className="product-title">{product.name}</h3>
        </Link>
        <div style={{ fontSize: "0.78rem", color: "var(--text-subtle)" }}>
          {product.category_name} • {product.aisle_location}
        </div>
        <div style={{ marginTop: "0.2rem" }}>
          <StockBadge available={product.available_quantity} reorderLevel={product.reorder_level} />
        </div>
        <div className="price-row">
          <span className="price-current">Rs.{product.discounted_price.toFixed(2)}</span>
          {hasDiscount && <span className="price-strike">Rs.{product.price.toFixed(2)}</span>}
        </div>
        <div style={{ display: "flex", gap: "0.5rem", marginTop: "0.55rem" }}>
          <button
            type="button"
            className="btn btn-primary btn-sm"
            style={{ flex: 1 }}
            disabled={!product.in_stock || adding}
            onClick={handleAdd}
          >
            {adding ? "Adding..." : feedback || (product.in_stock ? "Add to Cart" : "Out of Stock")}
          </button>
          <Link to={`/products/${product.id}`} className="btn btn-secondary btn-sm">
            Details
          </Link>
        </div>
      </div>
    </article>
  );
}
