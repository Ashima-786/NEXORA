import { useQuery, useQueryClient } from "@tanstack/react-query";
import { KeyRound, ShieldAlert, ShieldCheck, Trash2 } from "lucide-react";
import { nexoraApi } from "@/services/api/nexora";
import {
  ErrorBanner,
  GlassCard,
  LoadingSkeleton,
  StatusBadge,
} from "@/components/common/UIPrimitives";

export default function SecurityPage() {
  const queryClient = useQueryClient();
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["security-overview"],
    queryFn: () => nexoraApi.getSecurityOverview(),
  });

  if (isLoading) return <LoadingSkeleton rows={5} />;
  if (error || !data) {
    return (
      <ErrorBanner
        message="Unable to load Security Center."
        onRetry={() => refetch()}
      />
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">Security Center</h1>
        <p className="text-sm text-slate-400">
          Active sessions, role-based permissions, masked provider credentials, and immutable audit logs.
        </p>
      </div>

      {/* Role & Verification Summary */}
      <div className="grid gap-4 sm:grid-cols-3">
        <GlassCard>
          <p className="text-xs text-slate-400">Organization Role</p>
          <p className="mt-1 font-display text-lg font-bold text-white uppercase">
            {data.user_role.replace("_", " ")}
          </p>
        </GlassCard>
        <GlassCard>
          <p className="text-xs text-slate-400">Email Verification</p>
          <div className="mt-2">
            <StatusBadge status={data.email_verified ? "verified" : "unconfigured"} />
          </div>
        </GlassCard>
        <GlassCard>
          <p className="text-xs text-slate-400">Active Sessions</p>
          <p className="mt-1 font-display text-lg font-bold text-cyan-300">
            {data.active_sessions.length}
          </p>
        </GlassCard>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Active Sessions */}
        <GlassCard>
          <h2 className="font-display text-base font-semibold text-white mb-3 flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-cyan-400" />
            Active Authenticated Sessions
          </h2>
          <div className="space-y-2.5">
            {data.active_sessions.map((s) => (
              <div
                key={s.id}
                className="flex items-center justify-between gap-2 rounded-xl border border-slate-800 bg-midnight-950/70 p-3 text-xs"
              >
                <div className="min-w-0">
                  <p className="truncate font-medium text-slate-200">
                    {s.user_agent || "Authenticated Client"}{" "}
                    {s.is_current && (
                      <span className="ml-1 text-cyan-400">(Current)</span>
                    )}
                  </p>
                  <p className="text-slate-500">IP: {s.ip_address || "local"}</p>
                </div>
                {!s.is_current && (
                  <button
                    type="button"
                    onClick={async () => {
                      await nexoraApi.revokeSession(s.session_id);
                      queryClient.invalidateQueries({ queryKey: ["security-overview"] });
                    }}
                    className="inline-flex items-center gap-1 rounded-lg border border-rose-500/30 px-2.5 py-1 text-rose-300 hover:bg-rose-950/40"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Revoke
                  </button>
                )}
              </div>
            ))}
          </div>
        </GlassCard>

        {/* Connected Providers (Masked Only) */}
        <GlassCard>
          <h2 className="font-display text-base font-semibold text-white mb-3 flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-violet-400" />
            AI Provider Credentials (Encrypted at Rest)
          </h2>
          <div className="space-y-2.5">
            {data.providers.map((p) => (
              <div
                key={p.provider_name}
                className="flex items-center justify-between rounded-xl border border-slate-800 bg-midnight-950/70 p-3 text-xs"
              >
                <div>
                  <p className="font-semibold text-slate-200">{p.display_name}</p>
                  <p className="font-mono text-slate-400">
                    Key: {p.masked_key || "Not set"} • Model: {p.default_model}
                  </p>
                </div>
                <StatusBadge status={p.health_status} />
              </div>
            ))}
          </div>
        </GlassCard>
      </div>

      {/* Audit Logs */}
      <GlassCard>
        <h2 className="font-display text-base font-semibold text-white mb-3 flex items-center gap-2">
          <ShieldAlert className="h-4 w-4 text-cyan-400" />
          Organization Audit Log & Login History
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 text-slate-400">
              <tr>
                <th className="py-2 pr-4">Action</th>
                <th className="py-2 pr-4">Resource</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2 pr-4">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {data.audit_logs.map((log) => (
                <tr key={log.id} className="text-slate-300">
                  <td className="py-2.5 pr-4 font-mono text-cyan-300">{log.action}</td>
                  <td className="py-2.5 pr-4">{log.resource_type}</td>
                  <td className="py-2.5 pr-4">
                    <StatusBadge status={log.status === "success" ? "verified" : "failed"} />
                  </td>
                  <td className="py-2.5 pr-4 text-slate-400">
                    {new Date(log.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </GlassCard>
    </div>
  );
}
