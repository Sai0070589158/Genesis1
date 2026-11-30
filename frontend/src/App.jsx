import { useState } from "react";
import { ArrowUpRight, Github, Globe2, Sparkles, WandSparkles } from "lucide-react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export default function App() {
  const [prompt, setPrompt] = useState("");
  const [status, setStatus] = useState("idle");
  const [message, setMessage] = useState("");

  async function handleGenerate(event) {
    event.preventDefault();
    if (prompt.trim().length < 10) {
      setMessage("Please describe your website in at least 10 characters.");
      return;
    }
    setStatus("loading");
    setMessage("");
    try {
      const response = await fetch(`${API_BASE}/api/generate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Request failed");
      setMessage(data.message || "Request received.");
      setStatus("success");
    } catch (error) {
      setMessage(error.message || "Could not connect to GENESIS API.");
      setStatus("error");
    }
  }

  return (
    <main className="shell">
      <nav className="topbar">
        <a className="brand" href="#"><span className="brand-mark"><WandSparkles size={19} /></span> GENESIS</a>
        <span className="version">AI WEBSITE GENERATION ENGINE</span>
        <a className="github-link" href="https://github.com/Sai0070589158/Genesis1" target="_blank" rel="noreferrer"><Github size={16}/> Source <ArrowUpRight size={14}/></a>
      </nav>
      <section className="hero">
        <div className="eyebrow"><span className="pulse" /> FROM PROMPT TO PUBLISHED WEBSITE</div>
        <h1>Imagine it.<br/><span>GENESIS builds it.</span></h1>
        <p className="intro">Describe the website you want. GENESIS will plan, develop, validate, push to GitHub, and publish it for the world.</p>
        <form className="prompt-card" onSubmit={handleGenerate}>
          <label htmlFor="prompt">WHAT SHOULD WE BUILD?</label>
          <textarea id="prompt" value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="Build a modern hotel booking website with room listings, pricing, a photo gallery, and a contact page..." rows={5} />
          <div className="prompt-footer">
            <span>{prompt.length}/6000 characters</span>
            <button type="submit" disabled={status === "loading"}><Sparkles size={16}/>{status === "loading" ? "Connecting..." : "Generate website"}<ArrowUpRight size={16}/></button>
          </div>
        </form>
        {message && <div className={`notice ${status}`} role="status">{message}</div>}
      </section>
      <section className="pipeline">
        <div className="section-heading"><span>THE GENESIS PIPELINE</span><span>END-TO-END AUTOMATION</span></div>
        <div className="steps">
          <div className="step"><span>01</span><Sparkles/><strong>Understand</strong><small>Prompt & planning</small></div>
          <div className="step"><span>02</span><WandSparkles/><strong>Develop</strong><small>AI code generation</small></div>
          <div className="step"><span>03</span><Globe2/><strong>Validate</strong><small>Build & quality checks</small></div>
          <div className="step"><span>04</span><Github/><strong>Publish</strong><small>GitHub & live URL</small></div>
        </div>
      </section>
      <footer>GENESIS <span>·</span> AI-POWERED WEBSITE GENERATION</footer>
    </main>
  );
}
