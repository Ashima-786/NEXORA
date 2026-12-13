import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  ArrowRight,
  Bot,
  Brain,
  Check,
  Compass,
  Cpu,
  FlaskConical,
  Layers,
  Lock,
  ShieldCheck,
  Sparkles,
  Workflow,
  Zap,
} from "lucide-react";
import { NeuralNetworkCanvas } from "@/components/dashboard/NeuralNetworkCanvas";

const PIPELINE_STEPS = [
  "UNDERSTAND",
  "SIMULATE",
  "PLAN",
  "EXECUTE",
  "VERIFY",
  "LEARN",
];

const AGENT_HIGHLIGHTS = [
  { name: "Personal Intelligence", desc: "Synthesizes objectives and personal context.", icon: Sparkles },
  { name: "Research Agent", desc: "Collects grounded evidence and separates interpretation.", icon: Compass },
  { name: "Coding Agent", desc: "Generates modular code, diagnostics, and test suites.", icon: Cpu },
  { name: "Planning Agent", desc: "Builds milestone roadmaps and execution graphs.", icon: Layers },
  { name: "Prediction Agent", desc: "Models scenarios and quantifies uncertainty.", icon: FlaskConical },
  { name: "Knowledge Agent", desc: "Retrieves vector-indexed workspace documents.", icon: Brain },
  { name: "Automation Agent", desc: "Runs trigger-action workflows with human approval.", icon: Workflow },
  { name: "Security Agent", desc: "Audits permissions, sessions, and risk posture.", icon: ShieldCheck },
  { name: "Verification Agent", desc: "Fact-checks outputs and flags unsupported claims.", icon: Lock },
];

const PRICING_TIERS = [
  {
    name: "Core",
    price: "$0",
    period: "/month",
    desc: "Self-hosted & workspace starter with all 9 specialized agents.",
    features: [
      "500k monthly tokens",
      "1,000 agent workflow runs",
      "Up to 5 workspace members",
      "PostgreSQL + pgvector memory",
    ],
  },
  {
    name: "Pro",
    price: "$49",
    period: "/month",
    highlighted: true,
    desc: "For teams orchestrating multi-agent workflows and simulations.",
    features: [
      "5M monthly tokens",
      "15,000 agent workflow runs",
      "Up to 25 workspace members",
      "Multi-provider fallback routing",
    ],
  },
  {
    name: "Enterprise",
    price: "Custom",
    period: "",
    desc: "Dedicated VPC deployment, AWS RDS pgvector, and full compliance.",
    features: [
      "50M+ monthly tokens",
      "250,000+ workflow runs",
      "Unlimited RBAC & audit retention",
      "Private Ollama & VPC endpoints",
    ],
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-midnight-950 text-slate-100">
      {/* Header */}
      <header className="sticky top-0 z-40 border-b border-slate-800/70 bg-midnight-950/80 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 via-indigo-500 to-violet-600 shadow-glow">
              <Cpu className="h-5 w-5 text-white" />
            </div>
            <div>
              <span className="font-display text-lg font-bold tracking-wider text-white">
                NEXORA
              </span>
              <span className="ml-2 hidden rounded-full border border-cyan-500/30 bg-cyan-500/10 px-2 py-0.5 text-[10px] font-medium uppercase tracking-wider text-cyan-300 sm:inline-block">
                Autonomous Ecosystem
              </span>
            </div>
          </div>

          <nav className="hidden items-center gap-6 text-sm text-slate-300 md:flex">
            <a href="#architecture" className="hover:text-white">Architecture</a>
            <a href="#agents" className="hover:text-white">Agents</a>
            <a href="#use-cases" className="hover:text-white">Capabilities</a>
            <a href="#pricing" className="hover:text-white">Pricing</a>
          </nav>

          <div className="flex items-center gap-3">
            <Link to="/login" className="nexora-btn-secondary py-2 px-4 text-xs sm:text-sm">
              Sign In
            </Link>
            <Link to="/register" className="nexora-btn-primary py-2 px-4 text-xs sm:text-sm">
              Launch Workspace
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="mx-auto grid max-w-7xl items-center gap-10 px-4 py-16 sm:px-6 lg:grid-cols-2 lg:py-24">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
        >
          <div className="inline-flex items-center gap-2 rounded-full border border-blue-500/30 bg-blue-500/10 px-3.5 py-1 text-xs font-medium text-cyan-300">
            <Zap className="h-3.5 w-3.5" />
            Not Just Another Chatbot — An Autonomous Intelligence OS
          </div>

          <h1 className="mt-5 font-display text-4xl font-bold tracking-tight text-white sm:text-5xl lg:text-6xl">
            Think Beyond.{" "}
            <span className="bg-gradient-to-r from-blue-400 via-cyan-300 to-violet-400 bg-clip-text text-transparent">
              Predict Ahead.
            </span>{" "}
            Create Without Limits.
          </h1>

          <p className="mt-5 max-w-xl text-base leading-relaxed text-slate-300 sm:text-lg">
            NEXORA unifies 9 specialized AI agents, persistent pgvector memory,
            deterministic scenario simulations, verified research, and human-gated
            automation inside one multi-tenant intelligence environment.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-4">
            <Link to="/register" className="nexora-btn-primary px-6 py-3 text-sm">
              Create Free Workspace
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link to="/login" className="nexora-btn-secondary px-6 py-3 text-sm">
              Sign In to Command Center
            </Link>
          </div>

          <div className="mt-8 flex flex-wrap gap-2">
            {PIPELINE_STEPS.map((step, i) => (
              <div key={step} className="flex items-center gap-2">
                <span className="rounded-lg border border-slate-800 bg-midnight-900/80 px-2.5 py-1 font-mono text-[11px] text-cyan-300">
                  {step}
                </span>
                {i < PIPELINE_STEPS.length - 1 && (
                  <span className="text-slate-600">→</span>
                )}
              </div>
            ))}
          </div>
        </motion.div>

        <div className="nexora-glass relative overflow-hidden rounded-3xl p-4">
          <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-cyan-400/60 to-transparent" />
          <NeuralNetworkCanvas className="h-80 w-full sm:h-96" />
          <div className="mt-2 flex items-center justify-between border-t border-slate-800/80 px-2 pt-3 text-xs text-slate-400">
            <span className="font-mono text-cyan-300">LANGGRAPH ORCHESTRATOR</span>
            <span>Gemini • OpenAI • Ollama</span>
          </div>
        </div>
      </section>

      {/* Architecture */}
      <section id="architecture" className="mx-auto max-w-7xl px-4 py-14 sm:px-6">
        <div className="nexora-glass rounded-3xl p-8">
          <h2 className="font-display text-2xl font-bold text-white sm:text-3xl">
            Unified Multi-Agent Architecture
          </h2>
          <p className="mt-2 max-w-3xl text-sm text-slate-400">
            Every capability shares one PostgreSQL + pgvector persistence layer, Argon2 + JWT
            RBAC authentication, organization-level tenant isolation, and structured LangGraph state checkpoints.
          </p>
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { title: "Provider-Independent AI", desc: "Switch seamlessly across Google Gemini, OpenAI, and local Ollama models with encrypted keys." },
              { title: "Digital Memory Universe", desc: "Persistent personal, project, conversation, and document embeddings with interactive knowledge graphs." },
              { title: "Future Lab Simulation", desc: "Mathematical multi-scenario projections kept strictly separate from AI-assisted narrative analysis." },
              { title: "Human-Gated Automation", desc: "Sensitive external actions pause for explicit user confirmation and full audit logging." },
            ].map((card) => (
              <div key={card.title} className="rounded-2xl border border-slate-800/80 bg-midnight-950/70 p-5">
                <h3 className="font-display text-base font-semibold text-white">{card.title}</h3>
                <p className="mt-2 text-xs leading-relaxed text-slate-400">{card.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 9 Specialized Agents */}
      <section id="agents" className="mx-auto max-w-7xl px-4 py-14 sm:px-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-widest text-cyan-400">
              Agent Universe
            </p>
            <h2 className="mt-1 font-display text-2xl font-bold text-white sm:text-3xl">
              9 Specialized Autonomous Agents
            </h2>
          </div>
          <Bot className="h-7 w-7 text-violet-400" />
        </div>

        <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {AGENT_HIGHLIGHTS.map((agent) => {
            const Icon = agent.icon;
            return (
              <div key={agent.name} className="nexora-glass-hover rounded-2xl p-5">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-500/15 border border-blue-500/30 text-cyan-300">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="font-display text-base font-semibold text-white">
                    {agent.name}
                  </h3>
                </div>
                <p className="mt-3 text-sm text-slate-400">{agent.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Use Cases & Tech */}
      <section id="use-cases" className="mx-auto max-w-7xl px-4 py-14 sm:px-6">
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="nexora-glass rounded-3xl p-7">
            <h3 className="font-display text-xl font-bold text-white">Enterprise Use Cases</h3>
            <ul className="mt-4 space-y-3 text-sm text-slate-300">
              <li className="flex items-start gap-2.5"><Check className="mt-0.5 h-4 w-4 text-cyan-400 shrink-0" />Strategic scenario forecasting in Future Lab with downloadable Markdown executive reports.</li>
              <li className="flex items-start gap-2.5"><Check className="mt-0.5 h-4 w-4 text-cyan-400 shrink-0" />Grounded organizational knowledge retrieval across uploaded specs, docs, and project memories.</li>
              <li className="flex items-start gap-2.5"><Check className="mt-0.5 h-4 w-4 text-cyan-400 shrink-0" />Creation Studio multi-file architecture & code generation packaged as downloadable ZIP archives.</li>
              <li className="flex items-start gap-2.5"><Check className="mt-0.5 h-4 w-4 text-cyan-400 shrink-0" />Verification-first research & security auditing with complete organization RBAC isolation.</li>
            </ul>
          </div>
          <div className="nexora-glass rounded-3xl p-7">
            <h3 className="font-display text-xl font-bold text-white">Production Technology Stack</h3>
            <div className="mt-4 grid grid-cols-2 gap-2.5 text-xs font-mono text-slate-300">
              {[
                "React 18 + TypeScript + Vite",
                "Python 3.12 + FastAPI Async",
                "Tailwind + Framer Motion",
                "SQLAlchemy 2.0 + Alembic",
                "Three.js + React Three Fiber",
                "PostgreSQL + pgvector",
                "TanStack Query + Zustand",
                "LangChain + LangGraph",
                "Recharts Data Viz",
                "Redis + Celery + WebSockets",
                "Argon2id + JWT Rotation",
                "Docker + AWS-Ready Infra",
              ].map((tech) => (
                <div key={tech} className="rounded-xl border border-slate-800 bg-midnight-950/70 px-3 py-2">
                  {tech}
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section id="pricing" className="mx-auto max-w-7xl px-4 py-14 sm:px-6">
        <div className="text-center">
          <h2 className="font-display text-3xl font-bold text-white">
            Transparent SaaS Tiers
          </h2>
          <p className="mt-2 text-sm text-slate-400">
            Start immediately with full workspace features and scale to enterprise VPC deployments.
          </p>
        </div>

        <div className="mt-10 grid gap-6 lg:grid-cols-3">
          {PRICING_TIERS.map((tier) => (
            <div
              key={tier.name}
              className={`rounded-3xl p-7 ${
                tier.highlighted
                  ? "border border-blue-500/50 bg-gradient-to-b from-blue-950/40 to-midnight-900/90 shadow-glow"
                  : "nexora-glass"
              }`}
            >
              <h3 className="font-display text-xl font-bold text-white">{tier.name}</h3>
              <div className="mt-3 flex items-baseline gap-1">
                <span className="font-display text-4xl font-bold text-white">{tier.price}</span>
                <span className="text-sm text-slate-400">{tier.period}</span>
              </div>
              <p className="mt-2 text-sm text-slate-400">{tier.desc}</p>
              <ul className="mt-6 space-y-2.5 text-sm text-slate-300">
                {tier.features.map((f) => (
                  <li key={f} className="flex items-center gap-2">
                    <Check className="h-4 w-4 text-cyan-400 shrink-0" />
                    {f}
                  </li>
                ))}
              </ul>
              <Link
                to="/register"
                className={`mt-7 w-full ${
                  tier.highlighted ? "nexora-btn-primary" : "nexora-btn-secondary"
                }`}
              >
                Get Started
              </Link>
            </div>
          ))}
        </div>
      </section>

      <footer className="border-t border-slate-800/80 py-8 text-center text-xs text-slate-500">
        NEXORA – Autonomous Intelligence Ecosystem • Think Beyond. Predict Ahead. Create Without Limits.
      </footer>
    </div>
  );
}
