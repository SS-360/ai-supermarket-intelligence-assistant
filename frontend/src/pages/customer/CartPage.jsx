import React, { useState } from "react";
import { Link } from "react-router-dom";
import { EmptyState, ErrorBanner, SuccessBanner } from "../../components/LoadingAndEmpty";
import { useAuth } from "../../context/AuthContext";
import { useCart } from "../../context/CartContext";
import { api, getApiErrorMessage } from "../../services/api";

export default function CartPage() {
  const { isAuthenticated } = useAuth();
  const { cart, loading, updateQuantity, removeItem, clearCart, fetchCart } = useCart();
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [confirmedOrder, setConfirmedOrder] = useState(null);

  if (!isAuthenticated) {
    return (
      <div className="container section">
        <EmptyState
          title="Sign in to view your shopping cart"
          description="Your cart saves items, applies live discounts, and calculates pickup totals."
          action={
            <Link to="/login" className="btn btn-primary">
              Login to Continue
            </Link>
          }
        />
      </div>
    );
  }

  const handleConfirmPickup = async () => {
    setError("");
    setSubmitting(true);
    try {
      const payload = {
        items: cart.items.map((it) => ({
          product_id: it.product_id,
          quantity: it.quantity,
        })),
        payment_method: "Pay at Store Counter",
        channel: "store_pickup",
      };
      const { data } = await api.post("/sales", payload);
      setConfirmedOrder(data);
      await fetchCart();
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to confirm pickup basket."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="container section">
      <h1>Shopping Cart</h1>
      <p className="section-subtitle" style={{ marginBottom: "1.25rem" }}>
        Review items and reserve your basket for store pickup (pay at store counter — no online card billing).
      </p>

      <ErrorBanner message={error} />
      {confirmedOrder && (
        <SuccessBanner
          message={`Pickup basket reserved! Reference Code: ${confirmedOrder.transaction_code} | Total: Rs.${confirmedOrder.total_amount.toFixed(2)} (Pay at Express Counter 2)`}
        />
      )}

      {loading ? (
        <div className="card">Loading cart...</div>
      ) : cart.items.length === 0 ? (
        <EmptyState
          title="Your cart is empty"
          description="Browse FreshMart products or ask the AI assistant to find items."
          action={
            <Link to="/catalog" className="btn btn-primary">
              Browse Products
            </Link>
          }
        />
      ) : (
        <div style={{ display: "grid", gridTemplateColumns: "1.7fr 1fr", gap: "1.25rem", alignItems: "start" }}>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Unit Price</th>
                  <th>Quantity</th>
                  <th>Line Total</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {cart.items.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <Link to={`/products/${item.product_id}`} style={{ fontWeight: 700 }}>
                        {item.name}
                      </Link>
                      <div style={{ fontSize: "0.78rem", color: "var(--text-subtle)" }}>
                        {item.unit} • {item.aisle_location} • Stock: {item.available_quantity}
                      </div>
                    </td>
                    <td>
                      <strong>Rs.{item.discounted_unit_price.toFixed(2)}</strong>
                      {item.discounted_unit_price < item.unit_price && (
                        <div style={{ fontSize: "0.76rem", textDecoration: "line-through", color: "var(--text-subtle)" }}>
                          Rs.{item.unit_price.toFixed(2)}
                        </div>
                      )}
                    </td>
                    <td>
                      <div style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => updateQuantity(item.product_id, item.quantity - 1)}
                        >
                          -
                        </button>
                        <span style={{ minWidth: "24px", textAlign: "center", fontWeight: 600 }}>
                          {item.quantity}
                        </span>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          disabled={item.quantity >= item.available_quantity}
                          onClick={() => updateQuantity(item.product_id, item.quantity + 1)}
                        >
                          +
                        </button>
                      </div>
                    </td>
                    <td>
                      <strong>Rs.{item.line_total.toFixed(2)}</strong>
                    </td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => removeItem(item.product_id)}
                      >
                        Remove
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="card">
            <h3>Order Summary</h3>
            <div style={{ display: "grid", gap: "0.55rem", margin: "1rem 0", fontSize: "0.94rem" }}>
              <div style={{ display: "flex", justifyContent: "space-between" }}>
                <span>Total Items</span>
                <strong>{cart.total_items}</strong>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between" }}>
                <span>MRP Subtotal</span>
                <span>Rs.{cart.subtotal.toFixed(2)}</span>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", color: "var(--success)" }}>
                <span>Offer Discounts</span>
                <strong>- Rs.{cart.total_discount.toFixed(2)}</strong>
              </div>
              <hr style={{ border: "none", borderTop: "1px solid var(--border)", width: "100%" }} />
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: "1.12rem" }}>
                <strong>Payable at Store</strong>
                <strong style={{ color: "var(--primary)" }}>Rs.{cart.grand_total.toFixed(2)}</strong>
              </div>
            </div>

            <button
              type="button"
              className="btn btn-primary"
              style={{ width: "100%", marginBottom: "0.55rem" }}
              disabled={submitting}
              onClick={handleConfirmPickup}
            >
              {submitting ? "Reserving..." : "Reserve Store Pickup Basket"}
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              style={{ width: "100%" }}
              onClick={clearCart}
            >
              Clear Cart
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
