import React, { useEffect, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { api, getApiErrorMessage } from "../services/api";

const SAMPLE_PROMPTS = [
  "What is the price of Aavin milk?",
  "Is rice available?",
  "Show products under Rs.100",
  "Which products are currently on offer?",
  "What can I buy along with bread?",
  "Which products are available in the dairy category?",
];

export default function ChatWidget() {
  const location = useLocation();
  const [open, setOpen] = useState(false);
  const [sessionId, setSessionId] = useState(() => sessionStorage.getItem("fm_chat_sid") || "");
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Hi! Ask me about live product prices, stock availability, active offers, aisle locations, or store policies.",
      products: [],
      recommendations: [],
    },
  ]);
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, open]);

  // Hide floating widget on dedicated /assistant or /admin pages
  if (location.pathname.startsWith("/assistant") || location.pathname.startsWith("/admin")) {
    return null;
  }

  const sendMessage = async (textToSend) => {
    const q = (textToSend ?? input).trim();
    if (!q || loading) return;
    setInput("");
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
          products: data.products || [],
          recommendations: data.recommendations || [],
          mode: data.llm_mode,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: getApiErrorMessage(err, "Unable to reach assistant right now.") },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      {open && (
        <div className="chat-drawer" role="dialog" aria-label="AI Shopping Assistant">
          <div
            style={{
              background: "var(--primary)",
              color: "#fff",
              padding: "0.85rem 1rem",
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
            }}
          >
            <div>
              <div style={{ fontWeight: 700, fontSize: "0.96rem" }}>FreshMart AI Assistant</div>
              <div style={{ fontSize: "0.75rem", opacity: 0.9 }}>Live Database + RAG Grounded</div>
            </div>
            <div style={{ display: "flex", gap: "0.4rem" }}>
              <Link
                to="/assistant"
                onClick={() => setOpen(false)}
                className="btn btn-sm"
                style={{ background: "rgba(255,255,255,0.2)", color: "#fff" }}
              >
                Expand
              </Link>
              <button
                type="button"
                className="btn btn-sm"
                style={{ background: "rgba(255,255,255,0.2)", color: "#fff" }}
                onClick={() => setOpen(false)}
              >
                Close
              </button>
            </div>
          </div>

          <div className="chat-messages">
            {messages.map((m, idx) => (
              <div key={idx} className={`chat-bubble ${m.role}`}>
                <div>{m.text}</div>
                {m.products && m.products.length > 0 && (
                  <div style={{ marginTop: "0.5rem", display: "flex", flexWrap: "wrap", gap: "0.35rem" }}>
                    {m.products.slice(0, 3).map((p) => (
                      <Link
                        key={p.id}
                        to={`/products/${p.id}`}
                        onClick={() => setOpen(false)}
                        className="badge badge-info"
                        style={{ textDecoration: "underline" }}
                      >
                        {p.name} (Rs.{p.discounted_price})
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {messages.length === 1 && (
              <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem" }}>
                {SAMPLE_PROMPTS.slice(0, 4).map((sp) => (
                  <button
                    key={sp}
                    type="button"
                    className="btn btn-secondary btn-sm"
                    style={{ fontSize: "0.76rem" }}
                    onClick={() => sendMessage(sp)}
                  >
                    {sp}
                  </button>
                ))}
              </div>
            )}
            <div ref={endRef} />
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            style={{
              padding: "0.65rem",
              borderTop: "1px solid var(--border)",
              display: "flex",
              gap: "0.45rem",
              background: "var(--surface)",
            }}
          >
            <input
              type="text"
              className="form-control"
              placeholder="Ask about price, stock, offers..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
            />
            <button type="submit" className="btn btn-primary btn-sm" disabled={loading}>
              {loading ? "..." : "Send"}
            </button>
          </form>
        </div>
      )}

      <button
        type="button"
        className="chat-fab"
        onClick={() => setOpen((o) => !o)}
        aria-label="Open AI Shopping Assistant"
      >
        {open ? "Close AI Chat" : "Ask AI Assistant"}
      </button>
    </>
  );
}
