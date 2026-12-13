import { useEffect, useState, type ChangeEvent, type FormEvent } from "react";
import { useSearchParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Bot,
  FileUp,
  Plus,
  Send,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { nexoraApi } from "@/services/api/nexora";
import { useAuthStore } from "@/store/authStore";
import {
  EmptyState,
  ErrorBanner,
  GlassCard,
  LoadingSkeleton,
  StatusBadge,
} from "@/components/common/UIPrimitives";
import { cn } from "@/utils/cn";

export default function IntelligencePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const queryClient = useQueryClient();
  const activeConvId = searchParams.get("conversation");

  const [prompt, setPrompt] = useState("");
  const [selectedAgent, setSelectedAgent] = useState<string>("");
  const [workflowMode, setWorkflowMode] = useState("auto");
  const [requireApproval, setRequireApproval] = useState(false);
  const [useStreaming, setUseStreaming] = useState(false);
  const [streamingReply, setStreamingReply] = useState<string>("");
  const [attachedDocIds, setAttachedDocIds] = useState<string[]>([]);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastPipelineMeta, setLastPipelineMeta] = useState<{
    stage: string;
    agents: string[];
    notes: string[];
    providerConfigured: boolean;
  } | null>(null);

  const { data: conversations = [], isLoading: convLoading } = useQuery({
    queryKey: ["conversations"],
    queryFn: () => nexoraApi.listConversations(),
  });

  const { data: agents = [] } = useQuery({
    queryKey: ["agents"],
    queryFn: () => nexoraApi.listAgents(),
  });

  const { data: messages = [], refetch: refetchMessages } = useQuery({
    queryKey: ["messages", activeConvId],
    queryFn: () =>
      activeConvId ? nexoraApi.getConversationMessages(activeConvId) : Promise.resolve([]),
    enabled: Boolean(activeConvId),
  });

  useEffect(() => {
    if (!activeConvId && conversations.length > 0) {
      setSearchParams({ conversation: conversations[0].id });
    }
  }, [activeConvId, conversations, setSearchParams]);

  async function handleNewConversation() {
    const conv = await nexoraApi.createConversation({
      title: "New Intelligence Session",
      active_agent_slug: selectedAgent || undefined,
    });
    await queryClient.invalidateQueries({ queryKey: ["conversations"] });
    setSearchParams({ conversation: conv.id });
  }

  async function handleDeleteConversation(id: string) {
    await nexoraApi.deleteConversation(id);
    await queryClient.invalidateQueries({ queryKey: ["conversations"] });
    if (activeConvId === id) {
      setSearchParams({});
    }
  }

  async function handleFileUpload(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const doc = await nexoraApi.uploadDocument(file);
      setAttachedDocIds((prev) => [...prev, doc.id]);
      queryClient.invalidateQueries({ queryKey: ["knowledge"] });
    } catch {
      setError("Failed to upload and index document.");
    }
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!prompt.trim() || sending) return;
    setError(null);
    setSending(true);
    const submittedPrompt = prompt.trim();
    try {
      if (useStreaming) {
        const { accessToken, activeOrganizationId } = useAuthStore.getState();
        if (!accessToken) throw new Error("Authentication required");
        setPrompt("");
        setStreamingReply("");
        let resolvedConvId = activeConvId;
        await nexoraApi.streamIntelligence(
          {
            prompt: submittedPrompt,
            conversation_id: activeConvId,
            agent_slug: selectedAgent || null,
          },
          accessToken,
          activeOrganizationId,
          {
            onMeta: (cid) => {
              resolvedConvId = cid;
              if (cid !== activeConvId) {
                setSearchParams({ conversation: cid });
              }
            },
            onToken: (chunk) => setStreamingReply((prev) => prev + chunk),
            onDone: () => setStreamingReply(""),
          }
        );
        if (resolvedConvId && resolvedConvId !== activeConvId) {
          setSearchParams({ conversation: resolvedConvId });
        }
        await Promise.all([
          refetchMessages(),
          queryClient.invalidateQueries({ queryKey: ["conversations"] }),
        ]);
        return;
      }

      const res = await nexoraApi.executeIntelligence({
        prompt: submittedPrompt,
        conversation_id: activeConvId,
        agent_slug: selectedAgent || null,
        workflow_mode: workflowMode,
        require_approval: requireApproval,
        attached_document_ids: attachedDocIds,
      });
      setPrompt("");
      setAttachedDocIds([]);
      setLastPipelineMeta({
        stage: res.workflow_stage,
        agents: res.agents_invoked,
        notes: res.verification_notes,
        providerConfigured: res.provider_configured,
      });
      if (res.conversation_id !== activeConvId) {
        setSearchParams({ conversation: res.conversation_id });
      }
      await Promise.all([
        refetchMessages(),
        queryClient.invalidateQueries({ queryKey: ["conversations"] }),
        queryClient.invalidateQueries({ queryKey: ["tasks"] }),
      ]);
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } }; message?: string })?.response
          ?.data?.detail ||
        (err as { message?: string })?.message ||
        "Failed to execute intelligence request.";
      setError(msg);
    } finally {
      setStreamingReply("");
      setSending(false);
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-4">
      {/* Conversation History Sidebar */}
      <GlassCard className="lg:col-span-1 flex flex-col max-h-[calc(100vh-8rem)]">
        <div className="flex items-center justify-between mb-3">
          <h2 className="font-display text-sm font-semibold text-white">Conversations</h2>
          <button
            type="button"
            onClick={handleNewConversation}
            className="rounded-lg bg-blue-600/20 border border-blue-500/40 p-1.5 text-cyan-300 hover:bg-blue-600/30"
            aria-label="New conversation"
          >
            <Plus className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 space-y-1.5 overflow-y-auto">
          {convLoading ? (
            <LoadingSkeleton rows={4} />
          ) : conversations.length === 0 ? (
            <p className="py-6 text-center text-xs text-slate-500">
              Send a message to begin your first session.
            </p>
          ) : (
            conversations.map((c) => (
              <div
                key={c.id}
                className={cn(
                  "group flex items-center justify-between rounded-xl border px-3 py-2 text-xs transition-colors",
                  c.id === activeConvId
                    ? "border-blue-500/50 bg-blue-600/15 text-white"
                    : "border-slate-800/70 bg-midnight-950/60 text-slate-400 hover:text-slate-200"
                )}
              >
                <button
                  type="button"
                  onClick={() => setSearchParams({ conversation: c.id })}
                  className="min-w-0 flex-1 text-left"
                >
                  <p className="truncate font-medium">{c.title}</p>
                  <p className="text-[10px] text-slate-500">{c.message_count} msgs</p>
                </button>
                <button
                  type="button"
                  onClick={() => handleDeleteConversation(c.id)}
                  className="opacity-0 group-hover:opacity-100 p-1 text-slate-500 hover:text-rose-400"
                  aria-label="Delete conversation"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))
          )}
        </div>
      </GlassCard>

      {/* Chat Workspace */}
      <GlassCard className="lg:col-span-3 flex flex-col min-h-[70vh] max-h-[calc(100vh-8rem)]">
        {/* Controls Header */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 pb-3">
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={selectedAgent}
              onChange={(e) => setSelectedAgent(e.target.value)}
              className="nexora-input w-auto py-1.5 text-xs"
              aria-label="Select AI Agent"
            >
              <option value="">Auto-Orchestrate (LangGraph)</option>
              {agents.map((a) => (
                <option key={a.slug} value={a.slug}>
                  {a.name}
                </option>
              ))}
            </select>

            <select
              value={workflowMode}
              onChange={(e) => setWorkflowMode(e.target.value)}
              className="nexora-input w-auto py-1.5 text-xs"
              aria-label="Workflow Mode"
            >
              <option value="auto">Auto Routing</option>
              <option value="sequential">Sequential Pipeline</option>
              <option value="parallel">Parallel Agents</option>
              <option value="single">Single Agent</option>
            </select>

            <label className="inline-flex items-center gap-1.5 rounded-xl border border-slate-800 bg-midnight-950/70 px-3 py-1.5 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={requireApproval}
                onChange={(e) => setRequireApproval(e.target.checked)}
                className="rounded border-slate-700"
              />
              Approval Gate
            </label>

            <label className="inline-flex items-center gap-1.5 rounded-xl border border-slate-800 bg-midnight-950/70 px-3 py-1.5 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={useStreaming}
                onChange={(e) => setUseStreaming(e.target.checked)}
                className="rounded border-slate-700"
              />
              Live Stream
            </label>
          </div>

          <label className="nexora-btn-secondary cursor-pointer py-1.5 px-3 text-xs">
            <FileUp className="h-3.5 w-3.5 text-cyan-400" />
            Attach Doc
            <input type="file" className="hidden" onChange={handleFileUpload} />
          </label>
        </div>

        {error && (
          <div className="mt-3">
            <ErrorBanner message={error} />
          </div>
        )}

        {lastPipelineMeta && (
          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-midnight-950/70 px-3.5 py-2 text-xs">
            <span className="font-mono text-cyan-300">
              Stage: {lastPipelineMeta.stage} • Agents: {lastPipelineMeta.agents.join(", ")}
            </span>
            <span className="text-slate-400">{lastPipelineMeta.notes[0]}</span>
          </div>
        )}

        {/* Messages Feed */}
        <div className="flex-1 space-y-4 overflow-y-auto py-4">
          {messages.length === 0 ? (
            <EmptyState
              title="NEXORA Intelligence Workspace Ready"
              description="Ask NEXORA to analyze, plan, code, research, or coordinate specialized agents using your grounded workspace context."
            />
          ) : (
            messages.map((m) => (
              <div
                key={m.id}
                className={cn(
                  "rounded-2xl border p-4 text-sm",
                  m.role === "user"
                    ? "ml-auto max-w-2xl border-blue-500/30 bg-blue-950/30 text-slate-100"
                    : "mr-auto max-w-3xl border-slate-800 bg-midnight-950/80 text-slate-200"
                )}
              >
                <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="inline-flex items-center gap-1.5 font-mono text-cyan-300">
                    <Bot className="h-3.5 w-3.5" />
                    {m.role === "user" ? "You" : m.agent_slug || "NEXORA Orchestrator"}
                    {m.provider && ` • ${m.provider}/${m.model}`}
                  </span>
                  {m.role === "assistant" && (
                    <span className="inline-flex items-center gap-1.5">
                      <ShieldCheck className="h-3.5 w-3.5 text-slate-400" />
                      <StatusBadge status={m.verification_status} />
                    </span>
                  )}
                </div>
                <div className="whitespace-pre-wrap leading-relaxed">{m.content}</div>
              </div>
            ))
          )}
          {streamingReply && (
            <div className="mr-auto max-w-3xl rounded-2xl border border-cyan-500/40 bg-midnight-950/80 p-4 text-sm text-slate-200">
              <div className="mb-1.5 font-mono text-xs text-cyan-300">
                Streaming Response...
              </div>
              <div className="whitespace-pre-wrap leading-relaxed">{streamingReply}</div>
            </div>
          )}
        </div>

        {/* Input Form */}
        <form onSubmit={handleSubmit} className="mt-2 flex gap-3 border-t border-slate-800/80 pt-3">
          <input
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder={
              attachedDocIds.length > 0
                ? `Message NEXORA (${attachedDocIds.length} doc attached)...`
                : "Instruct NEXORA Intelligence Engine..."
            }
            className="nexora-input flex-1"
          />
          <button
            type="submit"
            disabled={sending || !prompt.trim()}
            className="nexora-btn-primary px-5"
          >
            <Send className="h-4 w-4" />
            {sending ? "Running..." : "Send"}
          </button>
        </form>
      </GlassCard>
    </div>
  );
}
