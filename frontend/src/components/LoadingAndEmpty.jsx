import React from "react";

export function LoadingState({ message = "Loading..." }) {
  return (
    <div className="card" style={{ textAlign: "center", padding: "2.5rem 1rem", color: "var(--text-muted)" }}>
      <p style={{ margin: 0, fontWeight: 600 }}>{message}</p>
    </div>
  );
}

export function EmptyState({ title = "Nothing found", description = "", action = null }) {
  return (
    <div className="card" style={{ textAlign: "center", padding: "2.5rem 1.25rem" }}>
      <h3 style={{ marginBottom: "0.4rem" }}>{title}</h3>
      {description && <p style={{ color: "var(--text-muted)", marginBottom: action ? "1rem" : 0 }}>{description}</p>}
      {action}
    </div>
  );
}

export function ErrorBanner({ message }) {
  if (!message) return null;
  return <div className="alert-box alert-error">{message}</div>;
}

export function SuccessBanner({ message }) {
  if (!message) return null;
  return <div className="alert-box alert-success">{message}</div>;
}
