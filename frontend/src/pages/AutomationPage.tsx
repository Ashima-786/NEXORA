import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  CheckCircle2,
  Play,
  Plus,
  RotateCcw,
  Trash2,
  Workflow,
} from "lucide-react";
import { nexoraApi } from "@/services/api/nexora";
import {
  EmptyState,
  GlassCard,
  LoadingSkeleton,
  StatusBadge,
} from "@/components/common/UIPrimitives";
import type { AutomationWorkflow, WorkflowExecution } from "@/types";

export default function AutomationPage() {
  const queryClient = useQueryClient();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [triggerType, setTriggerType] = useState("manual");
  const [actionType, setActionType] = useState("notify_team");
  const [actionLabel, setActionLabel] = useState("");
  const [isSensitive, setIsSensitive] = useState(false);
  const [pendingConfirmExec, setPendingConfirmExec] = useState<WorkflowExecution | null>(null);

  const { data: workflows = [], isLoading } = useQuery({
    queryKey: ["workflows"],
    queryFn: () => nexoraApi.listWorkflows(),
  });

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    if (!name.trim() || !actionLabel.trim()) return;
    const sensitiveFlag =
      isSensitive ||
      ["send_email", "make_purchase", "modify_external_account", "delete_files"].includes(
        actionType
      );
    await nexoraApi.createWorkflow({
      name,
      description: description || undefined,
      trigger_type: triggerType,
      actions: [
        {
          type: actionType,
          label: actionLabel,
          is_sensitive: sensitiveFlag,
        },
      ],
      assigned_agent_slug: "automation",
      requires_confirmation: sensitiveFlag,
      is_enabled: true,
    });
    setName("");
    setDescription("");
    setActionLabel("");
    queryClient.invalidateQueries({ queryKey: ["workflows"] });
  }

  async function handleExecute(wf: AutomationWorkflow) {
    const exec = await nexoraApi.executeWorkflow(wf.id, false);
    if (exec.status === "pending_confirmation") {
      setPendingConfirmExec(exec);
    }
    queryClient.invalidateQueries({ queryKey: ["workflows"] });
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">Automation Hub</h1>
        <p className="text-sm text-slate-400">
          Orchestrate trigger-action workflows with mandatory human confirmation before sensitive external operations.
        </p>
      </div>

      {/* Explicit Confirmation Modal */}
      {pendingConfirmExec && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
          <div className="nexora-glass max-w-md rounded-2xl p-6 border-amber-500/40">
            <div className="flex items-center gap-2.5 text-amber-300">
              <AlertTriangle className="h-5 w-5" />
              <h2 className="font-display text-lg font-bold">
                Explicit Confirmation Required
              </h2>
            </div>
            <p className="mt-2 text-sm text-slate-300">
              This workflow contains sensitive actions (such as sending emails, modifying external accounts, or deleting files). Confirm execution?
            </p>
            <div className="mt-5 flex justify-end gap-3">
              <button
                type="button"
                onClick={() => setPendingConfirmExec(null)}
                className="nexora-btn-secondary"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={async () => {
                  await nexoraApi.confirmExecution(pendingConfirmExec.id);
                  setPendingConfirmExec(null);
                  queryClient.invalidateQueries({ queryKey: ["workflows"] });
                }}
                className="nexora-btn-primary"
              >
                <CheckCircle2 className="h-4 w-4" />
                Confirm & Execute
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <GlassCard className="lg:col-span-1">
          <h2 className="font-display text-base font-semibold text-white flex items-center gap-2">
            <Plus className="h-4 w-4 text-cyan-400" />
            Create Workflow
          </h2>
          <form onSubmit={handleCreate} className="mt-4 space-y-3">
            <input
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Workflow name..."
              className="nexora-input"
            />
            <input
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Description..."
              className="nexora-input text-xs"
            />
            <select
              value={triggerType}
              onChange={(e) => setTriggerType(e.target.value)}
              className="nexora-input text-xs"
            >
              <option value="manual">Manual Trigger</option>
              <option value="schedule">Scheduled Trigger</option>
              <option value="webhook">Webhook Trigger</option>
              <option value="event">Workspace Event</option>
            </select>
            <select
              value={actionType}
              onChange={(e) => setActionType(e.target.value)}
              className="nexora-input text-xs"
            >
              <option value="notify_team">Internal Notification</option>
              <option value="sync_memory">Index Knowledge Summary</option>
              <option value="send_email">Send Email (Sensitive)</option>
              <option value="modify_external_account">Modify External Account (Sensitive)</option>
              <option value="delete_files">Delete Files (Sensitive)</option>
            </select>
            <input
              required
              value={actionLabel}
              onChange={(e) => setActionLabel(e.target.value)}
              placeholder="Action label (e.g. Send weekly briefing)"
              className="nexora-input text-xs"
            />
            <label className="flex items-center gap-2 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={isSensitive}
                onChange={(e) => setIsSensitive(e.target.checked)}
              />
              Always require explicit human confirmation
            </label>
            <button type="submit" className="nexora-btn-primary w-full">
              <Workflow className="h-4 w-4" />
              Save Workflow
            </button>
          </form>
        </GlassCard>

        <div className="lg:col-span-2 space-y-4">
          {isLoading ? (
            <LoadingSkeleton rows={4} />
          ) : workflows.length === 0 ? (
            <EmptyState
              title="No Workflows Configured"
              description="Create a workflow with triggers, assigned agents, and confirmation gates."
            />
          ) : (
            workflows.map((wf) => (
              <GlassCard key={wf.id}>
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <h3 className="font-display text-base font-semibold text-white">
                        {wf.name}
                      </h3>
                      <StatusBadge status={wf.is_enabled ? "configured" : "idle"} />
                    </div>
                    <p className="mt-1 text-xs text-slate-400">
                      Trigger: {wf.trigger_type} • Agent: {wf.assigned_agent_slug} •{" "}
                      {wf.requires_confirmation ? "Confirmation Gated" : "Auto-Approved"}
                    </p>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={async () => {
                        await nexoraApi.updateWorkflow(wf.id, { is_enabled: !wf.is_enabled });
                        queryClient.invalidateQueries({ queryKey: ["workflows"] });
                      }}
                      className="nexora-btn-secondary py-1.5 px-3 text-xs"
                    >
                      {wf.is_enabled ? "Disable" : "Enable"}
                    </button>
                    <button
                      type="button"
                      disabled={!wf.is_enabled}
                      onClick={() => handleExecute(wf)}
                      className="nexora-btn-primary py-1.5 px-3 text-xs"
                    >
                      <Play className="h-3.5 w-3.5" />
                      Run
                    </button>
                    <button
                      type="button"
                      onClick={async () => {
                        await nexoraApi.deleteWorkflow(wf.id);
                        queryClient.invalidateQueries({ queryKey: ["workflows"] });
                      }}
                      className="p-1.5 text-slate-500 hover:text-rose-400"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>

                {wf.executions.length > 0 && (
                  <div className="mt-4 space-y-2 border-t border-slate-800/80 pt-3">
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                      Recent Executions
                    </p>
                    {wf.executions.slice(0, 3).map((ex) => (
                      <div
                        key={ex.id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-midnight-950/70 px-3 py-2 text-xs"
                      >
                        <div className="flex items-center gap-2">
                          <StatusBadge status={ex.status} />
                          <span className="text-slate-300">
                            {ex.logs[ex.logs.length - 1]?.detail || "Logged execution"}
                          </span>
                        </div>
                        <div className="flex items-center gap-2">
                          {ex.status === "pending_confirmation" && (
                            <button
                              type="button"
                              onClick={() => setPendingConfirmExec(ex)}
                              className="text-amber-300 hover:underline"
                            >
                              Confirm Now
                            </button>
                          )}
                          {ex.status === "failed" && (
                            <button
                              type="button"
                              onClick={async () => {
                                await nexoraApi.retryExecution(ex.id);
                                queryClient.invalidateQueries({ queryKey: ["workflows"] });
                              }}
                              className="inline-flex items-center gap-1 text-cyan-400 hover:underline"
                            >
                              <RotateCcw className="h-3 w-3" />
                              Retry
                            </button>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </GlassCard>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
