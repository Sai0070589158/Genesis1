import React, { useEffect, useState } from "react";
import { isSupabaseConfigured, supabase } from "../lib/supabase.js";
import AuthScreen from "./AuthScreen.jsx";
import "./auth.css";

export default function AuthGate({ children }) {
  const [session, setSession] = useState(null);
  const [loading, setLoading] = useState(true);
  const [signingOut, setSigningOut] = useState(false);
  const [authError, setAuthError] = useState("");

  useEffect(() => {
    if (!isSupabaseConfigured || !supabase) {
      setLoading(false);
      return undefined;
    }

    let active = true;
    supabase.auth.getSession()
      .then(({ data, error }) => {
        if (!active) return;
        if (error) setAuthError(error.message);
        setSession(data?.session ?? null);
        setLoading(false);
      })
      .catch((error) => {
        if (!active) return;
        setAuthError(error instanceof Error ? error.message : "Could not check your session.");
        setLoading(false);
      });

    const { data: listener } = supabase.auth.onAuthStateChange((_event, nextSession) => {
      setSession(nextSession);
      setAuthError("");
      setLoading(false);
    });

    return () => {
      active = false;
      listener.subscription.unsubscribe();
    };
  }, []);

  async function handleSignOut() {
    if (!supabase) return;
    setSigningOut(true);
    setAuthError("");
    const { error } = await supabase.auth.signOut();
    if (error) setAuthError(error.message);
    setSigningOut(false);
  }

  if (!isSupabaseConfigured) {
    return (
      <main className="auth-page">
        <section className="auth-card auth-setup-card">
          <div className="auth-brand"><span className="auth-brand-mark">✳</span> genesis<span>.</span></div>
          <p className="auth-eyebrow">AUTHENTICATION SETUP</p>
          <h1>Connect your Genesis workspace.</h1>
          <p className="auth-description">The Supabase project is ready. Add the two public frontend environment variables to finish connecting this app.</p>
          <div className="auth-config-list">
            <code>VITE_SUPABASE_URL</code>
            <code>VITE_SUPABASE_ANON_KEY</code>
          </div>
          <p className="auth-helper">Use the Supabase project URL and publishable (anon) key. Never put a service-role key or Google client secret in frontend environment variables.</p>
        </section>
      </main>
    );
  }

  if (loading) {
    return <main className="auth-page"><div className="auth-loading"><span className="auth-spinner" />Checking your Genesis session…</div></main>;
  }

  if (!session) {
    return <AuthScreen initialError={authError} />;
  }

  return (
    <>
      <div className="auth-session-bar">
        <span className="auth-session-email" title={session.user?.email || ""}>{session.user?.email || "Signed in"}</span>
        <button type="button" onClick={handleSignOut} disabled={signingOut}>
          {signingOut ? "Signing out…" : "Sign out"}
        </button>
      </div>
      {authError && <div className="auth-session-error" role="alert">{authError}</div>}
      {children}
    </>
  );
}
