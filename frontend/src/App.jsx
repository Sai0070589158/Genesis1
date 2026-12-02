import React, { useEffect, useState } from "react";
import { authenticatedFetch } from "./lib/api.js";
import {
  ArrowDown, ArrowLeft, ArrowRight, ArrowUpRight, BriefcaseBusiness, Check,
  CheckCircle2, ChevronDown, CircleHelp, Clock3, Code2, Copy, Eye, FileCode2,
  FolderOpen, Github, Globe2, LayoutTemplate, Layers3, ListTree, LockKeyhole,
  Monitor, Plus, Pencil, Rocket, Settings2, ShieldCheck, Sparkles, Store, Trash2,
  ExternalLink, WandSparkles, RefreshCw, Palette
} from "lucide-react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const DEFAULT_DESIGN_COLORS = {
  background: "#f4f0d8",
  text: "#142b43",
  accent: "#d8b43c"
};
const DESIGN_OVERRIDE_START = "/* GENESIS VISUAL THEME START */";
const DESIGN_OVERRIDE_END = "/* GENESIS VISUAL THEME END */";

function getSavedDesignColors(cssText) {
  const colors = { ...DEFAULT_DESIGN_COLORS };
  for (const key of Object.keys(colors)) {
    const match = cssText.match(new RegExp("--genesis-editor-" + key + ":\\s*(#[0-9a-fA-F]{6})\\s*;"));
    if (match) colors[key] = match[1];
  }
  return colors;
}

function createDesignOverrideCss(cssText, colors) {
  const safeColors = Object.fromEntries(
    Object.entries(colors).map(([key, value]) => [
      key,
      /^#[0-9a-fA-F]{6}$/.test(value) ? value : DEFAULT_DESIGN_COLORS[key]
    ])
  );
  let base = cssText;
  const start = base.indexOf(DESIGN_OVERRIDE_START);
  const end = base.indexOf(DESIGN_OVERRIDE_END);
  if (start >= 0 && end > start) {
    base = (base.slice(0, start) + base.slice(end + DESIGN_OVERRIDE_END.length)).trimEnd();
  }
  const block = [
    DESIGN_OVERRIDE_START,
    ":root {",
    "  --genesis-editor-background: " + safeColors.background + ";",
    "  --genesis-editor-text: " + safeColors.text + ";",
    "  --genesis-editor-accent: " + safeColors.accent + ";",
    "}",
    "html, body, #root, .page, .site {",
    "  background-color: var(--genesis-editor-background) !important;",
    "}",
    "body, body p, body li, body h1, body h2, body h3, body h4, body h5, body h6 {",
    "  color: var(--genesis-editor-text) !important;",
    "}",
    "button, input[type='button'], input[type='submit'], .btn, .button, .cta, [class*='button'] {",
    "  background-color: var(--genesis-editor-accent) !important;",
    "  border-color: var(--genesis-editor-accent) !important;",
    "  color: #14243a !important;",
    "}",
    "a:not([class*='button']) { color: var(--genesis-editor-accent) !important; }",
    DESIGN_OVERRIDE_END
  ].join("\n");
  return (base ? base + "\n\n" : "") + block + "\n";
}

const examples = [
  "A modern portfolio website for a product designer",
  "A premium hotel booking website",
  "A website for my wholesale business"
];

const templates = [
  {
    name: "Personal portfolio",
    type: "PORTFOLIO",
    description: "Showcase your work, skills, and story.",
    icon: BriefcaseBusiness,
    prompt: "Create a modern personal portfolio website with an about section, selected projects, skills, experience, and a contact form."
  },
  {
    name: "SaaS landing page",
    type: "SAAS",
    description: "Present your product with a clear call to action.",
    icon: Layers3,
    prompt: "Create a polished SaaS landing page with a strong hero section, product features, pricing plans, testimonials, and a signup call to action."
  },
  {
    name: "Restaurant website",
    type: "RESTAURANT",
    description: "Put your menu, atmosphere, and location up front.",
    icon: Store,
    prompt: "Create an elegant restaurant website with a hero image, menu categories, featured dishes, opening hours, location, and reservations contact."
  },
  {
    name: "Online store",
    type: "E-COMMERCE",
    description: "Give your products a clean storefront.",
    icon: Globe2,
    prompt: "Create a modern online store with a product grid, category filters, product details, shopping cart layout, and customer support section."
  }
];

function Sidebar({ activeView, onNavigate, projectCount = 0 }) {
  return (
    <aside className="sidebar">
      <a className="brand" href="#home" onClick={() => onNavigate("create")}>
        <span className="brand-symbol"><WandSparkles size={19} strokeWidth={2.2} /></span>
        <span>genesis<span className="brand-period">.</span></span>
      </a>

      <div className="workspace-switcher">
        <div className="workspace-avatar">G</div>
        <div className="workspace-copy">
          <strong>My workspace</strong>
          <span>Personal plan</span>
        </div>
        <ChevronDown size={15} />
      </div>

      <div className="side-label">WORKSPACE</div>
      <nav className="side-nav" aria-label="Main navigation">
        <button className={activeView === "create" ? "nav-item active" : "nav-item"} onClick={() => onNavigate("create")}>
          <Plus size={17} /><span>New website</span>
        </button>
        <button className={activeView === "projects" ? "nav-item active" : "nav-item"} onClick={() => onNavigate("projects")}>
          <FolderOpen size={17} /><span>My projects</span><span className="nav-count">{projectCount}</span>
        </button>
        <button className={activeView === "templates" ? "nav-item active" : "nav-item"} onClick={() => onNavigate("templates")}>
          <LayoutTemplate size={17} /><span>Templates</span>
        </button>
      </nav>

      <div className="sidebar-bottom">
        <div className="help-card">
          <span className="help-icon"><CircleHelp size={17} /></span>
          <div><strong>Need a hand?</strong><span>Explore the project guide</span></div>
          <ArrowUpRight size={14} />
        </div>
        <div className="profile-row">
          <div className="profile-avatar">SS</div>
          <div className="profile-copy"><strong>Your account</strong><span>Workspace owner</span></div>
          <Settings2 size={16} className="profile-settings" />
        </div>
      </div>
    </aside>
  );
}

function PageHeader({ title, description }) {
  return (
    <div className="page-header">
      <div>
        <div className="breadcrumb">WORKSPACE <span>/</span> {title.toUpperCase()}</div>
        <h2>{title}</h2>
        <p>{description}</p>
      </div>
      <a className="github-button" href="https://github.com/Sai0070589158/Genesis1" target="_blank" rel="noreferrer">
        <Github size={16} /> <span>GitHub</span><ArrowUpRight size={14} />
      </a>
    </div>
  );
}

function PipelineCard() {
  const steps = [
    ["01", "Describe your idea", "Tell us what you want to build", "complete"],
    ["02", "AI builds your site", "Pages, layout, and code", "upcoming"],
    ["03", "Review your website", "Preview and refine the result", "upcoming"],
    ["04", "Publish it online", "GitHub repository and live link", "upcoming"]
  ];
  return (
    <section className="pipeline-card">
      <div className="panel-heading">
        <div><span className="panel-kicker">THE PROCESS</span><h3>From idea to live site</h3></div>
        <span className="sparkle-bubble"><Sparkles size={16} /></span>
      </div>
      <div className="pipeline-list">
        {steps.map(([number, title, description, state], index) => (
          <div className={`pipeline-step ${state}`} key={number}>
            <div className="pipeline-marker">{state === "complete" ? <Check size={14} /> : number}</div>
            <div className="pipeline-text"><strong>{title}</strong><span>{description}</span></div>
            {index === 0 && <span className="ready-label">READY</span>}
          </div>
        ))}
      </div>
      <div className="pipeline-foot"><ShieldCheck size={15} /><span>Your GitHub token stays private and secure.</span></div>
    </section>
  );
}

function CreateView({ prompt, setPrompt, onChooseTemplate, notice, onGenerate }) {
  useEffect(() => {
    const elements = document.querySelectorAll(".scroll-reveal");
    if (!("IntersectionObserver" in window)) {
      elements.forEach((element) => element.classList.add("is-visible"));
      return undefined;
    }
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.14, rootMargin: "0px 0px -40px 0px" }
    );
    elements.forEach((element) => observer.observe(element));
    return () => observer.disconnect();
  }, []);

  return (
    <>
      <PageHeader title="Create a website" description="Turn your idea into a website. You bring the vision, GENESIS brings it to life." />
      <div className="experience-page">
        <section className="immersive-hero">
          <div className="hero-ambient hero-ambient-one" />
          <div className="hero-ambient hero-ambient-two" />
          <div className="hero-grid-glow" />
          <div className="hero-main-grid">
            <div className="hero-copy">
              <div className="hero-eyebrow"><span className="live-dot" /> YOUR AI WEBSITE STUDIO <span className="eyebrow-line" /></div>
              <h1>Make it real.<br /><span>Make it GENESIS.</span></h1>
              <p className="hero-description">One good idea is all it takes. Describe what you imagine and watch it become a website you can share with the world.</p>
              <div className="hero-actions">
                <a className="hero-scroll-link" href="#how-it-works">Explore the experience <ArrowDown size={15} /></a>
                <span className="hero-note"><Sparkles size={13} /> From prompt to published</span>
              </div>
            </div>

            <div className="hero-visual" aria-label="Illustration of a website being designed">
              <div className="visual-aura" />
              <div className="float-orbit orbit-a" />
              <div className="float-orbit orbit-b" />
              <div className="float-card design-card">
                <div className="mock-browser-bar">
                  <span className="browser-dots"><i /><i /><i /></span>
                  <span className="browser-address">your-next-idea.site</span>
                  <span className="browser-menu"><i /><i /><i /></span>
                </div>
                <div className="mock-site">
                  <div className="mock-site-nav"><span className="mock-logo" /><span /><span /><span /><b /></div>
                  <div className="mock-site-hero">
                    <div className="mock-kicker" />
                    <div className="mock-title-line wide" />
                    <div className="mock-title-line short" />
                    <div className="mock-copy-line" />
                    <div className="mock-action" />
                  </div>
                  <div className="mock-site-bottom"><span /><span /><span /></div>
                </div>
                <div className="design-card-caption"><span className="caption-live" /> LIVE PREVIEW <span>01 / 04</span></div>
              </div>
              <div className="float-card ai-float-card">
                <span className="float-icon"><Sparkles size={14} /></span>
                <div><strong>AI architect</strong><span>Designing your layout</span></div>
                <span className="float-status">ACTIVE</span>
              </div>
              <div className="float-card code-float-card">
                <div className="code-card-head"><Code2 size={13} /> <span>App.jsx</span><span className="code-ready"><Check size={11} /> ready</span></div>
                <div className="code-lines"><i /><i /><i /><i /><i /></div>
              </div>
              <div className="float-card quality-float-card"><span className="quality-check"><Check size={13} /></span><span><strong>Responsive layout</strong><small>Desktop · Tablet · Mobile</small></span></div>
              <div className="visual-spark spark-a">✳</div><div className="visual-spark spark-b">✦</div>
            </div>
          </div>

          <form className="prompt-composer hero-composer" onSubmit={onGenerate}>
            <div className="composer-topline"><span><Sparkles size={15} /> TELL US WHAT YOU'RE IMAGINING</span><span className="composer-hint">A GOOD BRIEF MAKES A GREAT WEBSITE</span></div>
            <textarea
              aria-label="Describe the website you want to create"
              maxLength={6000}
              value={prompt}
              onChange={(event) => setPrompt(event.target.value)}
              placeholder="Build a modern website for... Include... Make it feel..."
              rows={4}
            />
            <div className="composer-bottom">
              <span className="character-count">{prompt.length.toLocaleString("en-IN")} / 6,000</span>
              <button className="generate-button hero-generate-button" type="submit"><WandSparkles size={16} /> Start building <ArrowRight size={16} /></button>
            </div>
          </form>
          {notice && <div className="inline-notice" role="status"><Sparkles size={16} /><span>{notice}</span></div>}
          <div className="hero-prompt-suggestions">
            <span className="suggestion-label">OR START WITH AN IDEA</span>
            <div className="example-chips">
              {examples.map((example) => (
                <button key={example} type="button" className="example-chip" onClick={() => setPrompt(example)}>
                  <Plus size={13} />{example}
                </button>
              ))}
            </div>
          </div>
          <a className="scroll-cue" href="#how-it-works"><span>SCROLL TO EXPLORE</span><ArrowDown size={14} /></a>
        </section>

        <section className="story-section scroll-reveal" id="how-it-works">
          <div className="story-heading">
            <div className="story-index">01 <span>/ THE IDEA</span></div>
            <div className="story-heading-copy">
              <span className="section-overline">YOU BRING THE VISION</span>
              <h2>Start with a sentence.<br /><span>Go anywhere.</span></h2>
              <p>No blank canvas. No complicated setup. Just explain what you want in your own words and let GENESIS help shape the first version.</p>
            </div>
          </div>
          <div className="idea-showcase">
            <div className="idea-note">
              <div className="idea-note-top"><span className="idea-spark"><Sparkles size={15} /></span><span>YOUR IDEA, IN YOUR WORDS</span><span className="note-dots">•••</span></div>
              <p>“A calm, premium website for a boutique hotel. Warm photography, beautiful rooms, and a simple booking experience.”</p>
              <div className="idea-tags"><span>Visual direction</span><span>Pages & sections</span><span>Functionality</span></div>
            </div>
            <div className="idea-transform"><span /><ArrowRight size={22} /><span /></div>
            <div className="idea-result">
              <div className="result-top"><span className="result-orb"><WandSparkles size={14} /></span><span>GENESIS UNDERSTANDS</span><span className="result-ready"><Check size={11} /> BRIEF READY</span></div>
              <div className="result-blocks"><i /><i /><i /></div>
              <div className="result-lines"><i /><i /></div>
              <div className="result-bottom"><span>Structure</span><span>Style</span><span>Content</span></div>
            </div>
          </div>
        </section>

        <section className="build-story-section scroll-reveal">
          <div className="story-index">02 <span>/ THE BUILD</span></div>
          <div className="build-story-heading">
            <div><span className="section-overline">THOUGHTFUL BY DESIGN</span><h2>From rough idea<br />to <span>real structure.</span></h2></div>
            <p>GENESIS breaks the work into clear stages, so every page has a purpose and every detail feels connected.</p>
          </div>
          <div className="build-cards">
            <article className="build-card build-card-featured">
              <div className="build-card-number">01 — PLAN</div>
              <div className="build-icon"><Layers3 size={21} /></div>
              <h3>Find the shape<br />of your idea.</h3>
              <p>Map out the pages, sections, content, and flow before the first line of code.</p>
              <div className="plan-mini"><span /><span /><span /></div>
            </article>
            <article className="build-card">
              <div className="build-card-number">02 — DESIGN</div>
              <div className="build-icon"><Sparkles size={21} /></div>
              <h3>Give it a<br />distinctive feel.</h3>
              <p>Bring together color, typography, layout, and visual details that fit your brief.</p>
              <div className="design-mini"><i /><i /><i /><i /></div>
            </article>
            <article className="build-card">
              <div className="build-card-number">03 — DEVELOP</div>
              <div className="build-icon"><Code2 size={21} /></div>
              <h3>Turn design<br />into working code.</h3>
              <p>Generate the React project, then build and validate the result.</p>
              <div className="develop-mini"><span>const</span> website <b>=</b> <em>create()</em><small>✓ components ready</small></div>
            </article>
          </div>
        </section>

        <section className="publish-story-section scroll-reveal">
          <div className="publish-story-copy">
            <div className="story-index">03 <span>/ THE LAUNCH</span></div>
            <span className="section-overline">MADE TO GO FURTHER</span>
            <h2>Your idea deserves<br />to be <span>out in the world.</span></h2>
            <p>When your website is ready, GENESIS is designed to publish the source to GitHub and make the finished site shareable.</p>
            <div className="launch-points"><span><Check size={14} /> Your own source repository</span><span><Check size={14} /> A shareable live website</span></div>
          </div>
          <div className="launch-visual">
            <div className="launch-glow" />
            <div className="launch-window">
              <div className="launch-window-top"><span><i /><i /><i /></span><span>GENESIS / DEPLOYMENT</span><span className="launch-window-menu">•••</span></div>
              <div className="launch-success"><span className="launch-success-icon"><Rocket size={22} /></span><span className="launch-overline">THE NEXT CHAPTER</span><strong>Ready for the world.</strong><small>Source code · Build · Publish</small></div>
              <div className="launch-connectors"><div><Github size={17} /><span><b>GitHub</b><small>Source repository</small></span><Check size={15} /></div><div><Globe2 size={17} /><span><b>Live website</b><small>Your shareable link</small></span><ArrowUpRight size={15} /></div></div>
            </div>
            <div className="launch-float-chip"><span className="launch-chip-dot" /> YOUR NEXT IDEA IS WAITING</div>
          </div>
        </section>

        <section className="templates-preview scroll-reveal" id="templates">
          <div className="section-title-row"><div><span className="panel-kicker">A HEAD START</span><h3>Not sure where to begin?</h3></div><button className="text-link" onClick={() => onChooseTemplate(null)}>Explore all templates <ArrowRight size={15} /></button></div>
          <p className="template-section-description">Choose a direction. Make it yours. Let GENESIS take it from there.</p>
          <div className="template-grid">
            {templates.slice(0, 3).map((template) => {
              const Icon = template.icon;
              return (
                <button className="template-card" key={template.name} onClick={() => onChooseTemplate(template)}>
                  <div className="template-icon"><Icon size={19} /></div>
                  <span className="template-type">{template.type}</span>
                  <strong>{template.name}</strong>
                  <p>{template.description}</p>
                  <span className="template-arrow"><ArrowUpRight size={15} /></span>
                </button>
              );
            })}
          </div>
        </section>

        <section className="final-cta scroll-reveal">
          <div className="cta-glow" />
          <span className="section-overline">YOUR NEXT BIG IDEA STARTS HERE</span>
          <h2>Ready to make<br /><span>something real?</span></h2>
          <p>Describe what you have in mind. Your first version starts with one prompt.</p>
          <button className="generate-button" onClick={() => document.querySelector(".hero-composer textarea")?.focus()}><WandSparkles size={16} /> Write your first prompt <ArrowUpRight size={15} /></button>
        </section>
      </div>
    </>
  );
}

function TemplatesView({ onChooseTemplate }) {
  return (
    <>
      <PageHeader title="Templates" description="Choose a starting point. GENESIS will adapt it to your idea." />
      <div className="subpage-intro"><span className="welcome-tag"><LayoutTemplate size={14} /> CURATED STARTING POINTS</span><h1>A good idea deserves<br /><span>a great starting point.</span></h1><p>Pick a direction and customize it with your own prompt.</p></div>
      <div className="all-templates-grid">
        {templates.map((template) => {
          const Icon = template.icon;
          return (
            <button className="template-card large" key={template.name} onClick={() => onChooseTemplate(template)}>
              <div className="template-large-top"><div className="template-icon"><Icon size={20} /></div><span className="template-type">{template.type}</span></div>
              <strong>{template.name}</strong><p>{template.description}</p><span className="template-use">Use this direction <ArrowRight size={15} /></span>
            </button>
          );
        })}
      </div>
    </>
  );
}

function formatProjectDate(value) {
  if (!value) return "Date unavailable";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Date unavailable";
  return date.toLocaleDateString(undefined, {
    year: "numeric", month: "short", day: "numeric"
  });
}

function formatActivityDate(value) {
  if (!value) return "Time unavailable";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Time unavailable";
  return date.toLocaleString(undefined, {
    year: "numeric", month: "short", day: "numeric",
    hour: "numeric", minute: "2-digit"
  });
}

function ProjectsView({
  projects, loading, error, openingProjectId, renamingProjectId,
  onNavigate, onOpenProject, onRenameProject, onDeleteProject
}) {
  const [editingProjectId, setEditingProjectId] = useState("");
  const [editingName, setEditingName] = useState("");
  const [renameError, setRenameError] = useState("");
  const [expandedActivityProjectId, setExpandedActivityProjectId] = useState("");

  function beginRename(project) {
    setEditingProjectId(project.project_id);
    setEditingName(project.project_name);
    setRenameError("");
  }

  async function submitRename(event, projectId) {
    event.preventDefault();
    const cleanName = editingName.trim();
    if (cleanName.length < 2 || cleanName.length > 60) {
      setRenameError("Project names must contain 2–60 characters.");
      return;
    }
    const result = await onRenameProject(projectId, cleanName);
    if (result) {
      setEditingProjectId("");
      setEditingName("");
      setRenameError("");
    } else {
      setRenameError("The project could not be renamed. Please try again.");
    }
  }

  return (
    <>
      <PageHeader title="My projects" description="Your generated websites, saved in this GENESIS workspace." />
      <div className="projects-toolbar">
        <div><span className="panel-kicker">PROJECT LIBRARY</span><strong>{projects.length} {projects.length === 1 ? "website" : "websites"} saved</strong></div>
        <button className="generate-button projects-new-button" onClick={() => onNavigate("create")}><Plus size={15} /> New website <ArrowRight size={15} /></button>
      </div>

      {loading && (
        <div className="projects-feedback"><span className="workspace-spinner" /><p>Loading your saved websites…</p></div>
      )}
      {!loading && error && (
        <div className="projects-error"><ShieldCheck size={17} /><span>{error}</span></div>
      )}
      {!loading && !error && projects.length === 0 && (
        <div className="empty-projects">
          <div className="empty-art"><div className="empty-art-back" /><div className="empty-art-front"><FileCode2 size={36} /></div><Sparkles className="empty-sparkle" size={20} /></div>
          <span className="panel-kicker">A CLEAN SLATE</span>
          <h1>Your next big idea<br /><span>starts right here.</span></h1>
          <p>You haven't created a website yet. Start with a prompt and your projects will show up here.</p>
          <button className="generate-button" onClick={() => onNavigate("create")}><Plus size={16} /> Create your first website <ArrowRight size={16} /></button>
        </div>
      )}
      {!loading && !error && projects.length > 0 && (
        <div className="saved-project-grid">
          {projects.map((project) => {
            const isEditing = editingProjectId === project.project_id;
            return (
              <article className="saved-project-card" key={project.project_id}>
                <div className="saved-project-card-top">
                  <div className="saved-project-mark"><FileCode2 size={20} /></div>
                  <div className="saved-project-statuses">
                    <span className={project.build_ready ? "project-status ready" : "project-status"}>{project.build_ready ? "BUILD READY" : "SOURCE SAVED"}</span>
                    {project.published && <span className={project.published_outdated ? "project-status outdated" : "project-status published"}>{project.published_outdated ? "UPDATE NEEDED" : "PUBLISHED"}</span>}
                  </div>
                </div>
                {isEditing ? (
                  <form className="project-rename-form" onSubmit={(event) => void submitRename(event, project.project_id)}>
                    <label htmlFor={"rename-" + project.project_id}>Project name</label>
                    <input
                      id={"rename-" + project.project_id}
                      value={editingName}
                      onChange={(event) => setEditingName(event.target.value)}
                      maxLength={60}
                      autoFocus
                    />
                    {renameError && <span className="project-inline-error">{renameError}</span>}
                    <div className="project-card-actions">
                      <button type="submit" className="project-action primary" disabled={renamingProjectId === project.project_id}>{renamingProjectId === project.project_id ? "Saving…" : "Save name"}</button>
                      <button type="button" className="project-action" onClick={() => { setEditingProjectId(""); setRenameError(""); }}>Cancel</button>
                    </div>
                  </form>
                ) : (
                  <>
                    <h3>{project.project_name}</h3>
                    <p className="saved-project-meta">Updated {formatProjectDate(project.updated_at)}</p>
                    <div className="saved-project-links">
                      {project.website_url && <a href={project.website_url} target="_blank" rel="noreferrer"><Globe2 size={13} /> Live website <ExternalLink size={11} /></a>}
                      {project.repository_url && <a href={project.repository_url} target="_blank" rel="noreferrer"><Github size={13} /> Repository <ExternalLink size={11} /></a>}
                    </div>
                    <div className="project-card-actions">
                      <button className="project-action primary" onClick={() => onOpenProject(project.project_id)} disabled={openingProjectId === project.project_id}>
                        {openingProjectId === project.project_id ? "Opening…" : "Open project"} <ArrowRight size={14} />
                      </button>
                      <button className="project-action icon-only" onClick={() => beginRename(project)} title="Rename project" aria-label={"Rename " + project.project_name}><Pencil size={14} /></button>
                      <button className="project-action icon-only danger" onClick={() => onDeleteProject(project.project_id, project.project_name)} title="Delete project" aria-label={"Delete " + project.project_name}><Trash2 size={14} /></button>
                    </div>
                    <button
                      type="button"
                      className="project-history-toggle"
                      aria-expanded={expandedActivityProjectId === project.project_id}
                      onClick={() => setExpandedActivityProjectId((current) => current === project.project_id ? "" : project.project_id)}
                    >
                      <span><Clock3 size={13} /> Activity history <b>{project.activity?.length || 0}</b></span>
                      <ChevronDown size={14} className={expandedActivityProjectId === project.project_id ? "expanded" : ""} />
                    </button>
                    {expandedActivityProjectId === project.project_id && (
                      <div className="project-activity-panel">
                        {project.activity?.length ? (
                          <ol className="project-activity-list">
                            {project.activity.map((activity, index) => (
                              <li key={activity.occurred_at + "-" + activity.event_type + "-" + index}>
                                <span className={"project-activity-dot " + activity.event_type} />
                                <div>
                                  <strong>{activity.message}</strong>
                                  <time dateTime={activity.occurred_at}>{formatActivityDate(activity.occurred_at)}</time>
                                </div>
                              </li>
                            ))}
                          </ol>
                        ) : (
                          <p className="project-activity-empty">No activity recorded yet. New project actions will appear here.</p>
                        )}
                      </div>
                    )}
                  </>
                )}
              </article>
            );
          })}
        </div>
      )}
    </>
  );
}

function GenerationWorkspace({
  prompt, plan, planningStatus, planningError,
  generatedProject, generationStatus, generationError,
  buildStatus, buildError, publishStatus, publishError, publishedProject,
  onEditBrief, onRetryPlanning, onGenerateCode, onRetryGeneration,
  onBuildProject, onRetryBuild, onPublishProject, onSaveProjectFile, onReplaceWebsiteText
}) {
  const [activeTab, setActiveTab] = useState("preview");
  const [activeFilePath, setActiveFilePath] = useState("src/App.jsx");
  const [copied, setCopied] = useState(false);
  const [copiedFile, setCopiedFile] = useState(false);
  const [isEditingFile, setIsEditingFile] = useState(false);
  const [editedFileContent, setEditedFileContent] = useState("");
  const [savingFile, setSavingFile] = useState(false);
  const [fileSaveError, setFileSaveError] = useState("");
  const [fileSaveNotice, setFileSaveNotice] = useState("");
  const [previewVersion, setPreviewVersion] = useState(() => Date.now());
  const [previewUrl, setPreviewUrl] = useState("");
  const [previewError, setPreviewError] = useState("");
  const [designColors, setDesignColors] = useState(DEFAULT_DESIGN_COLORS);
  const [designDirty, setDesignDirty] = useState(false);
  const [designSaving, setDesignSaving] = useState(false);
  const [designError, setDesignError] = useState("");
  const [designNotice, setDesignNotice] = useState("");
  const [findWebsiteText, setFindWebsiteText] = useState("");
  const [replaceWebsiteText, setReplaceWebsiteText] = useState("");
  const [textReplaceSaving, setTextReplaceSaving] = useState(false);
  const [textReplaceError, setTextReplaceError] = useState("");
  const [textReplaceNotice, setTextReplaceNotice] = useState("");

  useEffect(() => {
    if (generatedProject && generatedProject.files && generatedProject.files.length) {
      const preferred = generatedProject.files.find((file) => file.path === "src/App.jsx");
      setActiveFilePath(preferred ? preferred.path : generatedProject.files[0].path);
      setActiveTab("code");
    }
  }, [generatedProject?.project_id]);

  useEffect(() => {
    if (buildStatus === "success") {
      setActiveTab("preview");
      setPreviewVersion(Date.now());
    }
  }, [buildStatus]);

  useEffect(() => {
    let cancelled = false;
    setPreviewUrl("");
    setPreviewError("");
    if (buildStatus !== "success" || !generatedProject?.project_id) return undefined;

    async function authorizePreview() {
      try {
        const response = await authenticatedFetch(
          API_BASE + "/api/projects/" + encodeURIComponent(generatedProject.project_id) + "/preview-token",
          { method: "POST" }
        );
        const data = await response.json().catch(() => ({}));
        if (!response.ok || !data.token) {
          throw new Error(data.detail || "Could not authorize the website preview.");
        }
        if (!cancelled) {
          setPreviewUrl(
            API_BASE + "/api/projects/" + encodeURIComponent(generatedProject.project_id) +
            "/preview/?token=" + encodeURIComponent(data.token) + "&v=" + previewVersion
          );
        }
      } catch (error) {
        if (!cancelled) {
          setPreviewError(error instanceof Error ? error.message : "Could not authorize the website preview.");
        }
      }
    }

    void authorizePreview();
    return () => { cancelled = true; };
  }, [buildStatus, generatedProject?.project_id, previewVersion]);

  const activeFile = generatedProject && generatedProject.files
    ? (generatedProject.files.find((file) => file.path === activeFilePath) || generatedProject.files[0])
    : null;
  const projectStyles = generatedProject?.files?.find((file) => file.path === "src/styles.css")?.content || "";
  const textMatchFiles = findWebsiteText
    ? (generatedProject?.files || [])
      .filter((file) => file.path === "index.html" || (
        file.path.startsWith("src/") && /\.(jsx|js)$/i.test(file.path)
      ))
      .map((file) => ({ path: file.path, count: file.content.split(findWebsiteText).length - 1 }))
      .filter((item) => item.count > 0)
    : [];
  const textMatchCount = textMatchFiles.reduce((total, item) => total + item.count, 0);

  useEffect(() => {
    if (!generatedProject) return;
    setDesignColors(getSavedDesignColors(projectStyles));
    setDesignDirty(false);
    setDesignError("");
    setDesignNotice("");
  }, [generatedProject?.project_id, projectStyles]);

  async function saveDesignColors() {
    if (!generatedProject || !onSaveProjectFile) return;
    setDesignSaving(true);
    setDesignError("");
    setDesignNotice("");
    try {
      const nextCss = createDesignOverrideCss(projectStyles, designColors);
      const saved = await onSaveProjectFile("src/styles.css", nextCss);
      if (!saved) throw new Error("The design settings could not be saved.");
      setDesignDirty(false);
      setDesignNotice("Design saved locally. Rebuild the website to refresh the preview.");
    } catch (error) {
      setDesignError(error instanceof Error ? error.message : "The design settings could not be saved.");
    } finally {
      setDesignSaving(false);
    }
  }

  useEffect(() => {
    setIsEditingFile(false);
    setEditedFileContent(activeFile?.content || "");
    setFileSaveError("");
    setFileSaveNotice("");
  }, [activeFile?.path, activeFile?.content]);

  async function saveActiveFile() {
    if (!activeFile || !onSaveProjectFile) return;
    setSavingFile(true);
    setFileSaveError("");
    setFileSaveNotice("");
    try {
      const saved = await onSaveProjectFile(activeFile.path, editedFileContent);
      if (!saved) throw new Error("The source file could not be saved.");
      setIsEditingFile(false);
      setFileSaveNotice("Saved locally. Rebuild the website to refresh the preview.");
    } catch (error) {
      setFileSaveError(error instanceof Error ? error.message : "The source file could not be saved.");
    } finally {
      setSavingFile(false);
    }
  }

  async function replaceWebsitePhrase() {
    if (!generatedProject || !onReplaceWebsiteText || !findWebsiteText || textMatchCount === 0) return;
    setTextReplaceSaving(true);
    setTextReplaceError("");
    setTextReplaceNotice("");
    try {
      const result = await onReplaceWebsiteText(findWebsiteText, replaceWebsiteText);
      if (!result || result.replacements === 0) {
        setTextReplaceError("No matching text was changed. Refresh the project and try again.");
      } else {
        setTextReplaceNotice(
          "Updated " + result.replacements + " occurrence(s) across " + result.files_changed + " file(s). Rebuild to refresh the preview."
        );
        setFindWebsiteText("");
        setReplaceWebsiteText("");
      }
    } catch (error) {
      setTextReplaceError(error instanceof Error ? error.message : "Website text could not be updated.");
    } finally {
      setTextReplaceSaving(false);
    }
  }

  async function copyActiveFile() {
    if (!activeFile) return;
    try {
      await navigator.clipboard.writeText(activeFile.content);
      setCopiedFile(true);
      window.setTimeout(() => setCopiedFile(false), 1800);
    } catch {
      setCopiedFile(false);
    }
  }

  async function copyBrief() {
    try {
      await navigator.clipboard.writeText(prompt);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  }

  const steps = [
    { number: "01", title: "Understand your brief", description: "Extract pages, audience, and requirements.", state: planningStatus === "success" ? "complete" : planningStatus === "loading" ? "active" : planningStatus === "error" ? "error" : "pending", label: planningStatus === "success" ? "READY" : planningStatus === "loading" ? "WORKING" : planningStatus === "error" ? "RETRY" : "PENDING", icon: Eye },
    { number: "02", title: "Plan the website", description: "Create a page map and visual direction.", state: planningStatus === "success" ? "complete" : planningStatus === "loading" ? "active" : "pending", label: planningStatus === "success" ? "READY" : planningStatus === "loading" ? "WORKING" : "PENDING", icon: ListTree },
    { number: "03", title: "Generate React code", description: "Build the responsive website project.", state: generationStatus === "success" ? "complete" : generationStatus === "loading" ? "active" : generationStatus === "error" ? "error" : "pending", label: generationStatus === "success" ? "READY" : generationStatus === "loading" ? "WORKING" : generationStatus === "error" ? "RETRY" : "PENDING", icon: Code2 },
    { number: "04", title: "Build and preview", description: "Validate the production site in an isolated container.", state: buildStatus === "success" ? "complete" : buildStatus === "loading" ? "active" : buildStatus === "error" ? "error" : "pending", label: buildStatus === "success" ? "READY" : buildStatus === "loading" ? "BUILDING" : buildStatus === "error" ? "RETRY" : "PENDING", icon: Rocket },
    { number: "05", title: "Publish to GitHub Pages", description: "Create a repository and queue the Pages workflow.", state: publishStatus === "success" ? "complete" : publishStatus === "loading" ? "active" : publishStatus === "error" ? "error" : "pending", label: publishStatus === "success" ? "QUEUED" : publishStatus === "loading" ? "PUBLISHING" : publishStatus === "error" ? "RETRY" : "PENDING", icon: Github }
  ];

  const statusTitle = publishStatus === "success"
    ? "GitHub Pages deployment is queued."
    : publishStatus === "loading"
      ? "Publishing your website to GitHub."
      : publishStatus === "error"
        ? "GitHub publishing needs attention."
        : buildStatus === "success"
          ? "Website preview is live."
    : buildStatus === "loading"
      ? "Building your website."
      : buildStatus === "error"
        ? "Build validation needs attention."
        : generationStatus === "success"
          ? "React project generated."
          : generationStatus === "loading"
            ? "Generating your website."
            : generationStatus === "error"
              ? "Code generation needs attention."
              : planningStatus === "success"
                ? "Website plan created."
                : planningStatus === "loading"
                  ? "Planning your website."
                  : planningStatus === "error"
                    ? "Planning needs attention."
                    : "Ready when you are.";
  const activeStatus = publishStatus !== "idle" ? publishStatus : buildStatus !== "idle" ? buildStatus : generationStatus !== "idle" ? generationStatus : planningStatus;

  return (
    <section className="generation-workspace">
      <div className="workspace-heading">
        <div>
          <div className="breadcrumb">WORKSPACE <span>/</span> NEW WEBSITE <span>/</span> BUILD STUDIO</div>
          <div className="workspace-title-line">
            <button className="back-to-brief" onClick={onEditBrief} aria-label="Back to prompt editor"><ArrowLeft size={16} /></button>
            <div><h2>Your build workspace</h2><p>Review your website plan and follow the steps toward a live website.</p></div>
          </div>
        </div>
        <span className="workspace-mode-badge"><span /> {publishStatus === "success" ? "PUBLISH QUEUED" : publishStatus === "loading" ? "PUBLISHING WEBSITE" : publishStatus === "error" ? "PUBLISH NEEDS ATTENTION" : buildStatus === "success" ? "PREVIEW LIVE" : buildStatus === "loading" ? "BUILDING WEBSITE" : buildStatus === "error" ? "BUILD NEEDS ATTENTION" : generationStatus === "success" ? "SOURCE GENERATED" : generationStatus === "loading" ? "GENERATING CODE" : generationStatus === "error" ? "ACTION REQUIRED" : planningStatus === "success" ? "AI PLAN READY" : planningStatus === "loading" ? "AI PLANNING" : planningStatus === "error" ? "ACTION REQUIRED" : "BUILD STUDIO"}</span>
      </div>

      <div className="workspace-summary-bar">
        <div className="summary-project-mark"><WandSparkles size={18} /></div>
        <div className="summary-project-copy"><span>{plan?.site_type || "NEW PROJECT"}</span><strong>{generatedProject?.project_name || plan?.project_name || prompt.trim().replace(/\s+/g, " ").slice(0, 58)}{!plan && prompt.trim().length > 58 ? "…" : ""}</strong></div>
        <div className={`summary-status ${activeStatus}`}><span className="summary-status-dot" /> {publishStatus === "success" ? "Publishing to GitHub" : publishStatus === "loading" ? "Publishing to GitHub" : publishStatus === "error" ? "Publish failed" : buildStatus === "success" ? "Preview live" : buildStatus === "loading" ? "Building website" : buildStatus === "error" ? "Build failed" : generationStatus === "success" ? "Source ready" : generationStatus === "loading" ? "Generating code" : generationStatus === "error" ? "Generation failed" : planningStatus === "success" ? "Plan ready" : planningStatus === "loading" ? "Planning in progress" : planningStatus === "error" ? "Plan not created" : "Waiting for planner"}</div>
        <button className="summary-edit-button" onClick={onEditBrief}>Edit brief <ArrowUpRight size={13} /></button>
      </div>

      <div className="workspace-grid">
        <div className="workspace-primary">
          <div className="workspace-panel-head">
            <div><span className="panel-kicker">YOUR WEBSITE</span><h3>Build canvas</h3></div>
            <div className="canvas-toolbar"><span className="viewport-label"><Monitor size={13} /> Desktop</span><span className="canvas-zoom">100%</span></div>
          </div>

          <div className="canvas-tabs" role="tablist" aria-label="Build canvas views">
            <button role="tab" aria-selected={activeTab === "preview"} className={activeTab === "preview" ? "canvas-tab active" : "canvas-tab"} onClick={() => setActiveTab("preview")}><Eye size={14} /> Preview</button>
            <button role="tab" aria-selected={activeTab === "design"} className={activeTab === "design" ? "canvas-tab active" : "canvas-tab"} onClick={() => setActiveTab("design")} disabled={!generatedProject}><Palette size={14} /> Design</button>
            <button role="tab" aria-selected={activeTab === "text"} className={activeTab === "text" ? "canvas-tab active" : "canvas-tab"} onClick={() => setActiveTab("text")} disabled={!generatedProject}><Pencil size={14} /> Text</button>
            <button role="tab" aria-selected={activeTab === "structure"} className={activeTab === "structure" ? "canvas-tab active" : "canvas-tab"} onClick={() => setActiveTab("structure")}><ListTree size={14} /> Structure {plan && <span className="tab-count">{plan.pages.length}</span>}</button>
            <button role="tab" aria-selected={activeTab === "code"} className={activeTab === "code" ? "canvas-tab active" : "canvas-tab"} onClick={() => setActiveTab("code")}><Code2 size={14} /> Code</button>
          </div>

          {activeTab === "preview" && (
            <div className="preview-stage" role="tabpanel">
              <div className="preview-browser">
                <div className="preview-browser-top"><span className="preview-browser-dots"><i /><i /><i /></span><span className="preview-browser-url"><LockKeyhole size={10} /> your-project.preview</span><span className="preview-browser-menu">•••</span></div>
                {buildStatus === "success" && generatedProject ? (
                  <div className="generated-preview-wrap">
                    {previewUrl ? (
                      <iframe
                        className="generated-preview-frame"
                        title={generatedProject.project_name + " live preview"}
                        src={previewUrl}
                        sandbox="allow-scripts allow-forms allow-popups"
                        referrerPolicy="no-referrer"
                      />
                    ) : (
                      <div className="preview-empty-state">
                        <div className="preview-empty-icon"><span className="workspace-spinner" /></div>
                        <span className="preview-empty-kicker">{previewError ? "PREVIEW UNAVAILABLE" : "SECURING PREVIEW"}</span>
                        <p>{previewError || "Preparing a private preview for this project…"}</p>
                      </div>
                    )}
                  </div>
                ) : (
                <div className={`preview-empty-state ${planningStatus === "success" ? "plan-ready" : ""} `}>
                  <div className="preview-empty-orbit orbit-left" /><div className="preview-empty-orbit orbit-right" />
                  {planningStatus === "loading" ? (
                    <>
                      <div className="preview-empty-icon planning-icon"><span className="workspace-spinner" /></div>
                      <span className="preview-empty-kicker">GENESIS IS THINKING</span>
                      <h3>Shaping your<br /><span>website plan.</span></h3>
                      <p>Groq is interpreting your brief and organizing pages, features, and design direction.</p>
                    </>
                  ) : planningStatus === "error" ? (
                    <>
                      <div className="preview-empty-icon preview-error-icon"><Clock3 size={24} /></div>
                      <span className="preview-empty-kicker">PLANNING COULD NOT FINISH</span>
                      <h3>Let's get the<br /><span>planner connected.</span></h3>
                      <p>{planningError || "Check the backend and Groq API configuration, then retry."}</p>
                      <button className="workspace-retry-button" onClick={onRetryPlanning}>Retry planning <ArrowRight size={14} /></button>
                    </>
                  ) : planningStatus === "success" && plan ? (
                    <>
                      <div className="preview-empty-icon"><CheckCircle2 size={25} /></div>
                      <span className="preview-empty-kicker">YOUR WEBSITE PLAN IS READY</span>
                      <h3>{plan.project_name}<br /><span>is mapped out.</span></h3>
                      <p>{plan.summary}</p>
                      <div className="preview-empty-pills"><span><ListTree size={12} /> {plan.pages.length} planned pages</span><span><Sparkles size={12} /> {plan.key_features.length} key features</span></div>
                      {buildStatus === "loading" ? (
                        <small className="preview-next-step">Installing approved packages and building in an isolated container…</small>
                      ) : buildStatus === "error" ? (
                        <>
                          <p className="build-error-output">{buildError}</p>
                          <button className="workspace-retry-button" onClick={onRetryBuild}>Retry build <ArrowRight size={14} /></button>
                        </>
                      ) : generationStatus === "success" && generatedProject ? (
                        <>
                          <small className="preview-next-step">React source generated: {generatedProject.files.length} files. Run a production build to open the live preview.</small>
                          <button className="workspace-code-cta" onClick={onBuildProject}><Rocket size={15} /> Build and preview <ArrowRight size={14} /></button>
                        </>
                      ) : generationStatus === "loading" ? (
                        <small className="preview-next-step">GENESIS is writing your React project files…</small>
                      ) : generationStatus === "error" ? (
                        <button className="workspace-retry-button" onClick={onRetryGeneration}>Retry code generation <ArrowRight size={14} /></button>
                      ) : (
                        <button className="workspace-code-cta" onClick={onGenerateCode}><WandSparkles size={15} /> Generate React website <ArrowRight size={14} /></button>
                      )}
                    </>
                  ) : (
                    <>
                      <div className="preview-empty-icon"><Sparkles size={25} /></div>
                      <span className="preview-empty-kicker">YOUR CANVAS IS READY</span>
                      <h3>Your website will<br /><span>take shape here.</span></h3>
                      <p>Start a planning request to turn your prompt into a structured website brief.</p>
                      <div className="preview-empty-pills"><span><Monitor size={12} /> Responsive preview</span><span><Code2 size={12} /> React project</span></div>
                    </>
                  )}
                </div>
                )}
              </div>
              <div className="preview-caption"><span><span className={`caption-dot ${buildStatus === "success" || planningStatus === "success" ? "ready" : ""} `} /> {buildStatus === "success" ? "PRODUCTION BUILD PASSED · PREVIEW LIVE" : buildStatus === "loading" ? "BUILDING GENERATED WEBSITE" : buildStatus === "error" ? "BUILD VALIDATION FAILED" : planningStatus === "success" ? "PLAN GENERATED · PREVIEW PENDING" : planningStatus === "loading" ? "AI PLANNING IN PROGRESS" : planningStatus === "error" ? "PLANNING FAILED" : "PREVIEW NOT GENERATED"}</span><span>{buildStatus === "success" ? "Sandboxed preview" : buildStatus === "loading" ? "Please keep this workspace open" : buildStatus === "error" ? "Review the build message and retry" : planningStatus === "success" ? "Build validation is next" : planningStatus === "loading" ? "Waiting for Groq response" : planningStatus === "error" ? "Retry after checking setup" : "Waiting for planning"}</span></div>
            </div>
          )}

          {activeTab === "structure" && (
            <div className="workspace-structure-panel" role="tabpanel">
              {planningStatus === "success" && plan ? (
                <>
                  <div className="plan-overview">
                    <span className="panel-kicker">AI WEBSITE BLUEPRINT</span>
                    <h3>{plan.project_name}</h3>
                    <strong>{plan.tagline}</strong>
                    <p>{plan.summary}</p>
                    <div className="plan-overview-meta"><span><b>Audience</b>{plan.target_audience}</span><span><b>Content tone</b>{plan.content_tone}</span></div>
                  </div>
                  <div className="plan-section-heading"><span className="panel-kicker">SITE MAP</span><span>{plan.pages.length} PAGES</span></div>
                  <div className="planned-pages">
                    {plan.pages.map((page, index) => (
                      <article className="planned-page-card" key={page.slug}>
                        <div className="planned-page-top"><span className="planned-page-index">{String(index + 1).padStart(2, "0")}</span><div><strong>{page.name}</strong><small>/{page.slug}</small></div><CheckCircle2 size={15} /></div>
                        <p>{page.purpose}</p>
                        <div className="planned-sections">{page.sections.map((section) => <span key={section}>{section}</span>)}</div>
                      </article>
                    ))}
                  </div>
                  <div className="plan-section-heading"><span className="panel-kicker">KEY FEATURES</span><span>{plan.key_features.length} FEATURES</span></div>
                  <div className="planned-feature-list">{plan.key_features.map((feature) => <span key={feature}><Check size={12} /> {feature}</span>)}</div>
                  <div className="plan-design-direction"><span className="panel-kicker">DESIGN DIRECTION</span><h4>{plan.design_direction.visual_style}</h4><p>{plan.design_direction.layout_description}</p><div className="palette-swatches">{plan.design_direction.color_palette.map((color) => <span key={color}><i style={{ background: color }} />{color}</span>)}</div><small>{plan.design_direction.typography}</small><div className="planned-feature-list">{plan.design_direction.motion_and_interactions.map((item) => <span key={item}><Sparkles size={12} /> {item}</span>)}</div></div>
                </>
              ) : (
                <div className="workspace-placeholder-panel">
                  <div className="placeholder-icon"><ListTree size={21} /></div>
                  <span className="panel-kicker">SITE ARCHITECTURE</span>
                  <h3>{planningStatus === "loading" ? "Mapping your website." : planningStatus === "error" ? "Your plan hasn't been created yet." : "Your page structure will appear here."}</h3>
                  <p>{planningStatus === "loading" ? "The AI planner is turning your brief into pages, sections, and features." : planningStatus === "error" ? planningError : "GENESIS will turn your brief into a clear sitemap, page sections, and reusable components."}</p>
                  <div className="placeholder-lines"><i /><i /><i /></div>
                  <span className="pending-inline"><Clock3 size={12} /> {planningStatus === "loading" ? "Working on your plan" : "Waiting for AI planning"}</span>
                </div>
              )}
            </div>
          )}

          {activeTab === "design" && generatedProject && (
            <div className="workspace-design-panel" role="tabpanel">
              <div className="design-panel-heading">
                <span className="panel-kicker">NO-TOKEN DESIGN EDITOR</span>
                <h3>Adjust your website colours</h3>
                <p>Choose a palette and save it directly to this project. GENESIS does not call Groq for these changes.</p>
              </div>
              <div className="design-color-grid">
                <label className="design-color-field">
                  <span><strong>Page background</strong><small>Main page and site canvas</small></span>
                  <input type="color" value={designColors.background} onChange={(event) => { setDesignColors((current) => ({ ...current, background: event.target.value })); setDesignDirty(true); setDesignError(""); setDesignNotice(""); }} />
                  <code>{designColors.background.toUpperCase()}</code>
                </label>
                <label className="design-color-field">
                  <span><strong>Text colour</strong><small>Body copy and headings</small></span>
                  <input type="color" value={designColors.text} onChange={(event) => { setDesignColors((current) => ({ ...current, text: event.target.value })); setDesignDirty(true); setDesignError(""); setDesignNotice(""); }} />
                  <code>{designColors.text.toUpperCase()}</code>
                </label>
                <label className="design-color-field">
                  <span><strong>Accent colour</strong><small>Buttons, links and highlights</small></span>
                  <input type="color" value={designColors.accent} onChange={(event) => { setDesignColors((current) => ({ ...current, accent: event.target.value })); setDesignDirty(true); setDesignError(""); setDesignNotice(""); }} />
                  <code>{designColors.accent.toUpperCase()}</code>
                </label>
              </div>
              <div className="design-live-preview" style={{ backgroundColor: designColors.background, color: designColors.text }}>
                <span>LIVE PALETTE SAMPLE</span>
                <h3 style={{ color: designColors.text }}>A fresh look for your website</h3>
                <p style={{ color: designColors.text }}>This sample previews your selected page, text and accent colours.</p>
                <button type="button" style={{ backgroundColor: designColors.accent, borderColor: designColors.accent }}>Primary action</button>
              </div>
              <div className="design-editor-footer">
                <span>Changes are saved to <code>src/styles.css</code>. Rebuild to update the website preview.</span>
                <button className="workspace-code-cta" onClick={() => void saveDesignColors()} disabled={!designDirty || designSaving}>
                  {designSaving ? "Saving…" : "Save design"} <ArrowRight size={14} />
                </button>
              </div>
              {designError && <p className="generated-code-feedback error">{designError}</p>}
              {designNotice && <p className="generated-code-feedback success">{designNotice}</p>}
            </div>
          )}

          {activeTab === "text" && generatedProject && (
            <div className="workspace-text-panel" role="tabpanel">
              <div className="design-panel-heading">
                <span className="panel-kicker">NO-TOKEN CONTENT EDITOR</span>
                <h3>Update words on your website</h3>
                <p>Find an exact phrase from your website and replace every matching occurrence in the page title or React content. Matching is case-sensitive.</p>
              </div>
              <div className="text-replace-form">
                <label>
                  <span>Find existing text</span>
                  <input
                    type="text"
                    maxLength={300}
                    value={findWebsiteText}
                    onChange={(event) => { setFindWebsiteText(event.target.value); setTextReplaceError(""); setTextReplaceNotice(""); }}
                    placeholder="Example: Experience Oceanic Elegance"
                  />
                </label>
                <label>
                  <span>Replace with</span>
                  <input
                    type="text"
                    maxLength={1000}
                    value={replaceWebsiteText}
                    onChange={(event) => { setReplaceWebsiteText(event.target.value); setTextReplaceError(""); setTextReplaceNotice(""); }}
                    placeholder="Example: Discover your coastal escape"
                  />
                </label>
              </div>
              <div className="text-match-summary">
                {findWebsiteText ? (
                  textMatchCount > 0 ? (
                    <>
                      <strong>{textMatchCount} match(es) found</strong>
                      <ul>{textMatchFiles.map((item) => <li key={item.path}><code>{item.path}</code><span>{item.count}</span></li>)}</ul>
                    </>
                  ) : (
                    <span>No exact matches found in editable website text yet.</span>
                  )
                ) : (
                  <span>Enter a phrase to see where it appears before replacing it.</span>
                )}
              </div>
              <div className="text-replace-footer">
                <span>Only <code>src/*.jsx</code>, <code>src/*.js</code> and <code>index.html</code> content is searched. No AI request is made.</span>
                <button className="workspace-code-cta" onClick={() => void replaceWebsitePhrase()} disabled={!findWebsiteText || textMatchCount === 0 || textReplaceSaving || findWebsiteText === replaceWebsiteText}>
                  {textReplaceSaving ? "Updating…" : "Replace text"} <ArrowRight size={14} />
                </button>
              </div>
              {textReplaceError && <p className="generated-code-feedback error">{textReplaceError}</p>}
              {textReplaceNotice && <p className="generated-code-feedback success">{textReplaceNotice}</p>}
            </div>
          )}

          {activeTab === "code" && (
            generatedProject ? (
              <div className="workspace-code-browser" role="tabpanel">
                <div className="generated-file-tree">
                  <div className="generated-tree-heading"><FolderOpen size={13} /> {generatedProject.project_name}</div>
                  {generatedProject.files.map((file) => (
                    <button key={file.path} className={activeFile?.path === file.path ? "generated-file active" : "generated-file"} onClick={() => setActiveFilePath(file.path)} disabled={isEditingFile}>
                      <FileCode2 size={13} /><span>{file.path}</span>
                    </button>
                  ))}
                </div>
                <div className="generated-code-viewer">
                  <div className="generated-code-toolbar">
                    <span><Code2 size={13} /> {activeFile?.path || "Select a file"}</span>
                    <div className="generated-code-actions">
                      {isEditingFile ? (
                        <>
                          <button onClick={() => { setIsEditingFile(false); setEditedFileContent(activeFile?.content || ""); setFileSaveError(""); }} disabled={savingFile}>Cancel</button>
                          <button onClick={() => void saveActiveFile()} disabled={savingFile || editedFileContent === activeFile?.content}>
                            {savingFile ? "Saving…" : "Save changes"}
                          </button>
                        </>
                      ) : (
                        <>
                          <button onClick={() => { setIsEditingFile(true); setEditedFileContent(activeFile?.content || ""); setFileSaveError(""); setFileSaveNotice(""); }} disabled={!activeFile?.path.startsWith("src/")}>Edit file</button>
                          <button onClick={copyActiveFile} disabled={!activeFile}>{copiedFile ? <Check size={13} /> : <Copy size={13} />}{copiedFile ? "Copied" : "Copy file"}</button>
                        </>
                      )}
                    </div>
                  </div>
                  {isEditingFile ? (
                    <textarea
                      className="generated-code-editor"
                      aria-label={"Edit " + (activeFile?.path || "source file")}
                      spellCheck={false}
                      autoCapitalize="off"
                      autoCorrect="off"
                      value={editedFileContent}
                      onChange={(event) => setEditedFileContent(event.target.value)}
                    />
                  ) : (
                    <pre><code>{activeFile?.content || "Select a generated file to inspect its source."}</code></pre>
                  )}
                  {fileSaveError && <p className="generated-code-feedback error">{fileSaveError}</p>}
                  {fileSaveNotice && <p className="generated-code-feedback success">{fileSaveNotice}</p>}
                </div>
              </div>
            ) : (
              <div className="workspace-code-panel" role="tabpanel">
                <div className="code-panel-toolbar"><span><Code2 size={14} /> PROJECT FILES</span><span className="pending-inline"><Clock3 size={12} /> {generationStatus === "loading" ? "Generating" : generationStatus === "error" ? "Generation failed" : "Not generated"}</span></div>
                {generationStatus === "loading" ? (
                  <div className="workspace-placeholder-panel"><div className="preview-empty-icon planning-icon"><span className="workspace-spinner" /></div><h3>Writing your project files.</h3><p>GENESIS is generating the React application and its supporting files.</p></div>
                ) : (
                  <>
                    <div className="code-file-row root"><span>⌄</span><FolderOpen size={15} /> generated-website</div>
                    <div className="code-file-row muted"><span>›</span><FolderOpen size={15} /> src <small>Pending</small></div>
                    <div className="code-file-row muted"><span>·</span><FileCode2 size={15} /> package.json <small>Pending</small></div>
                    {generationStatus === "error" && <p className="code-generation-error">{generationError}</p>}
                    {planningStatus === "success" && generationStatus !== "loading" && <button className="workspace-code-cta" onClick={generationStatus === "error" ? onRetryGeneration : onGenerateCode}><WandSparkles size={15} /> {generationStatus === "error" ? "Retry code generation" : "Generate React website"} <ArrowRight size={14} /></button>}
                  </>
                )}
              </div>
            )
          )}

        </div>

        <aside className="workspace-aside">
          <section className="build-status-card">
            <div className="status-card-head"><div><span className="panel-kicker">BUILD STATUS</span><h3>{statusTitle}</h3></div><span className="status-pending-icon"><Clock3 size={16} /></span></div>
            <div className={`engine-status ${activeStatus}`}><span className="engine-indicator" /><div><strong>{buildStatus === "success" ? "Production build passed" : buildStatus === "loading" ? "Building inside Docker" : buildStatus === "error" ? "Build validation failed" : generationStatus === "success" ? "React code generator connected" : generationStatus === "loading" ? "Groq is writing your website" : generationStatus === "error" ? "Code generation failed" : planningStatus === "success" ? "Groq planner connected" : planningStatus === "loading" ? "Groq is planning your website" : planningStatus === "error" ? "Planning request failed" : "Waiting for planning request"}</strong><small>{buildStatus === "success" ? "The production files are ready in the isolated preview." : buildStatus === "loading" ? "Installing approved packages and running Vite build." : buildStatus === "error" ? buildError : generationStatus === "success" ? `${generatedProject?.files.length || 0} files saved in project ${generatedProject?.project_id || ""}.` : generationStatus === "loading" ? "Generating a React + Vite source project." : generationStatus === "error" ? generationError : planningStatus === "success" ? `Plan received from ${plan?.model || "Groq"}.` : planningStatus === "loading" ? "Your brief is being processed." : planningStatus === "error" ? planningError : "The planner starts when you submit a brief."}</small></div></div>
            <div className="build-stage-list">
              {steps.map((step) => {
                const Icon = step.icon;
                return <div className={`build-stage-row ${step.state}`} key={step.number}><span className="build-stage-number">{step.number}</span><span className="build-stage-icon"><Icon size={14} /></span><div className="build-stage-copy"><strong>{step.title}</strong><small>{step.description}</small></div><span className="stage-pending">{step.label}</span></div>;
              })}
            </div>
            {planningStatus === "error" && <button className="workspace-retry-button full" onClick={onRetryPlanning}>Retry planning <ArrowRight size={14} /></button>}
            {planningStatus === "success" && generationStatus === "idle" && <button className="workspace-retry-button full" onClick={onGenerateCode}><WandSparkles size={14} /> Generate React website <ArrowRight size={14} /></button>}
            {generationStatus === "error" && <button className="workspace-retry-button full" onClick={onRetryGeneration}>Retry code generation <ArrowRight size={14} /></button>}
            {generationStatus === "success" && buildStatus === "idle" && <button className="workspace-retry-button full" onClick={onBuildProject}><Rocket size={14} /> Build and preview <ArrowRight size={14} /></button>}
            {buildStatus === "error" && <button className="workspace-retry-button full" onClick={onRetryBuild}>Retry build <ArrowRight size={14} /></button>}
            {buildStatus === "success" && generationStatus === "success" && (
              <button className="workspace-retry-button full" onClick={onBuildProject}>
                <RefreshCw size={14} /> Rebuild website <ArrowRight size={14} />
              </button>
            )}
            <div className="status-card-foot"><ShieldCheck size={14} /><span>{buildStatus === "success" ? "The site passed its production build and is shown in a sandboxed preview." : buildStatus === "loading" ? "The generated project is being built inside a restricted Docker container." : buildStatus === "error" ? "The build did not complete. Review the error and retry after fixing the environment or source." : generationStatus === "success" ? "Source files are saved. Run a production build to open the website preview." : generationStatus === "loading" ? "Keep this workspace open while code is being generated." : generationStatus === "error" ? "No completed project was saved from this attempt." : planningStatus === "success" ? "Planning is complete. Generate the React source files next." : planningStatus === "loading" ? "Keep this page open while the planner works." : planningStatus === "error" ? "No website files have been generated or published." : "Nothing has been generated or published yet."}</span></div>
          </section>

          {buildStatus === "success" && (
            <section className="build-status-card github-publish-card">
              <div className="status-card-head">
                <div>
                  <span className="panel-kicker">GITHUB PUBLISHING</span>
                  <h3>{publishStatus === "success" ? "Repository created." : publishStatus === "loading" ? "Publishing your website." : publishStatus === "error" ? "Publishing failed." : "Ready to go live?"}</h3>
                </div>
                <span className="status-pending-icon"><Github size={16} /></span>
              </div>
              {publishStatus === "success" && publishedProject ? (
                <div className="github-publish-result">
                  <p>Your source code is in GitHub. The GitHub Actions workflow has been added and deployment is queued.</p>
                  <a className="workspace-retry-button full" href={publishedProject.repository_url} target="_blank" rel="noreferrer"><Github size={14} /> Open repository <ArrowUpRight size={14} /></a>
                  <a className="workspace-retry-button full" href={publishedProject.actions_url} target="_blank" rel="noreferrer"><Rocket size={14} /> View deployment workflow <ArrowUpRight size={14} /></a>
                  <a className="github-pages-url" href={publishedProject.website_url} target="_blank" rel="noreferrer">GitHub Pages URL: {publishedProject.website_url}</a>
                </div>
              ) : (
                <>
                  <p className="status-card-foot"><ShieldCheck size={14} /><span>GENESIS pushes the generated source and creates a GitHub Actions workflow. Add GITHUB_TOKEN to backend/.env first.</span></p>
                  {publishStatus === "error" && <p className="build-error-output">{publishError}</p>}
                  <button className="workspace-retry-button full" onClick={onPublishProject} disabled={publishStatus === "loading"}>
                    <Github size={14} /> {publishStatus === "loading" ? "Publishing…" : publishStatus === "error" ? "Retry GitHub publishing" : "Publish to GitHub Pages"} <ArrowRight size={14} />
                  </button>
                </>
              )}
            </section>
          )}

          <section className="brief-review-card">
            <div className="brief-review-head"><span className="panel-kicker">YOUR BRIEF</span><button onClick={copyBrief} aria-label="Copy website brief">{copied ? <Check size={14} /> : <Copy size={14} />}</button></div>
            <p>{prompt}</p>
            <button className="edit-brief-link" onClick={onEditBrief}>Edit your description <ArrowRight size={14} /></button>
          </section>

          <div className="workspace-next-note"><Sparkles size={15} /><span><strong>{publishStatus === "success" ? "Your repository is ready." : publishStatus === "loading" ? "Publishing to GitHub." : publishStatus === "error" ? "GitHub publishing needs attention." : buildStatus === "success" ? "Your website is running." : buildStatus === "loading" ? "Building in isolation." : buildStatus === "error" ? "The build needs attention." : generationStatus === "success" ? "Your source is ready." : generationStatus === "error" ? "Check the generator." : planningStatus === "success" ? "The plan is ready." : planningStatus === "error" ? "Check your setup." : "What happens next?"}</strong>{publishStatus === "success" ? "The deployment workflow has been pushed. Open GitHub Actions to confirm the build and publication status." : publishStatus === "loading" ? "GENESIS is creating your GitHub repository and adding the Pages deployment workflow." : publishStatus === "error" ? "Check the GitHub permissions and backend logs, then retry publishing." : buildStatus === "success" ? "Review the responsive website in Preview. Publish the source to GitHub Pages when you're ready." : buildStatus === "loading" ? "The packages are installed in a restricted container and the build runs without network access." : buildStatus === "error" ? "Check the build message. Docker Desktop must be running for safe validation." : generationStatus === "success" ? "Build the generated project to validate it and open the live preview." : generationStatus === "error" ? "The generator may need a shorter brief or another retry. Check the backend response and logs." : planningStatus === "success" ? "Generate the React files from this blueprint, then validate the project." : planningStatus === "error" ? "Make sure the backend is running and GROQ_API_KEY is set in backend/.env, then retry." : "The AI planner creates your website blueprint. Code generation, validation, and GitHub publishing follow."}</span></div>
        </aside>
      </div>
    </section>
  );
}


function ScrollProgress() {
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    const updateProgress = () => {
      const scrollable = document.documentElement.scrollHeight - window.innerHeight;
      const nextProgress = scrollable > 0 ? window.scrollY / scrollable : 0;
      setProgress(Math.min(1, Math.max(0, nextProgress)));
    };

    updateProgress();
    window.addEventListener("scroll", updateProgress, { passive: true });
    window.addEventListener("resize", updateProgress);
    return () => {
      window.removeEventListener("scroll", updateProgress);
      window.removeEventListener("resize", updateProgress);
    };
  }, []);

  return (
    <div className="scroll-progress-track" aria-hidden="true">
      <span style={{ transform: `scaleX(${progress})` }} />
    </div>
  );
}

export default function App() {
  const [activeView, setActiveView] = useState("create");
  const [prompt, setPrompt] = useState("");
  const [notice, setNotice] = useState("");
  const [showWorkspace, setShowWorkspace] = useState(false);
  const [plan, setPlan] = useState(null);
  const [planningStatus, setPlanningStatus] = useState("idle");
  const [planningError, setPlanningError] = useState("");
  const [generatedProject, setGeneratedProject] = useState(null);
  const [generationStatus, setGenerationStatus] = useState("idle");
  const [generationError, setGenerationError] = useState("");
  const [buildStatus, setBuildStatus] = useState("idle");
  const [buildError, setBuildError] = useState("");
  const [publishStatus, setPublishStatus] = useState("idle");
  const [publishError, setPublishError] = useState("");
  const [publishedProject, setPublishedProject] = useState(null);
  const [projects, setProjects] = useState([]);
  const [projectsLoading, setProjectsLoading] = useState(false);
  const [projectsError, setProjectsError] = useState("");
  const [openingProjectId, setOpeningProjectId] = useState("");
  const [renamingProjectId, setRenamingProjectId] = useState("");

  async function requestProjects() {
    setProjectsLoading(true);
    setProjectsError("");
    try {
      const response = await authenticatedFetch(API_BASE + "/api/projects");
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || "Could not load saved projects.");
      setProjects(Array.isArray(data.projects) ? data.projects : []);
    } catch (error) {
      setProjectsError(error instanceof Error ? error.message : "Could not reach the GENESIS API.");
    } finally {
      setProjectsLoading(false);
    }
  }

  useEffect(() => {
    void requestProjects();
  }, []);

  useEffect(() => {
    if (activeView === "projects") void requestProjects();
  }, [activeView]);

  function resetBuildState() {
    setPlan(null);
    setPlanningStatus("idle");
    setPlanningError("");
    setGeneratedProject(null);
    setGenerationStatus("idle");
    setGenerationError("");
    setBuildStatus("idle");
    setBuildError("");
    setPublishStatus("idle");
    setPublishError("");
    setPublishedProject(null);
  }

  function navigate(view) {
    setActiveView(view);
    setShowWorkspace(false);
    setNotice("");
    resetBuildState();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function chooseTemplate(template) {
    if (!template) {
      navigate("templates");
      return;
    }
    setPrompt(template.prompt);
    setNotice("“" + template.name + "” added to your prompt. Make it yours by editing the description.");
    setShowWorkspace(false);
    resetBuildState();
    navigate("create");
  }

  async function requestWebsitePlan() {
    setPlanningStatus("loading");
    setPlanningError("");
    setPlan(null);
    setGeneratedProject(null);
    setGenerationStatus("idle");
    setGenerationError("");
    setBuildStatus("idle");
    setBuildError("");

    try {
      const response = await authenticatedFetch(API_BASE + "/api/plan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt: prompt.trim() })
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || ("Planning request failed (HTTP " + response.status + ")."));
      }
      if (!data.plan || !Array.isArray(data.plan.pages)) {
        throw new Error("The planner returned an unexpected response. Please retry.");
      }
      setPlan(data.plan);
      setPlanningStatus("success");
    } catch (error) {
      setPlanningError(error instanceof Error ? error.message : "Could not reach the GENESIS API.");
      setPlanningStatus("error");
    }
  }

  async function requestWebsiteCode() {
    if (!plan) {
      setGenerationError("Create a website plan before generating source code.");
      setGenerationStatus("error");
      return;
    }

    setGenerationStatus("loading");
    setGenerationError("");
    setGeneratedProject(null);
    setBuildStatus("idle");
    setBuildError("");

    try {
      const response = await authenticatedFetch(API_BASE + "/api/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt: prompt.trim(), plan: plan })
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || ("Code generation failed (HTTP " + response.status + ")."));
      }
      if (!data.project_id || !Array.isArray(data.files) || data.files.length < 6) {
        throw new Error("The generator returned an incomplete project. Please retry.");
      }
      setGeneratedProject(data);
      setGenerationStatus("success");
      void requestProjects();
    } catch (error) {
      setGenerationError(error instanceof Error ? error.message : "Could not reach the GENESIS code generator.");
      setGenerationStatus("error");
    }
  }

  async function requestProjectBuild() {
    if (!generatedProject?.project_id) {
      setBuildError("Generate the React source files before starting a build.");
      setBuildStatus("error");
      return;
    }

    setBuildStatus("loading");
    setBuildError("");
    setPublishStatus("idle");
    setPublishError("");
    setPublishedProject(null);

    try {
      const response = await authenticatedFetch(
        API_BASE + "/api/projects/" + encodeURIComponent(generatedProject.project_id) + "/build",
        { method: "POST" }
      );
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || ("Build validation failed (HTTP " + response.status + ")."));
      }
      if (data.status !== "built" || !data.preview_path) {
        throw new Error("The build service returned an incomplete preview response.");
      }
      setBuildStatus("success");
    } catch (error) {
      const message = error instanceof Error ? error.message : "Could not build the generated website.";
      setBuildError(message.slice(-1800));
      setBuildStatus("error");
    }
  }

  async function saveProjectFile(filePath, fileContent) {
    if (!generatedProject?.project_id) return false;
    try {
      const response = await authenticatedFetch(
        API_BASE + "/api/projects/" + encodeURIComponent(generatedProject.project_id) + "/file",
        {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ file_path: filePath, content: fileContent })
        }
      );
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || "The source file could not be saved.");
      setGeneratedProject((current) => current ? ({
        ...current,
        files: current.files.map((file) => file.path === data.file_path
          ? { ...file, content: fileContent }
          : file)
      }) : current);
      setBuildStatus("idle");
      setBuildError("");
      setPublishStatus("idle");
      setPublishError("");
      setPublishedProject(null);
      await requestProjects();
      return true;
    } catch (error) {
      throw new Error(error instanceof Error ? error.message : "The source file could not be saved.");
    }
  }

  async function replaceSavedWebsiteText(findText, replaceText) {
    if (!generatedProject?.project_id) return null;
    const response = await authenticatedFetch(
      API_BASE + "/api/projects/" + encodeURIComponent(generatedProject.project_id) + "/text",
      {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ find_text: findText, replace_text: replaceText })
      }
    );
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || "Website text could not be updated.");
    if (Array.isArray(data.files) && data.files.length) {
      setGeneratedProject((current) => current ? ({
        ...current,
        files: current.files.map((file) => {
          const changed = data.files.find((item) => item.path === file.path);
          return changed ? { ...file, content: changed.content } : file;
        })
      }) : current);
      setBuildStatus("idle");
      setBuildError("");
      setPublishStatus("idle");
      setPublishError("");
      setPublishedProject(null);
      await requestProjects();
    }
    return data;
  }

  async function requestProjectPublish() {
    if (!generatedProject?.project_id || buildStatus !== "success") {
      setPublishError("Build and preview the generated website before publishing.");
      setPublishStatus("error");
      return;
    }

    setPublishStatus("loading");
    setPublishError("");
    setPublishedProject(null);

    try {
      const response = await authenticatedFetch(
        API_BASE + "/api/projects/" + encodeURIComponent(generatedProject.project_id) + "/publish",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ project_name: generatedProject.project_name || plan?.project_name || "Genesis Website" })
        }
      );
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || ("GitHub publishing failed (HTTP " + response.status + ")."));
      }
      if (!data.repository_url || !data.website_url || !data.actions_url) {
        throw new Error("GitHub returned an incomplete publishing response.");
      }
      setPublishedProject(data);
      setPublishStatus("success");
    } catch (error) {
      setPublishError(error instanceof Error ? error.message : "Could not publish the generated website.");
      setPublishStatus("error");
    }
  }

  async function openSavedProject(projectId) {
    setOpeningProjectId(projectId);
    setProjectsError("");
    try {
      const response = await authenticatedFetch(API_BASE + "/api/projects/" + encodeURIComponent(projectId));
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || "Could not open this project.");
      if (!data.project_id || !Array.isArray(data.files) || data.files.length < 6) {
        throw new Error("The saved project is incomplete or its source files are missing.");
      }

      setPrompt(data.prompt || "");
      setPlan(data.plan || null);
      setPlanningStatus(data.plan ? "success" : "idle");
      setPlanningError("");
      setGeneratedProject({
        status: "generated",
        project_id: data.project_id,
        project_name: data.project_name,
        files: data.files
      });
      setGenerationStatus("success");
      setGenerationError("");
      setBuildStatus(data.build_ready ? "success" : "idle");
      setBuildError("");
      setPublishedProject(data.published_project || null);
      setPublishStatus(data.published_project?.website_url && !data.published_outdated ? "success" : "idle");
      setPublishError("");
      setShowWorkspace(true);
      setActiveView("create");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (error) {
      setProjectsError(error instanceof Error ? error.message : "The project could not be opened.");
    } finally {
      setOpeningProjectId("");
    }
  }

  async function renameSavedProject(projectId, projectName) {
    setRenamingProjectId(projectId);
    try {
      const response = await authenticatedFetch(API_BASE + "/api/projects/" + encodeURIComponent(projectId), {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ project_name: projectName })
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || "The project could not be renamed.");
      await requestProjects();
      if (generatedProject?.project_id === projectId) {
        setGeneratedProject((current) => current ? { ...current, project_name: data.project_name } : current);
        setPlan((current) => current ? { ...current, project_name: data.project_name } : current);
      }
      return true;
    } catch (error) {
      setProjectsError(error instanceof Error ? error.message : "The project could not be renamed.");
      return false;
    } finally {
      setRenamingProjectId("");
    }
  }

  async function deleteSavedProject(projectId, projectName) {
    const confirmed = window.confirm(
      "Delete " + projectName + "? This removes the saved project and its local build preview from this GENESIS workspace. The GitHub repository and published website are not deleted."
    );
    if (!confirmed) return;
    try {
      const response = await authenticatedFetch(API_BASE + "/api/projects/" + encodeURIComponent(projectId), {
        method: "DELETE"
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || "The project could not be deleted.");
      setProjects((current) => current.filter((item) => item.project_id !== projectId));
      if (generatedProject?.project_id === projectId) {
        resetBuildState();
        setShowWorkspace(false);
        setActiveView("projects");
      }
    } catch (error) {
      setProjectsError(error instanceof Error ? error.message : "The project could not be deleted.");
    }
  }

  function handleGenerate(event) {
    event.preventDefault();
    if (prompt.trim().length < 20) {
      setNotice("Add a little more detail (at least 20 characters) so your website has a clear direction.");
      return;
    }
    setNotice("");
    resetBuildState();
    setShowWorkspace(true);
    window.scrollTo({ top: 0, behavior: "smooth" });
    void requestWebsitePlan();
  }

  function editBrief() {
    setShowWorkspace(false);
    setNotice("");
    resetBuildState();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  return (
    <div className="app-shell" id="home">
      <ScrollProgress />
      <Sidebar activeView={activeView} onNavigate={navigate} projectCount={projects.length} />
      <main className="main-content">
        <div className="top-strip"><div className="mobile-brand"><span className="brand-symbol"><WandSparkles size={17} /></span> genesis<span className="brand-period">.</span></div><div className="top-strip-right"><span className="beta-pill">BETA PREVIEW</span><div className="top-avatar">SS</div></div></div>
        <div className="active-view-content" key={activeView + (showWorkspace ? "-workspace" : "-page")}>
          {activeView === "create" && (showWorkspace
            ? <GenerationWorkspace
                prompt={prompt}
                plan={plan}
                planningStatus={planningStatus}
                planningError={planningError}
                generatedProject={generatedProject}
                generationStatus={generationStatus}
                generationError={generationError}
                buildStatus={buildStatus}
                buildError={buildError}
                publishStatus={publishStatus}
                publishError={publishError}
                publishedProject={publishedProject}
                onBuildProject={requestProjectBuild}
                onRetryBuild={requestProjectBuild}
                onPublishProject={requestProjectPublish}
                onEditBrief={editBrief}
                onRetryPlanning={requestWebsitePlan}
                onGenerateCode={requestWebsiteCode}
                onRetryGeneration={requestWebsiteCode}
                onSaveProjectFile={saveProjectFile}
                onReplaceWebsiteText={replaceSavedWebsiteText}
              />
            : <CreateView prompt={prompt} setPrompt={setPrompt} onChooseTemplate={chooseTemplate} notice={notice} onGenerate={handleGenerate} />)}
          {activeView === "templates" && <TemplatesView onChooseTemplate={chooseTemplate} />}
          {activeView === "projects" && (
            <ProjectsView
              projects={projects}
              loading={projectsLoading}
              error={projectsError}
              openingProjectId={openingProjectId}
              renamingProjectId={renamingProjectId}
              onNavigate={navigate}
              onOpenProject={openSavedProject}
              onRenameProject={renameSavedProject}
              onDeleteProject={deleteSavedProject}
            />
          )}
        </div>
        <footer className="app-footer"><span>GENESIS <b>·</b> BUILD SOMETHING MEANINGFUL</span><span>MADE FOR YOUR NEXT BIG IDEA</span></footer>
      </main>
    </div>
  );
}
