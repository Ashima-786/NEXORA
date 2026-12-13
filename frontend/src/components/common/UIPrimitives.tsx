import type { ReactNode } from "react";
import { AlertTriangle, Inbox } from "lucide-react";
import { cn } from "@/utils/cn";

export function GlassCard({
  children,
  className,
  hover = false,
}: {
  children: ReactNode;
  className?: string;
  hover?: boolean;
}) {
  return (
    <div
      className={cn(
        hover ? "nexora-glass-hover" : "nexora-glass",
        "rounded-2xl p-5",
        className
      )}
    >
      {children}
    </div>
  );
}

const TONE_MAP: Record<string, string> = {
  completed: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  verified: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  healthy: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  configured: "bg-cyan-500/15 text-cyan-300 border-cyan-500/30",
  running: "bg-blue-500/15 text-blue-300 border-blue-500/30",
  partial: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  awaiting_approval: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  pending_confirmation: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  provider_unconfigured: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  unconfigured: "bg-slate-700/40 text-slate-300 border-slate-600/40",
  idle: "bg-slate-700/40 text-slate-300 border-slate-600/40",
  failed: "bg-rose-500/15 text-rose-300 border-rose-500/30",
  error: "bg-rose-500/15 text-rose-300 border-rose-500/30",
  cancelled: "bg-slate-700/40 text-slate-400 border-slate-700",
};

export function StatusBadge({ status }: { status: string }) {
  const key = status.toLowerCase();
  const style =
    TONE_MAP[key] || "bg-indigo-500/15 text-indigo-300 border-indigo-500/30";
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize",
        style
      )}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {status.replace(/_/g, " ")}
    </span>
  );
}

export function LoadingSkeleton({ rows = 3 }: { rows?: number }) {
  return (
    <div className="space-y-3" aria-busy="true" aria-label="Loading">
      {Array.from({ length: rows }).map((_, i) => (
        <div
          key={i}
          className="h-16 animate-pulse rounded-2xl bg-midnight-800/70 border border-slate-800/60"
        />
      ))}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="nexora-glass flex flex-col items-center justify-center rounded-2xl p-10 text-center">
      <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-500/10 border border-blue-500/20 text-blue-400">
        <Inbox className="h-6 w-6" />
      </div>
      <h3 className="font-display text-base font-semibold text-slate-100">{title}</h3>
      <p className="mt-1 max-w-md text-sm text-slate-400">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ErrorBanner({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div
      role="alert"
      className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-rose-500/30 bg-rose-950/30 px-4 py-3 text-sm text-rose-200"
    >
      <div className="flex items-center gap-2.5">
        <AlertTriangle className="h-4 w-4 shrink-0 text-rose-400" />
        <span>{message}</span>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="rounded-lg bg-rose-500/20 px-3 py-1 text-xs font-medium text-rose-200 hover:bg-rose-500/30"
        >
          Retry
        </button>
      )}
    </div>
  );
}
