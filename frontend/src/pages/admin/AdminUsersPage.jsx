import React, { useEffect, useState } from "react";
import { ErrorBanner, LoadingState, SuccessBanner } from "../../components/LoadingAndEmpty";
import { useAuth } from "../../context/AuthContext";
import { api, getApiErrorMessage } from "../../services/api";

export default function AdminUsersPage() {
  const { user: currentUser } = useAuth();
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  const loadUsers = async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/admin/users");
      setUsers(data);
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to load users."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadUsers();
  }, []);

  const updateUser = async (target, patch) => {
    setError("");
    setMsg("");
    try {
      await api.put(`/admin/users/${target.id}`, patch);
      setMsg(`Updated account ${target.email}.`);
      loadUsers();
    } catch (err) {
      setError(getApiErrorMessage(err, "Update failed."));
    }
  };

  return (
    <div>
      <h1>User Account Management</h1>
      <p className="section-subtitle" style={{ marginBottom: "1rem" }}>
        Manage customer accounts and protect store administrator roles.
      </p>

      <ErrorBanner message={error} />
      <SuccessBanner message={msg} />

      {loading ? (
        <LoadingState message="Loading registered accounts..." />
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Email</th>
                <th>Role</th>
                <th>Status</th>
                <th>Registered</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => {
                const isSelf = u.id === currentUser?.id;
                return (
                  <tr key={u.id}>
                    <td><strong>{u.full_name}</strong></td>
                    <td>{u.email}</td>
                    <td>
                      <span className={`badge ${u.role === "admin" ? "badge-info" : "badge-neutral"}`}>
                        {u.role}
                      </span>
                    </td>
                    <td>
                      <span className={`badge ${u.is_active ? "badge-success" : "badge-danger"}`}>
                        {u.is_active ? "Active" : "Suspended"}
                      </span>
                    </td>
                    <td>{new Date(u.created_at).toLocaleDateString()}</td>
                    <td>
                      <div style={{ display: "flex", gap: "0.4rem" }}>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          disabled={isSelf}
                          onClick={() => updateUser(u, { is_active: !u.is_active })}
                        >
                          {u.is_active ? "Suspend" : "Activate"}
                        </button>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          disabled={isSelf}
                          onClick={() =>
                            updateUser(u, { role: u.role === "admin" ? "customer" : "admin" })
                          }
                        >
                          {u.role === "admin" ? "Make Customer" : "Make Admin"}
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
