import React, { useState } from "react";
import {
  ArrowRight, ArrowUpRight, BriefcaseBusiness, Check, ChevronDown,
  CircleHelp, Code2, FileCode2, FolderOpen, Github, Globe2,
  LayoutTemplate, Layers3, Monitor, Plus, Rocket, Settings2,
  ShieldCheck, Sparkles, Store, WandSparkles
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
  return (
    <>
      <PageHeader title="Create a website" description="Turn your idea into a website. You bring the vision, GENESIS brings it to life." />
      <div className="create-layout">
        <div className="main-column">
          <section className="welcome-block">
            <div className="welcome-tag"><span className="live-dot" /> YOUR AI WEBSITE WORKSPACE</div>
            <h1>What are we<br /><span>bringing to life?</span></h1>
            <p>Start with a simple description. Add the details that matter. We'll take it from there.</p>
          </section>

          <form className="prompt-composer" onSubmit={onGenerate}>
            <div className="composer-topline"><span><Sparkles size={15} /> YOUR WEBSITE IDEA</span><span className="composer-hint">BE AS DESCRIPTIVE AS YOU LIKE</span></div>
            <textarea
              aria-label="Describe the website you want to create"
              maxLength={6000}
              value={prompt}
              onChange={(event) => setPrompt(event.target.value)}
              placeholder="I want to create a website for... It should feel... Include pages for..."
              rows={5}
            />
            <div className="composer-bottom">
              <span className="character-count">{prompt.length.toLocaleString("en-IN")} / 6,000</span>
              <button className="generate-button" type="submit"><WandSparkles size={16} /> Start building <ArrowRight size={16} /></button>
            </div>
          </form>
          {notice && <div className="inline-notice" role="status"><Sparkles size={16} /><span>{notice}</span></div>}

          <div className="examples-block">
            <div className="examples-heading"><span>NEED A LITTLE INSPIRATION?</span><span>TRY A PROMPT</span></div>
            <div className="example-chips">
              {examples.map((example) => (
                <button key={example} type="button" className="example-chip" onClick={() => setPrompt(example)}>
                  <Plus size={14} />{example}
                </button>
              ))}
            </div>
          </div>

          <div className="templates-preview" id="templates">
            <div className="section-title-row"><div><span className="panel-kicker">A HEAD START</span><h3>Start with a direction</h3></div><button className="text-link" onClick={() => onChooseTemplate(null)}>Explore all templates <ArrowRight size={15} /></button></div>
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
          </div>
        </div>

        <div className="right-column">
          <PipelineCard />
          <section className="publish-card">
            <div className="publish-art"><div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="publish-globe"><Globe2 size={27} /></div><div className="publish-star star-one">✦</div><div className="publish-star star-two">✧</div></div>
            <div className="publish-copy"><span className="panel-kicker">YOUR SITE, YOURS TO SHARE</span><h3>One prompt.<br />A website on the web.</h3><p>Every project will get its own GitHub repository and a shareable live website link.</p></div>
            <div className="publish-tags"><span><Github size={13} /> GitHub</span><span><Rocket size={13} /> GitHub Pages</span></div>
          </section>
          <div className="privacy-note"><ShieldCheck size={16} /><span><strong>Built with privacy in mind</strong>Your project credentials are never shown in the browser.</span></div>
        </div>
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

export default function App() {
  const [activeView, setActiveView] = useState("create");
  const [prompt, setPrompt] = useState("");
  const [notice, setNotice] = useState("");

  function chooseTemplate(template) {
    if (!template) {
      setActiveView("templates");
      return;
    }
    setPrompt(template.prompt);
    setNotice(`“${template.name}” added to your prompt. Make it yours by editing the description.`);
    setActiveView("create");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function handleGenerate(event) {
    event.preventDefault();
    if (prompt.trim().length < 20) {
      setNotice("Add a little more detail (at least 20 characters) so your website has a clear direction.");
      return;
    }
    setNotice("Your brief is ready. The AI generation, preview, and publishing workflow will be connected in the next build phase.");
  }

  return (
    <div className="app-shell" id="home">
      <Sidebar activeView={activeView} onNavigate={(view) => { setActiveView(view); setNotice(""); }} />
      <main className="main-content">
        <div className="top-strip"><div className="mobile-brand"><span className="brand-symbol"><WandSparkles size={17} /></span> genesis<span className="brand-period">.</span></div><div className="top-strip-right"><span className="beta-pill">BETA PREVIEW</span><div className="top-avatar">SS</div></div></div>
        {activeView === "create" && <CreateView prompt={prompt} setPrompt={setPrompt} onChooseTemplate={chooseTemplate} notice={notice} onGenerate={handleGenerate} />}
        {activeView === "templates" && <TemplatesView onChooseTemplate={chooseTemplate} />}
        {activeView === "projects" && <ProjectsView onNavigate={setActiveView} />}
        <footer className="app-footer"><span>GENESIS <b>·</b> BUILD SOMETHING MEANINGFUL</span><span>MADE FOR YOUR NEXT BIG IDEA</span></footer>
      </main>
    </div>
  );
}
