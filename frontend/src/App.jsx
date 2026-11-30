import React, { useEffect, useState } from "react";
import {
  ArrowDown, ArrowLeft, ArrowRight, ArrowUpRight, BriefcaseBusiness, Check,
  CheckCircle2, ChevronDown, CircleHelp, Clock3, Code2, Copy, Eye, FileCode2,
  FolderOpen, Github, Globe2, LayoutTemplate, Layers3, ListTree, LockKeyhole,
  Monitor, Plus, Rocket, Settings2, ShieldCheck, Sparkles, Store, WandSparkles
} from "lucide-react";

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

function Sidebar({ activeView, onNavigate }) {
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
          <FolderOpen size={17} /><span>My projects</span><span className="nav-count">0</span>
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

function ProjectsView({ onNavigate }) {
  return (
    <>
      <PageHeader title="My projects" description="Your websites, all in one place." />
      <div className="empty-projects">
        <div className="empty-art"><div className="empty-art-back" /><div className="empty-art-front"><FileCode2 size={36} /></div><Sparkles className="empty-sparkle" size={20} /></div>
        <span className="panel-kicker">A CLEAN SLATE</span>
        <h1>Your next big idea<br /><span>starts right here.</span></h1>
        <p>You haven't created a website yet. Start with a prompt and your projects will show up here.</p>
        <button className="generate-button" onClick={() => onNavigate("create")}><Plus size={16} /> Create your first website <ArrowRight size={16} /></button>
      </div>
    </>
  );
}

function GenerationWorkspace({ prompt, onEditBrief }) {
  const [activeTab, setActiveTab] = useState("preview");
  const [copied, setCopied] = useState(false);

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
    { number: "01", title: "Understand your brief", description: "Extract pages, audience, and requirements.", icon: Eye },
    { number: "02", title: "Plan the website", description: "Create a page map and component structure.", icon: ListTree },
    { number: "03", title: "Design and develop", description: "Generate the responsive React experience.", icon: Code2 },
    { number: "04", title: "Validate and publish", description: "Build, push to GitHub, and prepare deployment.", icon: Rocket }
  ];

  return (
    <section className="generation-workspace">
      <div className="workspace-heading">
        <div>
          <div className="breadcrumb">WORKSPACE <span>/</span> NEW WEBSITE <span>/</span> BUILD STUDIO</div>
          <div className="workspace-title-line">
            <button className="back-to-brief" onClick={onEditBrief} aria-label="Back to prompt editor"><ArrowLeft size={16} /></button>
            <div><h2>Your build workspace</h2><p>Review your brief and follow the steps toward a live website.</p></div>
          </div>
        </div>
        <span className="workspace-mode-badge"><span /> FRONTEND PREVIEW</span>
      </div>

      <div className="workspace-summary-bar">
        <div className="summary-project-mark"><WandSparkles size={18} /></div>
        <div className="summary-project-copy"><span>NEW PROJECT</span><strong>{prompt.trim().replace(/\s+/g, " ").slice(0, 58)}{prompt.trim().length > 58 ? "…" : ""}</strong></div>
        <div className="summary-status"><span className="summary-status-dot" /> Generation engine pending</div>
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
            <button role="tab" aria-selected={activeTab === "structure"} className={activeTab === "structure" ? "canvas-tab active" : "canvas-tab"} onClick={() => setActiveTab("structure")}><ListTree size={14} /> Structure</button>
            <button role="tab" aria-selected={activeTab === "code"} className={activeTab === "code" ? "canvas-tab active" : "canvas-tab"} onClick={() => setActiveTab("code")}><Code2 size={14} /> Code</button>
          </div>

          {activeTab === "preview" && (
            <div className="preview-stage" role="tabpanel">
              <div className="preview-browser">
                <div className="preview-browser-top"><span className="preview-browser-dots"><i /><i /><i /></span><span className="preview-browser-url"><LockKeyhole size={10} /> your-project.preview</span><span className="preview-browser-menu">•••</span></div>
                <div className="preview-empty-state">
                  <div className="preview-empty-orbit orbit-left" /><div className="preview-empty-orbit orbit-right" />
                  <div className="preview-empty-icon"><Sparkles size={25} /></div>
                  <span className="preview-empty-kicker">YOUR CANVAS IS READY</span>
                  <h3>Your website will<br /><span>take shape here.</span></h3>
                  <p>Once the AI generation engine is connected, your live website preview will appear in this canvas.</p>
                  <div className="preview-empty-pills"><span><Monitor size={12} /> Responsive preview</span><span><Code2 size={12} /> React project</span></div>
                </div>
              </div>
              <div className="preview-caption"><span><span className="caption-dot" /> PREVIEW NOT GENERATED</span><span>Waiting for generation engine</span></div>
            </div>
          )}

          {activeTab === "structure" && (
            <div className="workspace-placeholder-panel" role="tabpanel">
              <div className="placeholder-icon"><ListTree size={21} /></div>
              <span className="panel-kicker">SITE ARCHITECTURE</span>
              <h3>Your page structure will appear here.</h3>
              <p>GENESIS will turn your brief into a clear sitemap, page sections, and reusable components.</p>
              <div className="placeholder-lines"><i /><i /><i /></div>
              <span className="pending-inline"><Clock3 size={12} /> Waiting for AI planning</span>
            </div>
          )}

          {activeTab === "code" && (
            <div className="workspace-code-panel" role="tabpanel">
              <div className="code-panel-toolbar"><span><Code2 size={14} /> PROJECT FILES</span><span className="pending-inline"><Clock3 size={12} /> Not generated</span></div>
              <div className="code-file-row root"><span>⌄</span><FolderOpen size={15} /> generated-website</div>
              <div className="code-file-row muted"><span>›</span><FolderOpen size={15} /> src <small>Pending</small></div>
              <div className="code-file-row muted"><span>›</span><FolderOpen size={15} /> public <small>Pending</small></div>
              <div className="code-file-row muted"><span>·</span><FileCode2 size={15} /> package.json <small>Pending</small></div>
              <div className="code-file-row muted"><span>·</span><FileCode2 size={15} /> index.html <small>Pending</small></div>
              <div className="code-file-row muted"><span>·</span><FileCode2 size={15} /> README.md <small>Pending</small></div>
              <div className="code-panel-note"><LockKeyhole size={13} /> Source files will appear after code generation is connected.</div>
            </div>
          )}
        </div>

        <aside className="workspace-aside">
          <section className="build-status-card">
            <div className="status-card-head"><div><span className="panel-kicker">BUILD STATUS</span><h3>Ready when you are.</h3></div><span className="status-pending-icon"><Clock3 size={16} /></span></div>
            <div className="engine-status"><span className="engine-indicator" /><div><strong>AI engine not connected</strong><small>This is a frontend workspace preview.</small></div></div>
            <div className="build-stage-list">
              {steps.map((step) => {
                const Icon = step.icon;
                return <div className="build-stage-row" key={step.number}><span className="build-stage-number">{step.number}</span><span className="build-stage-icon"><Icon size={14} /></span><div className="build-stage-copy"><strong>{step.title}</strong><small>{step.description}</small></div><span className="stage-pending">PENDING</span></div>;
              })}
            </div>
            <div className="status-card-foot"><ShieldCheck size={14} /><span>No generation or publishing has started yet.</span></div>
          </section>

          <section className="brief-review-card">
            <div className="brief-review-head"><span className="panel-kicker">YOUR BRIEF</span><button onClick={copyBrief} aria-label="Copy website brief">{copied ? <Check size={14} /> : <Copy size={14} />}</button></div>
            <p>{prompt}</p>
            <button className="edit-brief-link" onClick={onEditBrief}>Edit your description <ArrowRight size={14} /></button>
          </section>

          <div className="workspace-next-note"><Sparkles size={15} /><span><strong>What happens next?</strong> The AI planner, code generator, build validator, and GitHub publisher will connect to this workspace in the next implementation phase.</span></div>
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

  function navigate(view) {
    setActiveView(view);
    setShowWorkspace(false);
    setNotice("");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function chooseTemplate(template) {
    if (!template) {
      navigate("templates");
      return;
    }
    setPrompt(template.prompt);
    setNotice(`“${template.name}” added to your prompt. Make it yours by editing the description.`);
    setShowWorkspace(false);
    navigate("create");
  }

  function handleGenerate(event) {
    event.preventDefault();
    if (prompt.trim().length < 20) {
      setNotice("Add a little more detail (at least 20 characters) so your website has a clear direction.");
      return;
    }
    setNotice("");
    setShowWorkspace(true);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function editBrief() {
    setShowWorkspace(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  return (
    <div className="app-shell" id="home">
      <ScrollProgress />
      <Sidebar activeView={activeView} onNavigate={navigate} />
      <main className="main-content">
        <div className="top-strip"><div className="mobile-brand"><span className="brand-symbol"><WandSparkles size={17} /></span> genesis<span className="brand-period">.</span></div><div className="top-strip-right"><span className="beta-pill">BETA PREVIEW</span><div className="top-avatar">SS</div></div></div>
        <div className="active-view-content" key={activeView + (showWorkspace ? "-workspace" : "-page")}>
          {activeView === "create" && (showWorkspace
            ? <GenerationWorkspace prompt={prompt} onEditBrief={editBrief} />
            : <CreateView prompt={prompt} setPrompt={setPrompt} onChooseTemplate={chooseTemplate} notice={notice} onGenerate={handleGenerate} />)}
          {activeView === "templates" && <TemplatesView onChooseTemplate={chooseTemplate} />}
          {activeView === "projects" && <ProjectsView onNavigate={navigate} />}
        </div>
        <footer className="app-footer"><span>GENESIS <b>·</b> BUILD SOMETHING MEANINGFUL</span><span>MADE FOR YOUR NEXT BIG IDEA</span></footer>
      </main>
    </div>
  );
}
