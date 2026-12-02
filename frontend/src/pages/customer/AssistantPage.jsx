import React, { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ErrorBanner } from "../../components/LoadingAndEmpty";
import { api, getApiErrorMessage } from "../../services/api";

const SUGGESTED_QUESTIONS = [
  "What is the price of Aavin milk?",
  "Is rice available?",
  "Show products under Rs.100",
  "Which products are currently on offer?",
  "What can I buy along with bread?",
  "Which products are available in the dairy category?",
  "What is your return and refund policy?",
  "What are your store opening hours?",
];

export default function AssistantPage() {
  const [searchParams] = useSearchParams();
  const [sessionId, setSessionId] = useState(() => sessionStorage.getItem("fm_chat_sid") || "");
  const [statusInfo, setStatusInfo] = useState(null);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Hello! I am FreshMart AI Supermarket Assistant. All prices, stock counts, and offers I provide come strictly from our verified store database and policy knowledge base.",
      products: [],
      recommendations: [],
      sources: [],
    },
  ]);
  const endRef = useRef(null);
  const initializedQuery = useRef(false);

  useEffect(() => {
    api.get("/chatbot/status").then((res) => setStatusInfo(res.data)).catch(() => {});
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const askQuestion = async (textOverride) => {
    const q = (textOverride ?? input).trim();
    if (!q || loading) return;
    setInput("");
    setError("");
    setMessages((prev) => [...prev, { role: "user", text: q }]);
    setLoading(true);
    try {
      const { data } = await api.post("/chatbot/ask", {
        message: q,
        session_id: sessionId || undefined,
      });
      if (data.session_id) {
        setSessionId(data.session_id);
        sessionStorage.setItem("fm_chat_sid", data.session_id);
      }
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: data.reply,
          intent: data.intent,
          retrieval_source: data.retrieval_source,
          llm_mode: data.llm_mode,
          validation_passed: data.validation_passed,
          products: data.products || [],
          recommendations: data.recommendations || [],
          sources: data.sources || [],
        },
      ]);
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to contact AI assistant."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const initialQ = searchParams.get("q");
    if (initialQ && !initializedQuery.current) {
      initializedQuery.current = true;
      askQuestion(initialQ);
    }
  }, [searchParams]);

  return (
    <div className="container section">
      <div className="section-header">
        <div>
          <h1>AI Shopping Assistant</h1>
          <p className="section-subtitle">
            Natural-language product search, live stock verification, Apriori pairings, and store FAQ retrieval
          </p>
        </div>
        {statusInfo && (
          <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
            <span className={`badge ${statusInfo.live_llm_enabled ? "badge-success" : "badge-info"}`}>
              Engine: {statusInfo.mode}
            </span>
            <span className="badge badge-neutral">RAG Chunks: {statusInfo.rag_chunks_indexed}</span>
          </div>
        )}
      </div>

      <ErrorBanner message={error} />

      <div style={{ display: "grid", gridTemplateColumns: "290px minmax(0, 1fr)", gap: "1.25rem", alignItems: "start" }}>
        <aside className="card">
          <h3 style={{ fontSize: "1rem", marginBottom: "0.75rem" }}>Sample Customer Queries</h3>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.45rem" }}>
            {SUGGESTED_QUESTIONS.map((q) => (
              <button
                key={q}
                type="button"
                className="btn btn-secondary btn-sm"
                style={{ justifyContent: "flex-start", textAlign: "left" }}
                onClick={() => askQuestion(q)}
                disabled={loading}
              >
                {q}
              </button>
            ))}
          </div>
          <div style={{ marginTop: "1rem", fontSize: "0.8rem", color: "var(--text-subtle)" }}>
            Anti-hallucination guardrails prevent inventing prices, offers, or stock counts not present in the database.
          </div>
        </aside>

        <div className="card" style={{ padding: 0, overflow: "hidden", display: "flex", flexDirection: "column", height: "620px" }}>
          <div className="chat-messages">
            {messages.map((m, idx) => (
              <div key={idx} className={`chat-bubble ${m.role}`} style={{ maxWidth: "92%" }}>
                <div>{m.text}</div>

                {m.sources && m.sources.length > 0 && (
                  <div style={{ marginTop: "0.55rem", display: "flex", flexWrap: "wrap", gap: "0.35rem" }}>
                    {m.sources.map((s) => (
                      <span key={s} className="badge badge-neutral" style={{ fontSize: "0.7rem" }}>
                        Source: {s}
                      </span>
                    ))}
                  </div>
                )}

                {m.products && m.products.length > 0 && (
                  <div
                    style={{
                      marginTop: "0.75rem",
                      display: "grid",
                      gridTemplateColumns: "repeat(auto-fill, minmax(190px, 1fr))",
                      gap: "0.55rem",
                    }}
                  >
                    {m.products.map((p) => (
                      <Link
                        key={p.id}
                        to={`/products/${p.id}`}
                        style={{
                          border: "1px solid var(--border)",
                          borderRadius: "var(--radius-sm)",
                          padding: "0.55rem",
                          background: "var(--bg)",
                          display: "block",
                        }}
                      >
                        <div style={{ fontWeight: 700, fontSize: "0.84rem" }}>{p.name}</div>
                        <div style={{ fontSize: "0.76rem", color: "var(--text-subtle)" }}>
                          {p.unit} • {p.aisle_location}
                        </div>
                        <div style={{ marginTop: "0.25rem", display: "flex", justifyContent: "space-between", fontSize: "0.82rem" }}>
                          <strong style={{ color: "var(--primary)" }}>Rs.{p.discounted_price.toFixed(2)}</strong>
                          <span>{p.in_stock ? `${p.available_quantity} left` : "Out of stock"}</span>
                        </div>
                      </Link>
                    ))}
                  </div>
                )}

                {m.recommendations && m.recommendations.length > 0 && (
                  <div style={{ marginTop: "0.65rem" }}>
                    <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "var(--primary)", marginBottom: "0.3rem" }}>
                      Recommended Pairings:
                    </div>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem" }}>
                      {m.recommendations.map((r) => (
                        <Link
                          key={r.id}
                          to={`/products/${r.id}`}
                          className="badge badge-info"
                        >
                          {r.name} (Rs.{r.discounted_price.toFixed(2)})
                        </Link>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ))}
            <div ref={endRef} />
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              askQuestion();
            }}
            style={{
              padding: "0.85rem",
              borderTop: "1px solid var(--border)",
              display: "flex",
              gap: "0.6rem",
              background: "var(--surface)",
            }}
          >
            <input
              type="text"
              className="form-control"
              placeholder="Ask anything about FreshMart products, prices, offers, or store policies..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
            />
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? "Thinking..." : "Send"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
