import React, { useState } from "react";
import { supabase } from "../lib/supabase.js";

export default function AuthScreen({ initialError = "" }) {
  const [mode, setMode] = useState("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState(initialError);

  async function handleEmailSubmit(event) {
    event.preventDefault();
    setBusy("email");
    setMessage("");
    setError("");

    try {
      if (mode === "signup") {
        const { data, error: signUpError } = await supabase.auth.signUp({
          email: email.trim(),
          password,
          options: { emailRedirectTo: window.location.origin }
        });
        if (signUpError) throw signUpError;
        if (!data.session) {
          setMessage("Your account has been created. Check your inbox and confirm your email before signing in.");
        } else {
          setMessage("Your account is ready. Welcome to Genesis!");
        }
      } else {
        const { error: signInError } = await supabase.auth.signInWithPassword({
          email: email.trim(),
          password
        });
        if (signInError) throw signInError;
      }
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Authentication failed. Please try again.");
    } finally {
      setBusy("");
    }
  }

  async function handleGoogleSignIn() {
    setBusy("google");
    setMessage("");
    setError("");
    const { error: googleError } = await supabase.auth.signInWithOAuth({
      provider: "google",
      options: { redirectTo: window.location.origin }
    });
    if (googleError) {
      setError(googleError.message);
      setBusy("");
    }
  }

  function changeMode(nextMode) {
    setMode(nextMode);
    setMessage("");
    setError("");
  }

  return (
    <main className="auth-page">
      <div className="auth-glow auth-glow-one" />
      <div className="auth-glow auth-glow-two" />
      <section className="auth-card">
        <div className="auth-brand"><span className="auth-brand-mark">✳</span> genesis<span>.</span></div>
        <p className="auth-eyebrow">YOUR AI WEBSITE STUDIO</p>
        <h1>{mode === "signup" ? "Make room for your next big idea." : "Welcome back."}</h1>
        <p className="auth-description">{mode === "signup" ? "Create your account and start building websites that are yours." : "Sign in to return to your ideas, websites, and workspace."}</p>

        <button className="auth-google-button" type="button" onClick={handleGoogleSignIn} disabled={Boolean(busy)}>
          <span className="auth-google-g">G</span>
          {busy === "google" ? "Connecting to Google…" : "Continue with Google"}
        </button>

        <div className="auth-divider"><span /> <small>OR CONTINUE WITH EMAIL</small> <span /></div>

        <form className="auth-form" onSubmit={handleEmailSubmit}>
          <label htmlFor="genesis-email">Email address</label>
          <input id="genesis-email" type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="you@example.com" required />
          <label htmlFor="genesis-password">Password</label>
          <input id="genesis-password" type="password" autoComplete={mode === "signup" ? "new-password" : "current-password"} value={password} onChange={(event) => setPassword(event.target.value)} placeholder={mode === "signup" ? "At least 8 characters" : "Enter your password"} minLength={mode === "signup" ? 8 : 1} required />
          <button className="auth-submit-button" type="submit" disabled={Boolean(busy)}>
            {busy === "email" ? "Please wait…" : mode === "signup" ? "Create account" : "Sign in"}
          </button>
        </form>

        {error && <div className="auth-message auth-error" role="alert">{error}</div>}
        {message && <div className="auth-message auth-success" role="status">{message}</div>}

        <p className="auth-mode-switch">
          {mode === "signup" ? "Already have an account?" : "New to Genesis?"}
          <button type="button" onClick={() => changeMode(mode === "signup" ? "signin" : "signup")}>
            {mode === "signup" ? "Sign in" : "Create an account"}
          </button>
        </p>
        <p className="auth-legal">By continuing, you agree to use Genesis responsibly. Your workspace is being prepared for your account.</p>
      </section>
      <footer className="auth-footer">GENESIS <span>·</span> BUILD SOMETHING MEANINGFUL</footer>
    </main>
  );
}
