import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  Bot,
  Brain,
  Compass,
  FlaskConical,
  MessageSquareCode,
  Mic,
  MicOff,
  Send,
  Settings,
  Sparkles,
  Workflow,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { nexoraApi } from "@/services/api/nexora";
import {
  ErrorBanner,
  GlassCard,
  LoadingSkeleton,
  StatusBadge,
} from "@/components/common/UIPrimitives";

export default function DashboardPage() {
  const navigate = useNavigate();
  const [commandInput, setCommandInput] = useState("");
  const [listening, setListening] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["dashboard-overview"],
    queryFn: () => nexoraApi.getDashboardOverview(),
  });

  const speechSupported =
    typeof window !== "undefined" &&
    ("SpeechRecognition" in window || "webkitSpeechRecognition" in window);

  function handleVoiceToggle() {
    if (!speechSupported) return;
    const Rec =
      (window as unknown as Record<string, unknown>).SpeechRecognition ||
      (window as unknown as Record<string, unknown>).webkitSpeechRecognition;
    if (typeof Rec !== "function") return;
    const recognition = new (Rec as new () => {
      lang: string;
      interimResults: boolean;
      onresult: (ev: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
      onerror: () => void;
      onend: () => void;
      start: () => void;
    })();
    recognition.lang = "en-US";
    recognition.interimResults = false;
    setListening(true);
    recognition.onresult = (ev) => {
      const text = ev.results[0]?.[0]?.transcript || "";
      setCommandInput((prev) => (prev ? `${prev} ${text}` : text));
    };
    recognition.onerror = () => setListening(false);
    recognition.onend = () => setListening(false);
    recognition.start();
  }

  async function handleCommandSubmit(e: FormEvent) {
    e.preventDefault();
    if (!commandInput.trim()) return;
    setSubmitting(true);
    try {
      const res = await nexoraApi.executeIntelligence({
        prompt: commandInput.trim(),
        workflow_mode: "auto",
      });
      navigate(`/intelligence?conversation=${res.conversation_id}`);
    } finally {
      setSubmitting(false);
    }
  }

  if (isLoading) return <LoadingSkeleton rows={5} />;
  if (error || !data) {
    return (
      <ErrorBanner
        message="Unable to load command center metrics."
        onRetry={() => refetch()}
      />
    );
  }

  return (
    <div className="space-y-6">
      {/* Personalized Greeting & Interactive Command Input */}
      <GlassCard className="relative overflow-hidden border-blue-500/30">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-widest text-cyan-400">
              {data.organization_name} • Command Center
            </p>
            <h1 className="mt-1 font-display text-2xl font-bold text-white sm:text-3xl">
              {data.greeting}, {data.user_name}
            </h1>
          </div>
          {data.configured_providers_count === 0 && (
            <button
              type="button"
              onClick={() => navigate("/settings")}
              className="flex items-center gap-2 rounded-xl border border-amber-500/40 bg-amber-500/10 px-3.5 py-2 text-xs text-amber-200 hover:bg-amber-500/20"
            >
              <Settings className="h-4 w-4" />
              No AI Provider Configured — Setup in Settings
            </button>
          )}
        </div>

        <form onSubmit={handleCommandSubmit} className="mt-5 flex flex-col gap-3 sm:flex-row">
          <div className="relative flex-1">
            <Sparkles className="pointer-events-none absolute left-4 top-3.5 h-4 w-4 text-cyan-400" />
            <input
              value={commandInput}
              onChange={(e) => setCommandInput(e.target.value)}
              placeholder="What would you like NEXORA to accomplish?"
              className="nexora-input py-3 pl-11 pr-12 text-sm"
            />
            {speechSupported && (
              <button
                type="button"
                onClick={handleVoiceToggle}
                title="Voice Input"
                className="absolute right-3 top-2.5 rounded-lg p-1.5 text-slate-400 hover:bg-midnight-800 hover:text-cyan-300"
              >
                {listening ? (
                  <MicOff className="h-4 w-4 text-rose-400" />
                ) : (
                  <Mic className="h-4 w-4" />
                )}
              </button>
            )}
          </div>
          <button
            type="submit"
            disabled={submitting || !commandInput.trim()}
            className="nexora-btn-primary px-6 py-3"
          >
            <Send className="h-4 w-4" />
            {submitting ? "Orchestrating..." : "Execute"}
          </button>
        </form>

        {/* Quick Actions */}
        <div className="mt-4 flex flex-wrap gap-2">
          {[
            { label: "New Chat", to: "/intelligence", icon: MessageSquareCode },
            { label: "Launch Simulation", to: "/future-lab", icon: FlaskConical },
            { label: "Add Memory", to: "/memory", icon: Brain },
            { label: "Start Research", to: "/research", icon: Compass },
            { label: "Build Artifact", to: "/creation-studio", icon: Sparkles },
            { label: "Create Workflow", to: "/automation", icon: Workflow },
          ].map((qa) => {
            const Icon = qa.icon;
            return (
              <button
                key={qa.label}
                type="button"
                onClick={() => navigate(qa.to)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-800 bg-midnight-950/70 px-3 py-1.5 text-xs text-slate-300 hover:border-blue-500/40 hover:text-white"
              >
                <Icon className="h-3.5 w-3.5 text-cyan-400" />
                {qa.label}
              </button>
            );
          })}
        </div>
      </GlassCard>

      {/* KPI Metrics */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: "Active / Completed Tasks", value: `${data.active_tasks_count} / ${data.completed_tasks_count}`, sub: "LangGraph orchestrations" },
          { label: "Knowledge & Memory", value: `${data.memories_count} / ${data.documents_count}`, sub: "Memories / Indexed docs" },
          { label: "Simulations & Workflows", value: `${data.simulations_count} / ${data.workflows_count}`, sub: "Future Lab / Automations" },
          { label: "Tokens Used", value: data.usage_summary.total_tokens.toLocaleString(), sub: `Limit: ${data.usage_summary.monthly_token_limit.toLocaleString()}` },
        ].map((kpi) => (
          <GlassCard key={kpi.label} hover>
            <p className="text-xs font-medium text-slate-400">{kpi.label}</p>
            <p className="mt-2 font-display text-2xl font-bold text-white">{kpi.value}</p>
            <p className="mt-1 text-xs text-cyan-400">{kpi.sub}</p>
          </GlassCard>
        ))}
      </div>

      {/* Main Grid: Active Tasks, Usage Chart, Recent Conversations & Agent Activity */}
      <div className="grid gap-6 lg:grid-cols-3">
        <GlassCard className="lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="font-display text-base font-semibold text-white">
              Usage Telemetry
            </h2>
            <span className="text-xs text-slate-400">
              Est. Cost: ${data.usage_summary.estimated_cost_usd.toFixed(4)}
            </span>
          </div>
          {data.usage_summary.daily_series.length === 0 ? (
            <div className="flex h-52 items-center justify-center rounded-xl border border-dashed border-slate-800 text-xs text-slate-500">
              Token usage telemetry will appear here once AI model runs occur.
            </div>
          ) : (
            <div className="h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data.usage_summary.daily_series}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="date" stroke="#64748b" fontSize={11} />
                  <YAxis stroke="#64748b" fontSize={11} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0b1122",
                      borderColor: "#1e293b",
                      borderRadius: "12px",
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="tokens"
                    stroke="#22d3ee"
                    fill="#3b82f6"
                    fillOpacity={0.22}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </GlassCard>

        <GlassCard>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="font-display text-base font-semibold text-white">
              Recent Conversations
            </h2>
            <button
              type="button"
              onClick={() => navigate("/intelligence")}
              className="text-xs text-cyan-400 hover:underline"
            >
              Open Chat
            </button>
          </div>
          <div className="space-y-2.5">
            {data.recent_conversations.length === 0 ? (
              <p className="py-6 text-center text-xs text-slate-500">
                No conversations yet. Start one with the command bar above.
              </p>
            ) : (
              data.recent_conversations.map((conv) => (
                <button
                  key={conv.id}
                  type="button"
                  onClick={() => navigate(`/intelligence?conversation=${conv.id}`)}
                  className="w-full rounded-xl border border-slate-800/80 bg-midnight-950/70 p-3 text-left hover:border-blue-500/40"
                >
                  <p className="truncate text-sm font-medium text-slate-200">{conv.title}</p>
                  <p className="mt-1 text-[11px] text-slate-400">
                    Agent: {conv.active_agent_slug || "Multi-agent auto"}
                  </p>
                </button>
              ))
            )}
          </div>
        </GlassCard>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <GlassCard>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="font-display text-base font-semibold text-white flex items-center gap-2">
              <Activity className="h-4 w-4 text-cyan-400" />
              Recent Agent Tasks
            </h2>
            <button
              type="button"
              onClick={() => navigate("/agents")}
              className="text-xs text-cyan-400 hover:underline"
            >
              View All
            </button>
          </div>
          <div className="space-y-2.5">
            {data.recent_tasks.length === 0 ? (
              <p className="py-6 text-center text-xs text-slate-500">
                No tasks executed yet.
              </p>
            ) : (
              data.recent_tasks.map((t) => (
                <div
                  key={t.id}
                  className="flex items-center justify-between gap-3 rounded-xl border border-slate-800/80 bg-midnight-950/60 px-3.5 py-2.5"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-slate-200">{t.title}</p>
                    <p className="text-[11px] font-mono text-slate-400">
                      Stage: {t.current_stage}
                    </p>
                  </div>
                  <StatusBadge status={t.status} />
                </div>
              ))
            )}
          </div>
        </GlassCard>

        <GlassCard>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="font-display text-base font-semibold text-white flex items-center gap-2">
              <Bot className="h-4 w-4 text-violet-400" />
              Agent Activity
            </h2>
            <button
              type="button"
              onClick={() => navigate("/agents")}
              className="text-xs text-cyan-400 hover:underline"
            >
              Manage Agents
            </button>
          </div>
          <div className="grid gap-2 sm:grid-cols-2">
            {data.agent_activity.map((a) => (
              <div
                key={a.slug}
                className="flex items-center justify-between rounded-xl border border-slate-800/80 bg-midnight-950/60 px-3 py-2 text-xs"
              >
                <span className="truncate font-medium text-slate-200">{a.name}</span>
                <span className="ml-2 font-mono text-cyan-400">{a.task_count} runs</span>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>
    </div>
  );
}
