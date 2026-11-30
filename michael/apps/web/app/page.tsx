"use client";

import { FormEvent, useState } from "react";

type Message = { role: "user" | "assistant"; content: string };

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [prompt, setPrompt] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function send(e: FormEvent) {
    e.preventDefault();
    const content = prompt.trim();
    if (!content || busy) return;
    setPrompt("");
    setError("");
    const next = [...messages, { role: "user" as const, content }];
    setMessages(next);
    setBusy(true);
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"}/v1/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: next }),
      });
      if (!response.ok) throw new Error(`API returned ${response.status}`);
      const data = await response.json();
      setMessages([...next, { role: "assistant", content: data.content }]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="shell">
      <header className="topbar"><div className="brand"><span className="orb" /> MICHAEL</div><span className="status">PERSONAL AI SYSTEM</span></header>
      <section className="hero">
        <p className="eyebrow">INTELLIGENCE · MEMORY · ACTION</p>
        <h1>How can I help?</h1>
        <p className="sub">A workspace for research, creation, and getting things done.</p>
      </section>
      <section className="conversation" aria-live="polite">
        {messages.length === 0 ? <div className="empty">Your conversation will appear here.</div> :
          messages.map((m, i) => <article className={`message ${m.role}`} key={i}><b>{m.role === "user" ? "YOU" : "MICHAEL"}</b><p>{m.content}</p></article>)}
        {error && <p className="error">{error}</p>}
      </section>
      <form className="composer" onSubmit={send}>
        <textarea value={prompt} onChange={e => setPrompt(e.target.value)} placeholder="Message Michael..." rows={2} />
        <button disabled={busy || !prompt.trim()}>{busy ? "Working…" : "Send"}</button>
      </form>
      <footer>MICHAEL · EARLY ACCESS BUILD</footer>
    </main>
  );
}
