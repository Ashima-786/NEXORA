import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bot, CheckCircle2, Play, Settings2, Shield, XCircle } from "lucide-react";
import { nexoraApi } from "@/services/api/nexora";
import {
  ErrorBanner,
  GlassCard,
  LoadingSkeleton,
  StatusBadge,
} from "@/components/common/UIPrimitives";
import type { AIAgent } from "@/types";

export default function AgentsPage() {
  const queryClient = useQueryClient();
  const [selectedAgent, setSelectedAgent] = useState<AIAgent | null>(null);
  const [customInstructions, setCustomInstructions] = useState("");
  const [taskTitle, setTaskTitle] = useState("");
  const [taskObjective, setTaskObjective] = useState("");
  const [requiresApproval, setRequiresApproval] = useState(false);
  const [actionMsg, setActionMsg] = useState<string | null>(null);

  const { data: agents = [], isLoading, error, refetch } = useQuery({
    queryKey: ["agents"],
    queryFn: () => nexoraApi.listAgents(),
  });

  const { data: tasks = [], refetch: refetchTasks } = useQuery({
    queryKey: ["tasks"],
    queryFn: () => nexoraApi.listTasks(),
  });

  const { data: history = [] } = useQuery({
    queryKey: ["agent-history", selectedAgent?.slug],
    queryFn: () =>
      selectedAgent ? nexoraApi.getAgentHistory(selectedAgent.slug) : Promise.resolve([]),
    enabled: Boolean(selectedAgent),
  });

  async function handleRunTask() {
    if (!taskTitle.trim() || !taskObjective.trim()) return;
    await nexoraApi.createTask({
      title: taskTitle,
      objective: taskObjective,
      agent_slug: selectedAgent?.slug,
      workflow_mode: "sequential",
      requires_approval: requiresApproval,
    });
    setTaskTitle("");
    setTaskObjective("");
    setActionMsg("Task orchestrated and logged.");
    await Promise.all([
      refetchTasks(),
      queryClient.invalidateQueries({ queryKey: ["agents"] }),
    ]);
  }

  async function handleSaveConfig(agent: AIAgent, patch: Record<string, unknown>) {
    await nexoraApi.updateAgentConfig(agent.slug, patch);
    setActionMsg(`Updated configuration for ${agent.name}.`);
    refetch();
  }

  if (isLoading) return <LoadingSkeleton rows={6} />;
  if (error) return <ErrorBanner message="Failed to load agents." onRetry={() => refetch()} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Agent Universe</h1>
          <p className="text-sm text-slate-400">
            9 specialized autonomous agents governed by organization permissions and LangGraph orchestration.
          </p>
        </div>
        {actionMsg && (
          <span className="rounded-xl border border-cyan-500/30 bg-cyan-950/30 px-3 py-1.5 text-xs text-cyan-200">
            {actionMsg}
          </span>
        )}
      </div>

      {/* Agents Grid */}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {agents.map((agent) => (
          <GlassCard key={agent.id} hover className="flex flex-col justify-between">
            <div>
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600/20 border border-blue-500/30 text-cyan-300">
                    <Bot className="h-5 w-5" />
                  </div>
                  <div>
                    <h2 className="font-display text-base font-semibold text-white">
                      {agent.name}
                    </h2>
                    <p className="text-[11px] text-slate-400">{agent.category}</p>
                  </div>
                </div>
                <StatusBadge status={agent.current_status} />
              </div>

              <p className="mt-3 text-xs leading-relaxed text-slate-300">
                {agent.description}
              </p>

              <div className="mt-3 flex flex-wrap gap-1.5">
                {agent.capabilities.map((cap) => (
                  <span
                    key={cap}
                    className="rounded-lg border border-slate-800 bg-midnight-950/70 px-2 py-0.5 text-[11px] text-slate-300"
                  >
                    {cap}
                  </span>
                ))}
              </div>

              <div className="mt-3 flex flex-wrap items-center gap-1.5 text-[11px] text-slate-400">
                <Shield className="h-3.5 w-3.5 text-violet-400" />
                {agent.permissions.join(" • ")}
              </div>
            </div>

            <div className="mt-4 flex items-center justify-between border-t border-slate-800/80 pt-3 text-xs">
              <span className="font-mono text-slate-400">
                {agent.task_count} runs ({agent.completed_count} completed)
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => handleSaveConfig(agent, { is_enabled: !agent.is_enabled })}
                  className="rounded-lg border border-slate-700 px-2.5 py-1 text-[11px] text-slate-300 hover:bg-midnight-800"
                >
                  {agent.is_enabled ? "Enabled" : "Disabled"}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setSelectedAgent(agent);
                    setCustomInstructions(agent.custom_instructions || "");
                  }}
                  className="inline-flex items-center gap-1 rounded-lg bg-blue-600/20 border border-blue-500/40 px-2.5 py-1 text-[11px] text-cyan-200 hover:bg-blue-600/30"
                >
                  <Settings2 className="h-3 w-3" />
                  Inspect
                </button>
              </div>
            </div>
          </GlassCard>
        ))}
      </div>

      {/* Selected Agent Inspector & Direct Task Runner */}
      <div className="grid gap-6 lg:grid-cols-2">
        <GlassCard>
          <h3 className="font-display text-base font-semibold text-white">
            Dispatch Structured Agent Task
            {selectedAgent ? ` (${selectedAgent.name})` : ""}
          </h3>
          <div className="mt-4 space-y-3">
            <input
              value={taskTitle}
              onChange={(e) => setTaskTitle(e.target.value)}
              placeholder="Task title..."
              className="nexora-input"
            />
            <textarea
              rows={3}
              value={taskObjective}
              onChange={(e) => setTaskObjective(e.target.value)}
              placeholder="Describe the objective for the LangGraph multi-agent pipeline..."
              className="nexora-input"
            />
            <label className="flex items-center gap-2 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={requiresApproval}
                onChange={(e) => setRequiresApproval(e.target.checked)}
              />
              Pause at human approval checkpoint before execution
            </label>
            <button type="button" onClick={handleRunTask} className="nexora-btn-primary">
              <Play className="h-4 w-4" />
              Run Agent Task
            </button>
          </div>

          {selectedAgent && (
            <div className="mt-6 border-t border-slate-800 pt-4 space-y-3">
              <h4 className="text-xs font-semibold uppercase tracking-wider text-cyan-400">
                Configure {selectedAgent.name}
              </h4>
              <textarea
                rows={2}
                value={customInstructions}
                onChange={(e) => setCustomInstructions(e.target.value)}
                placeholder="Optional organization-level custom instructions..."
                className="nexora-input text-xs"
              />
              <button
                type="button"
                onClick={() =>
                  handleSaveConfig(selectedAgent, { custom_instructions: customInstructions })
                }
                className="nexora-btn-secondary text-xs"
              >
                Save Agent Instructions
              </button>

              {history.length > 0 && (
                <div className="mt-3 space-y-1.5">
                  <p className="text-xs font-medium text-slate-400">Agent Execution History</p>
                  {history.slice(0, 4).map((h) => (
                    <div
                      key={h.id}
                      className="flex items-center justify-between rounded-lg bg-midnight-950/70 px-3 py-1.5 text-xs"
                    >
                      <span className="truncate text-slate-300">{h.title}</span>
                      <StatusBadge status={h.status} />
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </GlassCard>

        <GlassCard>
          <h3 className="font-display text-base font-semibold text-white mb-3">
            Task Execution Queue & Logs
          </h3>
          <div className="max-h-96 space-y-3 overflow-y-auto">
            {tasks.length === 0 ? (
              <p className="py-8 text-center text-xs text-slate-500">
                No tasks have been executed yet.
              </p>
            ) : (
              tasks.map((t) => (
                <div
                  key={t.id}
                  className="rounded-xl border border-slate-800 bg-midnight-950/70 p-3.5 text-xs"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-slate-100">{t.title}</span>
                    <StatusBadge status={t.status} />
                  </div>
                  <p className="mt-1 text-slate-400">
                    Stage: <span className="font-mono text-cyan-300">{t.current_stage}</span> • Verification:{" "}
                    {t.verification_status}
                  </p>
                  {t.status === "awaiting_approval" && (
                    <div className="mt-2.5 flex gap-2">
                      <button
                        type="button"
                        onClick={async () => {
                          await nexoraApi.approveTask(t.id);
                          refetchTasks();
                        }}
                        className="inline-flex items-center gap-1 rounded-lg bg-emerald-600/25 border border-emerald-500/40 px-2.5 py-1 text-emerald-200"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Approve & Execute
                      </button>
                      <button
                        type="button"
                        onClick={async () => {
                          await nexoraApi.cancelTask(t.id);
                          refetchTasks();
                        }}
                        className="inline-flex items-center gap-1 rounded-lg bg-rose-600/20 border border-rose-500/40 px-2.5 py-1 text-rose-200"
                      >
                        <XCircle className="h-3.5 w-3.5" />
                        Cancel
                      </button>
                    </div>
                  )}
                  {t.logs.length > 0 && (
                    <div className="mt-2 space-y-1 border-t border-slate-800/70 pt-2">
                      {t.logs.slice(-3).map((l) => (
                        <p key={l.id} className="font-mono text-[11px] text-slate-400">
                          [{l.stage}] {l.message}
                        </p>
                      ))}
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        </GlassCard>
      </div>
    </div>
  );
}
