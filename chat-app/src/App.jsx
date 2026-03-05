import React, { useMemo, useRef, useState } from "react";

export default function App() {
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  // הודעות בצ'אט
  const [messages, setMessages] = useState(() => [
    { role: "bot", text: "היי! כתבי לי משהו 🙂" },
  ]);

  // שנה אם השרת שלך לא על 8000
  const API_URL = useMemo(() => "http://127.0.0.1:8000/agent", []);

  const listRef = useRef(null);

  function scrollToBottom() {
    requestAnimationFrame(() => {
      if (listRef.current) {
        listRef.current.scrollTop = listRef.current.scrollHeight;
      }
    });
  }

  async function sendMessage() {
    const text = input.trim();
    if (!text || loading) return;

    setInput("");
    setMessages((prev) => [...prev, { role: "user", text }]);
    setLoading(true);
    scrollToBottom();

    try {
      const res = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });

      if (!res.ok) {
        const errText = await res.text();
        throw new Error(`HTTP ${res.status}: ${errText}`);
      }

      const data = await res.json();
      const botText =
        typeof data?.response === "string"
          ? data.response
          : JSON.stringify(data?.response ?? data, null, 2);

      setMessages((prev) => [...prev, { role: "bot", text: botText }]);
    } catch (e) {
      setMessages((prev) => [
        ...prev,
        { role: "bot", text: "שגיאה בחיבור לשרת. בדקי שהוא רץ ושיש CORS פתוח." },
      ]);
      console.error(e);
    } finally {
      setLoading(false);
      scrollToBottom();
    }
  }

  function onKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  }

  return (
    <div style={styles.page}>
      <div style={styles.card}>
        <div style={styles.header}>
          <div style={styles.title}>ChatBot</div>
          <div style={styles.subtitle}>
            מחובר ל־<code>/agent</code>
          </div>
        </div>

        <div ref={listRef} style={styles.list}>
          {messages.map((m, i) => (
            <div
              key={i}
              style={{
                ...styles.row,
                justifyContent: m.role === "user" ? "flex-end" : "flex-start",
              }}
            >
              <div
                style={{
                  ...styles.bubble,
                  ...(m.role === "user" ? styles.userBubble : styles.botBubble),
                }}
              >
                {m.text}
              </div>
            </div>
          ))}

          {loading && (
            <div style={{ ...styles.row, justifyContent: "flex-start" }}>
              <div style={{ ...styles.bubble, ...styles.botBubble }}>
                מקבל תשובה...
              </div>
            </div>
          )}
        </div>

        <div style={styles.footer}>
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={onKeyDown}
            placeholder="כתבי הודעה... (Enter לשליחה, Shift+Enter לשורה חדשה)"
            style={styles.textarea}
            rows={2}
            disabled={loading}
          />
          <button
            onClick={sendMessage}
            disabled={loading || !input.trim()}
            style={{
              ...styles.button,
              opacity: loading || !input.trim() ? 0.6 : 1,
              cursor: loading || !input.trim() ? "not-allowed" : "pointer",
            }}
          >
            שליחה
          </button>
        </div>
      </div>
    </div>
  );
}

const styles = {
  page: {
    minHeight: "100vh",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    padding: 16,
    background: "#f5f5f5",
    direction: "rtl",
    fontFamily: "Arial, sans-serif",
  },
  card: {
    width: "min(780px, 100%)",
    height: "min(82vh, 720px)",
    background: "white",
    borderRadius: 16,
    boxShadow: "0 10px 30px rgba(0,0,0,0.08)",
    display: "flex",
    flexDirection: "column",
    overflow: "hidden",
  },
  header: {
    padding: "16px 18px",
    borderBottom: "1px solid #eee",
  },
  title: { fontSize: 18, fontWeight: 700 },
  subtitle: { marginTop: 6, fontSize: 13, color: "#666" },
  list: {
    flex: 1,
    padding: 16,
    overflowY: "auto",
    background: "#fafafa",
  },
  row: {
    display: "flex",
    marginBottom: 10,
  },
  bubble: {
    maxWidth: "78%",
    padding: "10px 12px",
    borderRadius: 14,
    lineHeight: 1.35,
    whiteSpace: "pre-wrap",
    wordBreak: "break-word",
    fontSize: 14,
  },
  userBubble: {
    background: "#1f6feb",
    color: "white",
    borderBottomRightRadius: 6,
  },
  botBubble: {
    background: "white",
    border: "1px solid #e7e7e7",
    color: "#111",
    borderBottomLeftRadius: 6,
  },
  footer: {
    padding: 12,
    borderTop: "1px solid #eee",
    display: "flex",
    gap: 10,
    alignItems: "flex-end",
    background: "white",
  },
  textarea: {
    flex: 1,
    resize: "none",
    borderRadius: 12,
    border: "1px solid #ddd",
    padding: "10px 12px",
    fontSize: 14,
    outline: "none",
  },
  button: {
    border: "none",
    borderRadius: 12,
    padding: "10px 14px",
    fontSize: 14,
    fontWeight: 700,
    background: "#111",
    color: "white",
  },
};
