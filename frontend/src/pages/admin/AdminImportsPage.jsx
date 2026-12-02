import React, { useEffect, useState } from "react";
import { ErrorBanner, SuccessBanner } from "../../components/LoadingAndEmpty";
import { api, getApiErrorMessage } from "../../services/api";

export default function AdminImportsPage() {
  const [productFile, setProductFile] = useState(null);
  const [salesFile, setSalesFile] = useState(null);
  const [report, setReport] = useState(null);
  const [logs, setLogs] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  const loadLogs = async () => {
    try {
      const { data } = await api.get("/imports/logs");
      setLogs(data);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadLogs();
  }, []);

  const uploadCsv = async (type, file) => {
    if (!file) return;
    setUploading(true);
    setError("");
    setMsg("");
    setReport(null);
    const fd = new FormData();
    fd.append("file", file);
    try {
      const { data } = await api.post(`/imports/${type}`, fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setReport(data);
      setMsg(`Imported ${data.inserted_rows} row(s) as Real Store Data (${data.skipped_duplicates} duplicates skipped, ${data.invalid_rows} invalid).`);
      loadLogs();
    } catch (err) {
      setError(getApiErrorMessage(err, "CSV import failed."));
    } finally {
      setUploading(false);
    }
  };

  return (
    <div>
      <h1>CSV Data Import (Real Store Data)</h1>
      <p className="section-subtitle" style={{ marginBottom: "1.25rem" }}>
        Upload genuine supermarket product catalogs or POS transaction logs. Imported rows are tagged{" "}
        <code>data_source='real'</code> and strictly separated from synthetic demo data.
      </p>

      <ErrorBanner message={error} />
      <SuccessBanner message={msg} />

      <div className="grid-2" style={{ marginBottom: "1.5rem" }}>
        <div className="card">
          <h3>Import Supermarket Products CSV</h3>
          <p style={{ fontSize: "0.84rem", color: "var(--text-muted)" }}>
            Required columns: <code>sku, name, brand, category, price</code>. Optional:{" "}
            <code>unit, aisle_location, reorder_level, initial_stock, batch_number, expiry_date, description</code>.
          </p>
          <input
            type="file"
            accept=".csv"
            className="form-control"
            onChange={(e) => setProductFile(e.target.files?.[0] || null)}
            style={{ marginBottom: "0.75rem" }}
          />
          <button
            type="button"
            className="btn btn-primary"
            disabled={!productFile || uploading}
            onClick={() => uploadCsv("products", productFile)}
          >
            {uploading ? "Uploading..." : "Upload Products CSV"}
          </button>
        </div>

        <div className="card">
          <h3>Import Sales Transactions CSV</h3>
          <p style={{ fontSize: "0.84rem", color: "var(--text-muted)" }}>
            Required columns: <code>transaction_code, sale_date, sku, quantity, unit_price</code>. Optional:{" "}
            <code>discount_amount, payment_method, channel</code>.
          </p>
          <input
            type="file"
            accept=".csv"
            className="form-control"
            onChange={(e) => setSalesFile(e.target.files?.[0] || null)}
            style={{ marginBottom: "0.75rem" }}
          />
          <button
            type="button"
            className="btn btn-primary"
            disabled={!salesFile || uploading}
            onClick={() => uploadCsv("sales", salesFile)}
          >
            {uploading ? "Uploading..." : "Upload Sales CSV"}
          </button>
        </div>
      </div>

      {report && (
        <div className="card" style={{ marginBottom: "1.5rem" }}>
          <h3>Latest Import Validation Report ({report.filename})</h3>
          <div style={{ display: "flex", gap: "1rem", flexWrap: "wrap", margin: "0.75rem 0" }}>
            <span className="badge badge-neutral">Total Rows: {report.total_rows}</span>
            <span className="badge badge-success">Inserted: {report.inserted_rows}</span>
            <span className="badge badge-warning">Skipped Duplicates: {report.skipped_duplicates}</span>
            <span className="badge badge-danger">Invalid Rows: {report.invalid_rows}</span>
          </div>
          {report.errors?.length > 0 && (
            <pre style={{ background: "var(--bg)", padding: "0.75rem", borderRadius: "8px", fontSize: "0.8rem", overflowX: "auto" }}>
              {report.errors.join("\n")}
            </pre>
          )}
        </div>
      )}

      <div className="card">
        <h3>Import History</h3>
        <div className="table-wrap" style={{ marginTop: "0.75rem" }}>
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Type</th>
                <th>Filename</th>
                <th>Total</th>
                <th>Inserted</th>
                <th>Duplicates</th>
                <th>Invalid</th>
                <th>Source</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((l) => (
                <tr key={l.id}>
                  <td>{new Date(l.created_at).toLocaleString()}</td>
                  <td>{l.import_type}</td>
                  <td>{l.filename}</td>
                  <td>{l.total_rows}</td>
                  <td>{l.inserted_rows}</td>
                  <td>{l.skipped_duplicates}</td>
                  <td>{l.invalid_rows}</td>
                  <td><span className="badge badge-neutral">{l.data_source}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
