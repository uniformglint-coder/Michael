"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import type { Session } from "@supabase/supabase-js";
import { createClient, getSupabaseConfigIssue } from "@/lib/supabase/client";

type Message = { role: "user" | "assistant"; content: string };
type Conversation = { id: string; title: string; updated_at: string };

function getApiBase() {
  const configured = process.env.NEXT_PUBLIC_MICHAEL_API_URL?.trim();
  if (!configured) {
    throw new Error("MICHAEL API is not deployed or NEXT_PUBLIC_MICHAEL_API_URL is missing in Vercel. Deploy services/api and set this variable to its public HTTPS URL.");
  }
  let parsed: URL;
  try { parsed = new URL(configured); } catch {
    throw new Error("NEXT_PUBLIC_MICHAEL_API_URL must be a valid public HTTPS URL.");
  }
  if (parsed.protocol !== "https:" || parsed.hostname === "localhost") {
    throw new Error("NEXT_PUBLIC_MICHAEL_API_URL must point to the deployed API using HTTPS, not localhost.");
  }
  return parsed.toString().replace(/\/$/, "");
}

export default function Home() {
  const supabase = useMemo(() => createClient(), []);
  const supabaseConfigIssue = useMemo(() => getSupabaseConfigIssue(), []);
  const [session, setSession] = useState<Session | null>(null);
  const [authReady, setAuthReady] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [authMode, setAuthMode] = useState<"signin" | "signup">("signin");
  const [authBusy, setAuthBusy] = useState(false);
  const [authMessage, setAuthMessage] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [prompt, setPrompt] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!supabase) { setAuthReady(true); return; }
    supabase.auth.getSession().then(({ data }) => {
      setSession(data.session);
      setAuthReady(true);
    });
    const { data } = supabase.auth.onAuthStateChange((_event, nextSession) => {
      setSession(nextSession);
      setMessages([]);
      setConversationId(null);
    });
    return () => data.subscription.unsubscribe();
  }, [supabase]);

  async function refreshConversations(accessToken: string) {
    const base = getApiBase();
    try {
      const response = await fetch(base + "/v1/conversations", { headers: { Authorization: "Bearer " + accessToken } });
      if (response.ok) setConversations(await response.json());
    } catch { /* The API may not be deployed during local setup. */ }
  }

  useEffect(() => {
    if (session?.access_token) refreshConversations(session.access_token);
  }, [session?.access_token]);

  async function authenticate(event: FormEvent) {
    event.preventDefault();
    if (!supabase) return;
    setAuthBusy(true);
    setAuthMessage("");
    try {
      if (authMode === "signup") {
        const { error } = await supabase.auth.signUp({
          email,
          password,
          options: {
            // Send confirmation links back to the exact deployment where signup began.
            // This avoids Supabase falling back to its default localhost Site URL.
            emailRedirectTo: new URL("/", window.location.origin).toString(),
          },
        });
        if (error) throw error;
        setAuthMessage("Account request submitted. If email confirmation is enabled, check your inbox before signing in.");
        setAuthMode("signin");
      } else {
        const { error } = await supabase.auth.signInWithPassword({ email, password });
        if (error) throw error;
      }
    } catch (err) {
      setAuthMessage(err instanceof Error ? err.message : "Authentication failed.");
    } finally { setAuthBusy(false); }
  }

  async function send(event: FormEvent) {
    event.preventDefault();
    const content = prompt.trim();
    if (!content || busy || !session?.access_token) return;
    setPrompt("");
    setError("");
    const next = [...messages, { role: "user" as const, content }];
    setMessages(next);
    setBusy(true);
    try {
      const base = process.env.NEXT_PUBLIC_MICHAEL_API_URL || "http://localhost:8000";
      const response = await fetch(base + "/v1/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: "Bearer " + session.access_token },
        body: JSON.stringify({ message: content, conversation_id: conversationId })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "API request failed (" + response.status + ")");
      setConversationId(data.conversation_id);
      setMessages([...next, { role: "assistant", content: data.reply }]);
      await refreshConversations(session.access_token);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed.");
    } finally { setBusy(false); }
  }

  async function openConversation(item: Conversation) {
    if (!session?.access_token) return;
    setConversationId(item.id);
    setMessages([]);
    setError("");
    try {
      const base = process.env.NEXT_PUBLIC_MICHAEL_API_URL || "http://localhost:8000";
      const response = await fetch(base + "/v1/conversations/" + item.id + "/messages", {
        headers: { Authorization: "Bearer " + session.access_token }
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not load conversation.");
      setMessages(data.map((row: Message) => ({ role: row.role, content: row.content })));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load conversation.");
    }
  }

  function newConversation() {
    setConversationId(null);
    setMessages([]);
    setError("");
  }

  if (!authReady) return <main className="auth-screen"><div className="auth-card">INITIALIZING MICHAEL…</div></main>;

  if (!session) return <main className="auth-screen">
    <form className="auth-card" onSubmit={authenticate}>
      <div className="hero-orb">M</div>
      <span className="eyebrow">PERSONAL INTELLIGENCE</span>
      <h1>MICHAEL</h1>
      <p>Sign in to your private workspace.</p>
      {!supabase && <div className="error" role="alert">
        {supabaseConfigIssue === "missing_url" && "Supabase URL is missing from this deployment. Add NEXT_PUBLIC_SUPABASE_URL to this Vercel project's Preview environment, then redeploy."}
        {supabaseConfigIssue === "missing_key" && "Supabase publishable key is missing from this deployment. Add NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY to this Vercel project's Preview environment, then redeploy."}
        {supabaseConfigIssue === "invalid_url" && "NEXT_PUBLIC_SUPABASE_URL is present but is not a valid http(s) URL. Check the value in Vercel and redeploy."}
        {!supabaseConfigIssue && "Supabase configuration is present, but the browser client could not initialize. Check the deployment build output and confirm the key belongs to this Supabase project."}
      </div>}
      <label>Email</label>
      <input type="email" autoComplete="email" required value={email} onChange={e => setEmail(e.target.value)} placeholder="you@example.com" />
      <label>Password</label>
      <input type="password" autoComplete={authMode === "signup" ? "new-password" : "current-password"} minLength={8} required value={password} onChange={e => setPassword(e.target.value)} placeholder="At least 8 characters" />
      {authMessage && <div className="auth-message">{authMessage}</div>}
      <button className="auth-submit" disabled={!supabase || authBusy}>{authBusy ? "PLEASE WAIT…" : authMode === "signin" ? "SIGN IN" : "CREATE ACCOUNT"}</button>
      <button type="button" className="auth-switch" onClick={() => { setAuthMode(authMode === "signin" ? "signup" : "signin"); setAuthMessage(""); }}>
        {authMode === "signin" ? "New here? Create an account" : "Already have an account? Sign in"}
      </button>
    </form>
  </main>;

  return <main className="shell">
    <aside className="sidebar">
      <div className="brand"><span className="orb">M</span><div><b>MICHAEL</b><small>PERSONAL INTELLIGENCE</small></div></div>
      <div className="side-label">WORKSPACE</div>
      <button className="new-chat" onClick={newConversation}>＋ New conversation</button>
      <div className="side-label recent-label">RECENT</div>
      <div className="recent-list">{conversations.map(item => <button key={item.id} className={"recent-item " + (conversationId === item.id ? "selected" : "")} onClick={() => openConversation(item)}>{item.title}</button>)}</div>
      <div className="side-foot"><span>{session.user.email}</span><button onClick={() => supabase?.auth.signOut()}>Sign out</button></div>
    </aside>
    <section className="main">
      <header><div><span className="eyebrow">SYSTEM ONLINE</span><h1>What can I help you with?</h1><p>Think clearly. Build boldly. Get things done.</p></div><span className="status"><i/> READY</span></header>
      <div className="conversation">
        {messages.length === 0 ? <div className="welcome"><div className="hero-orb">M</div><h2>Good to have you here.</h2><p>I’m MICHAEL. Ask a question, explore an idea, or start building something.</p><div className="suggestions"><button onClick={() => setPrompt("Help me plan a project")}>Plan a project ↗</button><button onClick={() => setPrompt("Explain a difficult concept")}>Learn something ↗</button><button onClick={() => setPrompt("Help me write code")}>Write code ↗</button></div></div> : messages.map((message, index) => <article className={"message " + message.role} key={index}><b>{message.role === "user" ? "YOU" : "MICHAEL"}</b><p>{message.content}</p></article>)}
        {busy && <div className="thinking">MICHAEL IS THINKING…</div>}
        {error && <div className="error">{error}</div>}
      </div>
      <form className="composer" onSubmit={send}><textarea value={prompt} onChange={e => setPrompt(e.target.value)} placeholder="Message MICHAEL…" rows={2}/><div className="composer-bottom"><span>PRIVATE WORKSPACE · AUTHENTICATED SESSION</span><button disabled={busy || !prompt.trim()}>{busy ? "WORKING…" : "SEND ↑"}</button></div></form>
    </section>
  </main>;
}
