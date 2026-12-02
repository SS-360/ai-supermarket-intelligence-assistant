import React, { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useCart } from "../context/CartContext";

export default function Navbar() {
  const { user, isAuthenticated, isAdmin, logout } = useAuth();
  const { cart } = useCart();
  const navigate = useNavigate();
  const [searchTerm, setSearchTerm] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);

  const handleSearch = (e) => {
    e.preventDefault();
    const q = searchTerm.trim();
    navigate(q ? `/catalog?q=${encodeURIComponent(q)}` : "/catalog");
    setMenuOpen(false);
  };

  return (
    <header className="site-header">
      <div className="container header-inner">
        <Link to="/" className="brand-logo" onClick={() => setMenuOpen(false)}>
          <span className="brand-mark">FM</span>
          <span>FreshMart AI</span>
        </Link>

        <form className="header-search" onSubmit={handleSearch} role="search">
          <input
            type="search"
            placeholder="Search milk, rice, bread, brand..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            aria-label="Search products"
          />
          <button type="submit" className="btn btn-primary btn-sm btn-pill">
            Search
          </button>
        </form>

        <button
          type="button"
          className="mobile-menu-btn"
          onClick={() => setMenuOpen((o) => !o)}
          aria-label="Toggle navigation"
        >
          Menu
        </button>

        <nav className={`nav-links ${menuOpen ? "open" : ""}`}>
          <NavLink to="/" end className="nav-link" onClick={() => setMenuOpen(false)}>
            Home
          </NavLink>
          <NavLink to="/catalog" className="nav-link" onClick={() => setMenuOpen(false)}>
            Products
          </NavLink>
          <NavLink to="/catalog?offers=true" className="nav-link" onClick={() => setMenuOpen(false)}>
            Offers
          </NavLink>
          <NavLink to="/assistant" className="nav-link" onClick={() => setMenuOpen(false)}>
            AI Assistant
          </NavLink>
          <NavLink to="/cart" className="nav-link" onClick={() => setMenuOpen(false)}>
            Cart ({cart.total_items || 0})
          </NavLink>

          {isAuthenticated ? (
            <>
              {isAdmin && (
                <NavLink to="/admin" className="nav-link" onClick={() => setMenuOpen(false)}>
                  Admin Portal
                </NavLink>
              )}
              <NavLink to="/profile" className="nav-link" onClick={() => setMenuOpen(false)}>
                {user?.full_name?.split(" ")[0] || "Profile"}
              </NavLink>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => {
                  logout();
                  setMenuOpen(false);
                  navigate("/");
                }}
              >
                Logout
              </button>
            </>
          ) : (
            <>
              <NavLink to="/login" className="nav-link" onClick={() => setMenuOpen(false)}>
                Login
              </NavLink>
              <Link
                to="/register"
                className="btn btn-primary btn-sm"
                onClick={() => setMenuOpen(false)}
              >
                Register
              </Link>
            </>
          )}
        </nav>
      </div>
    </header>
  );
}
