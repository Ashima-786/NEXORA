import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Compass, Download, FileSearch, Trash2 } from "lucide-react";
import { nexoraApi } from "@/services/api/nexora";
import {
  EmptyState,
  GlassCard,
  LoadingSkeleton,
  StatusBadge,
} from "@/components/common/UIPrimitives";
import type { ResearchSession } from "@/types";

export default function ResearchPage() {
  const queryClient = useQueryClient();
  const [topic, setTopic] = useState("");
  const [objective, setObjective] = useState("");
  const [running, setRunning] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const { data: sessions = [], isLoading } = useQuery({
    queryKey: ["research"],
    queryFn: () => nexoraApi.listResearch(),
  });

  const activeSession: ResearchSession | undefined =
    sessions.find((s) => s.id === selectedId) || sessions[0];

  async function handleStart(e: FormEvent) {
    e.preventDefault();
    if (!topic.trim()) return;
    setRunning(true);
    try {
      const created = await nexoraApi.createResearch({
        topic,
        objective: objective || undefined,
        include_knowledge_base: true,
        include_memories: true,
      });
      setSelectedId(created.id);
      setTopic("");
      setObjective("");
      queryClient.invalidateQueries({ queryKey: ["research"] });
    } finally {
      setRunning(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">Research Universe</h1>
        <p className="text-sm text-slate-400">
          Multi-agent investigation separating retrieved workspace evidence from AI interpretation and fact checks.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <GlassCard className="lg:col-span-1">
          <h2 className="font-display text-base font-semibold text-white flex items-center gap-2">
            <Compass className="h-4 w-4 text-cyan-400" />
            Launch Investigation
          </h2>
          <form onSubmit={handleStart} className="mt-4 space-y-3">
            <input
              required
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="Research topic..."
              className="nexora-input"
            />
            <textarea
              rows={3}
              value={objective}
              onChange={(e) => setObjective(e.target.value)}
              placeholder="Specific questions, scope, or verification criteria..."
              className="nexora-input"
            />
            <button type="submit" disabled={running} className="nexora-btn-primary w-full">
              <FileSearch className="h-4 w-4" />
              {running ? "Investigating..." : "Run Research Pipeline"}
            </button>
          </form>

          <div className="mt-5 border-t border-slate-800 pt-4 space-y-2">
            <p className="text-xs font-semibold text-slate-400">Research History</p>
            {sessions.map((s) => (
              <div
                key={s.id}
                className="flex items-center justify-between rounded-xl border border-slate-800 bg-midnight-950/60 px-3 py-2 text-xs"
              >
                <button
                  type="button"
                  onClick={() => setSelectedId(s.id)}
                  className="truncate text-left font-medium text-slate-200 hover:text-cyan-300"
                >
                  {s.topic}
                </button>
                <button
                  type="button"
                  onClick={async () => {
                    await nexoraApi.deleteResearch(s.id);
                    queryClient.invalidateQueries({ queryKey: ["research"] });
                  }}
                  className="text-slate-500 hover:text-rose-400"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
          </div>
        </GlassCard>

        <GlassCard className="lg:col-span-2">
          {isLoading ? (
            <LoadingSkeleton rows={4} />
          ) : !activeSession ? (
            <EmptyState
              title="No Research Sessions Yet"
              description="Enter a topic to synthesize grounded workspace documents, memories, and verification confidence."
            />
          ) : (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="font-display text-lg font-bold text-white">
                    {activeSession.topic}
                  </h2>
                  <p className="text-xs text-slate-400">
                    Confidence Score: {(activeSession.confidence_score * 100).toFixed(0)}%
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={activeSession.status} />
                  {activeSession.report_markdown && (
                    <button
                      type="button"
                      onClick={() => {
                        const blob = new Blob([activeSession.report_markdown || ""], {
                          type: "text/markdown",
                        });
                        const url = URL.createObjectURL(blob);
                        const a = document.createElement("a");
                        a.href = url;
                        a.download = `nexora-research-${activeSession.id.slice(0, 8)}.md`;
                        a.click();
                        URL.revokeObjectURL(url);
                      }}
                      className="nexora-btn-secondary py-1.5 px-3 text-xs"
                    >
                      <Download className="h-3.5 w-3.5 text-cyan-400" />
                      Export MD
                    </button>
                  )}
                </div>
              </div>

              <div className="grid gap-3 md:grid-cols-2">
                <div className="rounded-xl border border-slate-800 bg-midnight-950/70 p-3.5 text-xs">
                  <p className="font-mono text-cyan-400 mb-2">RESEARCH PLAN</p>
                  <ol className="list-decimal list-inside space-y-1 text-slate-300">
                    {activeSession.research_plan.map((step, i) => (
                      <li key={i}>{step}</li>
                    ))}
                  </ol>
                </div>

                <div className="rounded-xl border border-slate-800 bg-midnight-950/70 p-3.5 text-xs">
                  <p className="font-mono text-violet-300 mb-2">FACT CHECKS</p>
                  <div className="space-y-2">
                    {activeSession.fact_check_notes.map((fc, i) => (
                      <div key={i} className="flex items-start gap-2">
                        <CheckCircle2 className="h-4 w-4 shrink-0 text-cyan-400 mt-0.5" />
                        <div>
                          <p className="font-semibold text-slate-200">{fc.check}</p>
                          <p className="text-slate-400">{fc.detail}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="rounded-xl border border-emerald-500/25 bg-emerald-950/15 p-4 text-xs">
                <p className="font-mono text-emerald-300 mb-2">
                  RETRIEVED EVIDENCE & SOURCES ({activeSession.sources.length})
                </p>
                {activeSession.sources.length === 0 ? (
                  <p className="text-slate-400">{activeSession.evidence_summary}</p>
                ) : (
                  <div className="space-y-2">
                    {activeSession.sources.map((src) => (
                      <div key={src.id} className="rounded-lg border border-slate-800 bg-midnight-950/70 p-2.5">
                        <div className="flex items-center justify-between">
                          <span className="font-semibold text-white">{src.title}</span>
                          <span className="font-mono text-emerald-300">
                            reliability {(src.reliability_score * 100).toFixed(0)}%
                          </span>
                        </div>
                        <p className="mt-1 text-slate-300">{src.excerpt}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {activeSession.ai_interpretation && (
                <div className="rounded-xl border border-slate-800 bg-midnight-950/70 p-4 text-xs">
                  <p className="font-mono text-violet-300 mb-1.5">
                    AI INTERPRETATION (SEPARATE FROM RETRIEVED SOURCES)
                  </p>
                  <p className="whitespace-pre-wrap text-slate-300 leading-relaxed">
                    {activeSession.ai_interpretation}
                  </p>
                </div>
              )}
            </div>
          )}
        </GlassCard>
      </div>
    </div>
  );
}
