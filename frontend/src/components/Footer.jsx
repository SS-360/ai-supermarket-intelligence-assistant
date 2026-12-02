import React from "react";
import { Link } from "react-router-dom";

export default function Footer() {
  return (
    <footer className="site-footer">
      <div className="container" style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: "1rem" }}>
        <div>
          <strong style={{ color: "var(--text)" }}>FreshMart AI — Powered Supermarket Intelligence Assistant</strong>
          <p style={{ margin: "0.3rem 0 0" }}>
            Open Daily: 7:00 AM – 10:30 PM | Live FEFO Inventory, RAG Assistant, XGBoost Forecasting & Apriori Basket Rules.
          </p>
        </div>
        <div style={{ display: "flex", gap: "1rem", alignItems: "center", flexWrap: "wrap" }}>
          <Link to="/catalog">Browse Catalog</Link>
          <Link to="/assistant">AI Shopping Assistant</Link>
          <Link to="/login">Customer & Manager Login</Link>
        </div>
      </div>
    </footer>
  );
}
