import React from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";

const NAV_ITEMS = [
  { to: "/admin", end: true, label: "Overview" },
  { to: "/admin/products", label: "Products & Categories" },
  { to: "/admin/inventory", label: "Inventory & Stock" },
  { to: "/admin/expiry", label: "Expiry & Batches" },
  { to: "/admin/offers", label: "Offers & Discounts" },
  { to: "/admin/sales", label: "Sales & Analytics" },
  { to: "/admin/ai-ml", label: "AI / ML & Alerts" },
  { to: "/admin/imports", label: "CSV Data Import" },
  { to: "/admin/users", label: "User Management" },
];

export default function AdminLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="admin-shell">
      <aside className="admin-sidebar">
        <div style={{ padding: "0.4rem 0.6rem 1rem", borderBottom: "1px solid rgba(255,255,255,0.12)", marginBottom: "0.5rem" }}>
          <div style={{ fontWeight: 800, fontSize: "1.05rem", color: "#5eead4" }}>FreshMart Admin</div>
          <div style={{ fontSize: "0.78rem", color: "#94a3b8", marginTop: "0.2rem" }}>
            {user?.full_name} ({user?.role})
          </div>
        </div>

        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            className={({ isActive }) => `admin-nav-link ${isActive ? "active" : ""}`}
          >
            {item.label}
          </NavLink>
        ))}

        <div style={{ marginTop: "auto", paddingTop: "1rem", borderTop: "1px solid rgba(255,255,255,0.12)", display: "flex", flexDirection: "column", gap: "0.45rem" }}>
          <Link to="/" className="admin-nav-link">
            ← Customer Storefront
          </Link>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => {
              logout();
              navigate("/login");
            }}
          >
            Logout
          </button>
        </div>
      </aside>

      <main className="admin-main">
        <Outlet />
      </main>
    </div>
  );
}
