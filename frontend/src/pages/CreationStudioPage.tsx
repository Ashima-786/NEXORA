import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Code2, Download, FileCode, Sparkles, Trash2 } from "lucide-react";
import { apiClient } from "@/services/api/client";
import { nexoraApi } from "@/services/api/nexora";
import {
  EmptyState,
  ErrorBanner,
  GlassCard,
  LoadingSkeleton,
  StatusBadge,
} from "@/components/common/UIPrimitives";
import type { CreationArtifact } from "@/types";

export default function CreationStudioPage() {
  const queryClient = useQueryClient();
  const [creationType, setCreationType] = useState("architecture");
  const [title, setTitle] = useState("");
  const [techStack, setTechStack] = useState("");
  const [prompt, setPrompt] = useState("");
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [selectedFileIndex, setSelectedFileIndex] = useState(0);

  const { data: artifacts = [], isLoading } = useQuery({
    queryKey: ["creations"],
    queryFn: () => nexoraApi.listCreations(),
  });

  const activeArtifact: CreationArtifact | undefined =
    artifacts.find((a) => a.id === selectedId) || artifacts[0];

  async function handleGenerate(e: FormEvent) {
    e.preventDefault();
    if (!title.trim() || !prompt.trim()) return;
    setError(null);
    setGenerating(true);
    try {
      const created = await nexoraApi.createArtifact({
        creation_type: creationType,
        title,
        prompt,
        tech_stack: techStack || undefined,
      });
      setSelectedId(created.id);
      setSelectedFileIndex(0);
      setTitle("");
      setPrompt("");
      queryClient.invalidateQueries({ queryKey: ["creations"] });
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        "Creation failed. Ensure an AI provider is configured in Settings.";
      setError(msg);
    } finally {
      setGenerating(false);
    }
  }

  async function handleDownloadZip(artifact: CreationArtifact) {
    const resp = await apiClient.get(`/creation/${artifact.id}/download`, {
      responseType: "blob",
    });
    const url = URL.createObjectURL(new Blob([resp.data], { type: "application/zip" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = `nexora-${artifact.id.slice(0, 8)}.zip`;
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">Creation Studio</h1>
        <p className="text-sm text-slate-400">
          Generate downloadable code, architectures, documentation, workflows, and project plans.
        </p>
      </div>

      {error && <ErrorBanner message={error} />}

      <div className="grid gap-6 lg:grid-cols-3">
        <GlassCard className="lg:col-span-1">
          <h2 className="font-display text-base font-semibold text-white flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-cyan-400" />
            New Deliverable
          </h2>
          <form onSubmit={handleGenerate} className="mt-4 space-y-3">
            <select
              value={creationType}
              onChange={(e) => setCreationType(e.target.value)}
              className="nexora-input text-xs"
            >
              <option value="website">Website / Frontend</option>
              <option value="architecture">Application Architecture</option>
              <option value="code">Code Module</option>
              <option value="documentation">Documentation</option>
              <option value="report">Executive Report</option>
              <option value="workflow">Workflow Design</option>
              <option value="project_plan">Project Plan</option>
            </select>
            <input
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Deliverable title..."
              className="nexora-input"
            />
            <input
              value={techStack}
              onChange={(e) => setTechStack(e.target.value)}
              placeholder="Tech stack (e.g. FastAPI, React, Postgres)"
              className="nexora-input text-xs"
            />
            <textarea
              required
              rows={4}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Specify requirements, endpoints, modules, or output structure..."
              className="nexora-input"
            />
            <button type="submit" disabled={generating} className="nexora-btn-primary w-full">
              <Code2 className="h-4 w-4" />
              {generating ? "Generating Files..." : "Generate Artifact"}
            </button>
          </form>

          <div className="mt-5 border-t border-slate-800 pt-4 space-y-2">
            <p className="text-xs font-semibold text-slate-400">Generated Artifacts</p>
            {artifacts.map((a) => (
              <div
                key={a.id}
                className="flex items-center justify-between rounded-xl border border-slate-800 bg-midnight-950/60 px-3 py-2 text-xs"
              >
                <button
                  type="button"
                  onClick={() => {
                    setSelectedId(a.id);
                    setSelectedFileIndex(0);
                  }}
                  className="truncate text-left font-medium text-slate-200 hover:text-cyan-300"
                >
                  {a.title} ({a.file_count} files)
                </button>
                <button
                  type="button"
                  onClick={async () => {
                    await nexoraApi.deleteCreation(a.id);
                    queryClient.invalidateQueries({ queryKey: ["creations"] });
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
          ) : !activeArtifact ? (
            <EmptyState
              title="Creation Workspace Ready"
              description="Configure an AI provider in Settings and describe your deliverable to generate multi-file downloadable packages."
              action={
                <Link to="/settings" className="nexora-btn-secondary text-xs">
                  Configure AI Provider
                </Link>
              }
            />
          ) : (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="font-display text-lg font-bold text-white">
                    {activeArtifact.title}
                  </h2>
                  <p className="text-xs text-slate-400">
                    {activeArtifact.summary} • Deployment:{" "}
                    <span className="font-mono text-amber-300">
                      {activeArtifact.deployment_status}
                    </span>
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={activeArtifact.deployment_status} />
                  <button
                    type="button"
                    onClick={() => handleDownloadZip(activeArtifact)}
                    className="nexora-btn-secondary py-1.5 px-3 text-xs"
                  >
                    <Download className="h-3.5 w-3.5 text-cyan-400" />
                    Download ZIP
                  </button>
                </div>
              </div>

              <div className="flex flex-wrap gap-2">
                {activeArtifact.files.map((f, idx) => (
                  <button
                    key={f.path}
                    type="button"
                    onClick={() => setSelectedFileIndex(idx)}
                    className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-mono ${
                      idx === selectedFileIndex
                        ? "border-cyan-500/50 bg-cyan-500/15 text-cyan-200"
                        : "border-slate-800 bg-midnight-950 text-slate-400"
                    }`}
                  >
                    <FileCode className="h-3.5 w-3.5" />
                    {f.path}
                  </button>
                ))}
              </div>

              {activeArtifact.files[selectedFileIndex] && (
                <pre className="max-h-[460px] overflow-auto rounded-2xl border border-slate-800 bg-midnight-950 p-4 font-mono text-xs text-slate-200">
                  {activeArtifact.files[selectedFileIndex].content}
                </pre>
              )}
            </div>
          )}
        </GlassCard>
      </div>
    </div>
  );
}
