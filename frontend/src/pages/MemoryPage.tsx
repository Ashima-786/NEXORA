import { useState, type ChangeEvent, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Brain, FileText, Network, Pencil, Plus, Search, Trash2, Upload, X } from "lucide-react";
import { nexoraApi } from "@/services/api/nexora";
import {
  EmptyState,
  GlassCard,
  LoadingSkeleton,
  StatusBadge,
} from "@/components/common/UIPrimitives";
import type { MemoryGraph, MemoryItem } from "@/types";

function KnowledgeGraphView({ graph }: { graph: MemoryGraph }) {
  if (graph.nodes.length === 0) {
    return (
      <div className="flex h-64 items-center justify-center rounded-2xl border border-dashed border-slate-800 text-xs text-slate-500">
        Add memories to visualize semantic knowledge relationships.
      </div>
    );
  }

  const width = 640;
  const height = 280;
  const cx = width / 2;
  const cy = height / 2;
  const positions = new Map<string, { x: number; y: number }>();

  graph.nodes.forEach((node, idx) => {
    const angle = (idx / Math.max(1, graph.nodes.length)) * Math.PI * 2;
    const radius = 85 + (idx % 2) * 35;
    positions.set(node.id, {
      x: cx + Math.cos(angle) * radius * 1.4,
      y: cy + Math.sin(angle) * radius * 0.85,
    });
  });

  return (
    <div className="overflow-x-auto rounded-2xl border border-slate-800 bg-midnight-950/80 p-3">
      <svg viewBox={`0 0 ${width} ${height}`} className="h-64 w-full">
        {graph.edges.map((edge, idx) => {
          const a = positions.get(edge.source);
          const b = positions.get(edge.target);
          if (!a || !b) return null;
          return (
            <line
              key={idx}
              x1={a.x}
              y1={a.y}
              x2={b.x}
              y2={b.y}
              stroke="#3b82f6"
              strokeOpacity={0.35}
              strokeWidth={Math.max(1, edge.weight * 2.5)}
            />
          );
        })}
        {graph.nodes.map((node) => {
          const pos = positions.get(node.id);
          if (!pos) return null;
          const color =
            node.scope === "project"
              ? "#22d3ee"
              : node.scope === "conversation"
              ? "#a78bfa"
              : "#3b82f6";
          return (
            <g key={node.id}>
              <circle cx={pos.x} cy={pos.y} r={8 + node.importance * 0.6} fill={color} fillOpacity={0.85} />
              <text
                x={pos.x}
                y={pos.y + 20}
                textAnchor="middle"
                fill="#cbd5e1"
                fontSize="10"
              >
                {node.label.slice(0, 20)}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export default function MemoryPage() {
  const queryClient = useQueryClient();
  const [scopeFilter, setScopeFilter] = useState<string>("");
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<MemoryItem[] | null>(null);
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [scope, setScope] = useState<"personal" | "project" | "conversation" | "document">("personal");
  const [permissions, setPermissions] = useState<"private" | "organization" | "restricted">("private");
  const [tags, setTags] = useState("");
  const [editingMemory, setEditingMemory] = useState<MemoryItem | null>(null);
  const [docSearchQuery, setDocSearchQuery] = useState("");
  const [docHits, setDocHits] = useState<
    Array<{
      document_id: string;
      document_title: string;
      chunk_index: number;
      chunk_text: string;
      similarity: number;
    }>
  >([]);

  const { data: memories = [], isLoading } = useQuery({
    queryKey: ["memories", scopeFilter],
    queryFn: () => nexoraApi.listMemories(scopeFilter || undefined),
  });

  const { data: graph } = useQuery({
    queryKey: ["memory-graph"],
    queryFn: () => nexoraApi.getMemoryGraph(),
  });

  const { data: documents = [] } = useQuery({
    queryKey: ["knowledge"],
    queryFn: () => nexoraApi.listDocuments(),
  });

  async function handleCreateMemory(e: FormEvent) {
    e.preventDefault();
    if (!title.trim() || !content.trim()) return;
    await nexoraApi.createMemory({
      title,
      content,
      scope,
      permissions,
      tags: tags
        .split(",")
        .map((t) => t.trim())
        .filter(Boolean),
    });
    setTitle("");
    setContent("");
    setTags("");
    setSearchResults(null);
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["memories"] }),
      queryClient.invalidateQueries({ queryKey: ["memory-graph"] }),
    ]);
  }

  async function handleSemanticSearch(e: FormEvent) {
    e.preventDefault();
    if (!searchQuery.trim()) {
      setSearchResults(null);
      return;
    }
    const hits = await nexoraApi.searchMemories(searchQuery, scopeFilter || undefined);
    setSearchResults(hits);
  }

  async function handleDocUpload(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    await nexoraApi.uploadDocument(file);
    queryClient.invalidateQueries({ queryKey: ["knowledge"] });
  }

  const displayedMemories = searchResults ?? memories;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">
            Digital Memory Universe
          </h1>
          <p className="text-sm text-slate-400">
            Persistent pgvector semantic memory, uploaded documents, and interactive knowledge relationships.
          </p>
        </div>

        <label className="nexora-btn-secondary cursor-pointer text-xs">
          <Upload className="h-4 w-4 text-cyan-400" />
          Upload Knowledge Document
          <input type="file" className="hidden" onChange={handleDocUpload} />
        </label>
      </div>

      {/* Knowledge Graph */}
      <GlassCard>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="font-display text-base font-semibold text-white flex items-center gap-2">
            <Network className="h-4 w-4 text-cyan-400" />
            Interactive Knowledge Graph
          </h2>
          <span className="text-xs text-slate-400">
            {graph?.nodes.length || 0} nodes • {graph?.edges.length || 0} semantic links
          </span>
        </div>
        {graph && <KnowledgeGraphView graph={graph} />}
      </GlassCard>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Create Memory */}
        <GlassCard className="lg:col-span-1">
          <h2 className="font-display text-base font-semibold text-white flex items-center gap-2">
            <Plus className="h-4 w-4 text-cyan-400" />
            Store New Memory
          </h2>
          <form onSubmit={handleCreateMemory} className="mt-4 space-y-3">
            <input
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Memory title..."
              className="nexora-input"
            />
            <textarea
              required
              rows={4}
              value={content}
              onChange={(e) => setContent(e.target.value)}
              placeholder="Knowledge, preference, decision, or architectural fact..."
              className="nexora-input"
            />
            <div className="grid grid-cols-2 gap-2">
              <select
                value={scope}
                onChange={(e) => setScope(e.target.value as typeof scope)}
                className="nexora-input text-xs"
              >
                <option value="personal">Personal</option>
                <option value="project">Project</option>
                <option value="conversation">Conversation</option>
                <option value="document">Document</option>
              </select>
              <select
                value={permissions}
                onChange={(e) => setPermissions(e.target.value as typeof permissions)}
                className="nexora-input text-xs"
              >
                <option value="private">Private</option>
                <option value="organization">Organization</option>
                <option value="restricted">Restricted</option>
              </select>
            </div>
            <input
              value={tags}
              onChange={(e) => setTags(e.target.value)}
              placeholder="Tags (comma-separated)"
              className="nexora-input text-xs"
            />
            <button type="submit" className="nexora-btn-primary w-full">
              <Brain className="h-4 w-4" />
              Index Memory
            </button>
          </form>
        </GlassCard>

        {/* Semantic Search + Memory List */}
        <GlassCard className="lg:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <form onSubmit={handleSemanticSearch} className="flex flex-1 gap-2 min-w-[240px]">
              <div className="relative flex-1">
                <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-500" />
                <input
                  value={searchQuery}
                  onChange={(e) => {
                    setSearchQuery(e.target.value);
                    if (!e.target.value) setSearchResults(null);
                  }}
                  placeholder="Semantic vector search..."
                  className="nexora-input pl-9"
                />
              </div>
              <button type="submit" className="nexora-btn-secondary text-xs">
                Search
              </button>
            </form>
            <select
              value={scopeFilter}
              onChange={(e) => setScopeFilter(e.target.value)}
              className="nexora-input w-auto text-xs"
            >
              <option value="">All Scopes</option>
              <option value="personal">Personal</option>
              <option value="project">Project</option>
              <option value="conversation">Conversation</option>
              <option value="document">Document</option>
            </select>
          </div>

          {isLoading ? (
            <LoadingSkeleton rows={4} />
          ) : displayedMemories.length === 0 ? (
            <EmptyState
              title="No Memories Found"
              description="Store personal, project, or document memories to ground NEXORA agents."
            />
          ) : (
            <div className="space-y-3 max-h-[420px] overflow-y-auto">
              {displayedMemories.map((m) => (
                <div
                  key={m.id}
                  className="rounded-xl border border-slate-800 bg-midnight-950/70 p-3.5 text-xs"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="font-semibold text-sm text-white">{m.title}</h3>
                      <p className="text-[11px] text-cyan-400">
                        {m.scope} • {m.permissions}
                        {typeof m.similarity === "number" &&
                          ` • similarity ${(m.similarity * 100).toFixed(0)}%`}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => setEditingMemory(m)}
                        className="text-slate-500 hover:text-cyan-300"
                        aria-label="Edit memory"
                      >
                        <Pencil className="h-4 w-4" />
                      </button>
                      <button
                        type="button"
                        onClick={async () => {
                          await nexoraApi.deleteMemory(m.id);
                          queryClient.invalidateQueries({ queryKey: ["memories"] });
                          queryClient.invalidateQueries({ queryKey: ["memory-graph"] });
                        }}
                        className="text-slate-500 hover:text-rose-400"
                        aria-label="Delete memory"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                  <p className="mt-2 text-slate-300 leading-relaxed">{m.content}</p>
                </div>
              ))}
            </div>
          )}
        </GlassCard>
      </div>

      {/* Knowledge Documents + Semantic Chunk Search */}
      <GlassCard>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="font-display text-base font-semibold text-white flex items-center gap-2">
            <FileText className="h-4 w-4 text-violet-400" />
            Indexed Knowledge Documents ({documents.length})
          </h2>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              if (!docSearchQuery.trim()) {
                setDocHits([]);
                return;
              }
              const hits = await nexoraApi.searchDocuments(docSearchQuery.trim());
              setDocHits(hits);
            }}
            className="flex gap-2"
          >
            <input
              value={docSearchQuery}
              onChange={(e) => {
                setDocSearchQuery(e.target.value);
                if (!e.target.value) setDocHits([]);
              }}
              placeholder="Search document chunks..."
              className="nexora-input w-56 py-1.5 text-xs"
            />
            <button type="submit" className="nexora-btn-secondary py-1.5 px-3 text-xs">
              Find
            </button>
          </form>
        </div>

        {docHits.length > 0 && (
          <div className="mb-4 space-y-2 rounded-xl border border-cyan-500/30 bg-cyan-950/15 p-3 text-xs">
            <p className="font-mono text-cyan-300">MATCHING DOCUMENT CHUNKS</p>
            {docHits.map((h, i) => (
              <div key={i} className="rounded-lg border border-slate-800 bg-midnight-950/70 p-2.5">
                <div className="flex justify-between font-semibold text-slate-200">
                  <span>
                    {h.document_title} (chunk {h.chunk_index + 1})
                  </span>
                  <span className="font-mono text-cyan-300">
                    {(h.similarity * 100).toFixed(0)}%
                  </span>
                </div>
                <p className="mt-1 text-slate-400">{h.chunk_text}</p>
              </div>
            ))}
          </div>
        )}

        <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
          {documents.map((doc) => (
            <div
              key={doc.id}
              className="rounded-xl border border-slate-800 bg-midnight-950/70 p-3.5 text-xs"
            >
              <div className="flex items-start justify-between gap-2">
                <p className="font-semibold text-slate-100 truncate">{doc.title}</p>
                <StatusBadge status={doc.status} />
              </div>
              <p className="mt-1 text-slate-400">{doc.chunk_count} vector chunks • {doc.permissions}</p>
              <p className="mt-2 line-clamp-2 text-slate-300">{doc.summary}</p>
              <button
                type="button"
                onClick={async () => {
                  await nexoraApi.deleteDocument(doc.id);
                  queryClient.invalidateQueries({ queryKey: ["knowledge"] });
                }}
                className="mt-2 text-[11px] text-rose-400 hover:underline"
              >
                Remove Document
              </button>
            </div>
          ))}
        </div>
      </GlassCard>

      {editingMemory && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
          <div className="nexora-glass w-full max-w-md rounded-2xl p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-display text-lg font-bold text-white">Edit Memory</h3>
              <button
                type="button"
                onClick={() => setEditingMemory(null)}
                className="text-slate-400 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                await nexoraApi.updateMemory(editingMemory.id, {
                  title: editingMemory.title,
                  content: editingMemory.content,
                  permissions: editingMemory.permissions,
                  scope: editingMemory.scope,
                });
                setEditingMemory(null);
                await Promise.all([
                  queryClient.invalidateQueries({ queryKey: ["memories"] }),
                  queryClient.invalidateQueries({ queryKey: ["memory-graph"] }),
                ]);
              }}
              className="space-y-3"
            >
              <input
                value={editingMemory.title}
                onChange={(e) =>
                  setEditingMemory({ ...editingMemory, title: e.target.value })
                }
                className="nexora-input"
              />
              <textarea
                rows={4}
                value={editingMemory.content}
                onChange={(e) =>
                  setEditingMemory({ ...editingMemory, content: e.target.value })
                }
                className="nexora-input"
              />
              <select
                value={editingMemory.permissions}
                onChange={(e) =>
                  setEditingMemory({
                    ...editingMemory,
                    permissions: e.target.value as MemoryItem["permissions"],
                  })
                }
                className="nexora-input text-xs"
              >
                <option value="private">Private</option>
                <option value="organization">Organization</option>
                <option value="restricted">Restricted</option>
              </select>
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setEditingMemory(null)}
                  className="nexora-btn-secondary"
                >
                  Cancel
                </button>
                <button type="submit" className="nexora-btn-primary">
                  Save Changes
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
