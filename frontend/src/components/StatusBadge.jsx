import React from "react";

export function StockBadge({ available, reorderLevel = 15 }) {
  if (available <= 0) {
    return <span className="badge badge-danger">Out of Stock</span>;
  }
  if (available < reorderLevel) {
    return <span className="badge badge-warning">Low Stock ({available})</span>;
  }
  return <span className="badge badge-success">In Stock ({available})</span>;
}

export function DataSourceBadge({ source }) {
  if (source === "demo") {
    return <span className="badge badge-info">Demo Data</span>;
  }
  return <span className="badge badge-neutral">Real Data</span>;
}

export function SeverityBadge({ severity }) {
  if (severity === "critical") {
    return <span className="badge badge-danger">Critical</span>;
  }
  if (severity === "warning") {
    return <span className="badge badge-warning">Warning</span>;
  }
  return <span className="badge badge-info">Info</span>;
}
