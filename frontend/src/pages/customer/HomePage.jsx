import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import ProductCard from "../../components/ProductCard";
import { ErrorBanner, LoadingState } from "../../components/LoadingAndEmpty";
import { api, getApiErrorMessage } from "../../services/api";

const HERO_PROMPTS = [
  "What is the price of Aavin milk?",
  "Is rice available?",
  "Show products under Rs.100",
  "Which products are currently on offer?",
  "What can I buy along with bread?",
];

export default function HomePage() {
  const navigate = useNavigate();
  const [searchQuery, setSearchQuery] = useState("");
  const [categories, setCategories] = useState([]);
  const [featured, setFeatured] = useState([]);
  const [offers, setOffers] = useState([]);
  const [popular, setPopular] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const [catRes, featRes, offerRes, popRes] = await Promise.all([
          api.get("/categories"),
          api.get("/products", { params: { featured_only: true, page_size: 8 } }),
          api.get("/products", { params: { on_offer_only: true, page_size: 4 } }),
          api.get("/products", { params: { sort_by: "popularity", page_size: 8 } }),
        ]);
        if (!active) return;
        setCategories(catRes.data);
        setFeatured(featRes.data.items);
        setOffers(offerRes.data.items);
        setPopular(popRes.data.items);
      } catch (err) {
        if (active) setError(getApiErrorMessage(err, "Could not load storefront data."));
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  const handleHeroSearch = (e) => {
    e.preventDefault();
    const q = searchQuery.trim();
    navigate(q ? `/catalog?q=${encodeURIComponent(q)}` : "/catalog");
  };

  return (
    <div className="container">
      <section className="hero-banner">
        <div>
          <span className="badge badge-success" style={{ marginBottom: "0.75rem" }}>
            AI Powered Supermarket Intelligence
          </span>
          <h1>Smart Grocery Shopping Backed by Live Store Data</h1>
          <p>
            Search 115+ everyday products, check live non-expired shelf stock, discover active deals,
            and ask our RAG-grounded AI assistant anything about prices, aisles, and meal pairings.
          </p>
          <form onSubmit={handleHeroSearch} style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
            <input
              type="search"
              className="form-control"
              style={{ flex: "1 1 240px", border: "none" }}
              placeholder="Search products, brands, or categories..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
            <button type="submit" className="btn" style={{ background: "#f59e0b", color: "#0f172a" }}>
              Search Store
            </button>
            <Link to="/assistant" className="btn" style={{ background: "#ffffff", color: "var(--primary)" }}>
              Open AI Assistant
            </Link>
          </form>
        </div>

        <div className="hero-prompt-card">
          <strong style={{ fontSize: "0.95rem" }}>Try asking the AI Shopping Assistant:</strong>
          {HERO_PROMPTS.map((prompt) => (
            <button
              key={prompt}
              type="button"
              className="hero-prompt-chip"
              onClick={() => navigate(`/assistant?q=${encodeURIComponent(prompt)}`)}
            >
              “{prompt}” →
            </button>
          ))}
        </div>
      </section>

      <ErrorBanner message={error} />

      {loading ? (
        <div className="section">
          <LoadingState message="Loading supermarket catalog..." />
        </div>
      ) : (
        <>
          <section className="section">
            <div className="section-header">
              <div>
                <h2>Shop by Category</h2>
                <p className="section-subtitle">Explore every aisle across FreshMart Supermarket</p>
              </div>
              <Link to="/catalog" className="btn btn-secondary btn-sm">
                View All Products
              </Link>
            </div>
            <div className="grid-categories">
              {categories.map((cat) => (
                <Link
                  key={cat.id}
                  to={`/catalog?category=${cat.id}`}
                  className="card"
                  style={{ display: "flex", flexDirection: "column", gap: "0.3rem" }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <strong style={{ color: "var(--primary)" }}>{cat.name}</strong>
                    <span className="badge badge-neutral">{cat.product_count}</span>
                  </div>
                  <span style={{ fontSize: "0.8rem", color: "var(--text-subtle)" }}>
                    {cat.aisle_zone || "Store Aisle"}
                  </span>
                </Link>
              ))}
            </div>
          </section>

          {offers.length > 0 && (
            <section className="section">
              <div className="section-header">
                <div>
                  <h2>Latest Offers & Discounts</h2>
                  <p className="section-subtitle">Active store promotions automatically verified by date</p>
                </div>
                <Link to="/catalog?offers=true" className="btn btn-secondary btn-sm">
                  All Active Offers
                </Link>
              </div>
              <div className="grid-products">
                {offers.map((item) => (
                  <ProductCard key={item.id} product={item} />
                ))}
              </div>
            </section>
          )}

          <section className="section">
            <div className="section-header">
              <div>
                <h2>Featured Store Picks</h2>
                <p className="section-subtitle">Essential daily staples highlighted by store managers</p>
              </div>
            </div>
            <div className="grid-products">
              {featured.map((item) => (
                <ProductCard key={item.id} product={item} />
              ))}
            </div>
          </section>

          <section className="section">
            <div className="section-header">
              <div>
                <h2>Most Popular Items</h2>
                <p className="section-subtitle">Ranked by verified supermarket basket demand</p>
              </div>
              <Link to="/catalog?sort=popularity" className="btn btn-secondary btn-sm">
                Explore Bestsellers
              </Link>
            </div>
            <div className="grid-products">
              {popular.map((item) => (
                <ProductCard key={item.id} product={item} />
              ))}
            </div>
          </section>
        </>
      )}
    </div>
  );
}
