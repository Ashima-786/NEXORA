import { useEffect, useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Activity, Building2, CheckCircle2, CreditCard, KeyRound, Lock, Save, User, Users } from "lucide-react";
import { nexoraApi } from "@/services/api/nexora";
import { useAuthStore } from "@/store/authStore";
import {
  GlassCard,
  LoadingSkeleton,
  StatusBadge,
} from "@/components/common/UIPrimitives";

export default function SettingsPage() {
  const queryClient = useQueryClient();
  const updateUserSummary = useAuthStore((s) => s.updateUserSummary);

  const { data: me, isLoading } = useQuery({
    queryKey: ["me"],
    queryFn: () => nexoraApi.getMe(),
  });

  const { data: providers = [], refetch: refetchProviders } = useQuery({
    queryKey: ["providers"],
    queryFn: () => nexoraApi.listProviders(),
  });

  const { data: subscription, refetch: refetchSub } = useQuery({
    queryKey: ["subscription"],
    queryFn: () => nexoraApi.getSubscription(),
  });

  const { data: organizations = [], refetch: refetchOrgs } = useQuery({
    queryKey: ["organizations"],
    queryFn: () => nexoraApi.listOrganizations(),
  });

  const { data: members = [], refetch: refetchMembers } = useQuery({
    queryKey: ["org-members"],
    queryFn: () => nexoraApi.listMembers(),
  });

  const [newOrgName, setNewOrgName] = useState("");
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState<"org_admin" | "org_member">("org_member");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");

  const [fullName, setFullName] = useState("");
  const [jobTitle, setJobTitle] = useState("");
  const [memoryEnabled, setMemoryEnabled] = useState(true);
  const [themePref, setThemePref] = useState("midnight-obsidian");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const [providerName, setProviderName] = useState<"gemini" | "openai" | "ollama">("gemini");
  const [apiKey, setApiKey] = useState("");
  const [baseUrl, setBaseUrl] = useState("");
  const [defaultModel, setDefaultModel] = useState("");
  const [isDefault, setIsDefault] = useState(true);
  const [verifyToken, setVerifyToken] = useState(
    () => sessionStorage.getItem("nexora_verify_token") || ""
  );

  useEffect(() => {
    if (me) {
      setFullName(me.full_name);
      setJobTitle(me.profile?.job_title || "");
      setMemoryEnabled(me.profile?.memory_enabled ?? true);
      setThemePref(me.profile?.theme_preference || "midnight-obsidian");
    }
  }, [me]);

  async function handleSaveProfile(e: FormEvent) {
    e.preventDefault();
    const updated = await nexoraApi.updateMe({
      full_name: fullName,
      job_title: jobTitle,
      memory_enabled: memoryEnabled,
      theme_preference: themePref,
    });
    updateUserSummary({ full_name: updated.full_name });
    setStatusMsg("Profile and preferences saved.");
    queryClient.invalidateQueries({ queryKey: ["me"] });
  }

  async function handleSaveProvider(e: FormEvent) {
    e.preventDefault();
    await nexoraApi.upsertProvider({
      provider_name: providerName,
      api_key: apiKey || undefined,
      base_url: baseUrl || undefined,
      default_model: defaultModel || undefined,
      is_enabled: true,
      is_default: isDefault,
    });
    setApiKey("");
    setStatusMsg(`Saved ${providerName} configuration.`);
    await refetchProviders();
    queryClient.invalidateQueries({ queryKey: ["dashboard-overview"] });
  }

  async function handleHealthCheck(name: string) {
    const res = await nexoraApi.testProviderHealth(name);
    setStatusMsg(`${res.provider_name}: ${res.status} — ${res.detail}`);
    refetchProviders();
  }

  if (isLoading) return <LoadingSkeleton rows={5} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Settings</h1>
          <p className="text-sm text-slate-400">
            Configure profile, AI providers (Gemini, OpenAI, Ollama), memory controls, and subscription tier.
          </p>
        </div>
        {statusMsg && (
          <div className="inline-flex items-center gap-2 rounded-xl border border-cyan-500/30 bg-cyan-950/30 px-3.5 py-2 text-xs text-cyan-200">
            <CheckCircle2 className="h-4 w-4 text-cyan-400" />
            {statusMsg}
          </div>
        )}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Profile & Memory Preferences */}
        <GlassCard>
          <h2 className="font-display text-base font-semibold text-white flex items-center gap-2">
            <User className="h-4 w-4 text-cyan-400" />
            Profile & Preferences
          </h2>
          <form onSubmit={handleSaveProfile} className="mt-4 space-y-3">
            <div>
              <label className="mb-1 block text-xs text-slate-400">Full Name</label>
              <input
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="nexora-input"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs text-slate-400">Role / Job Title</label>
              <input
                value={jobTitle}
                onChange={(e) => setJobTitle(e.target.value)}
                placeholder="Principal Architect"
                className="nexora-input"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs text-slate-400">Theme Preference</label>
              <select
                value={themePref}
                onChange={(e) => setThemePref(e.target.value)}
                className="nexora-input text-xs"
              >
                <option value="midnight-obsidian">Midnight Obsidian (Default)</option>
                <option value="deep-cobalt">Deep Cobalt</option>
              </select>
            </div>
            <label className="flex items-center gap-2 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={memoryEnabled}
                onChange={(e) => setMemoryEnabled(e.target.checked)}
              />
              Enable persistent conversational & project memory indexing
            </label>
            <button type="submit" className="nexora-btn-primary">
              <Save className="h-4 w-4" />
              Save Profile
            </button>
          </form>

          {me && !me.is_verified && (
            <div className="mt-5 border-t border-slate-800 pt-4 space-y-2">
              <p className="text-xs font-medium text-amber-300">
                Verify Email Address
              </p>
              <div className="flex gap-2">
                <input
                  value={verifyToken}
                  onChange={(e) => setVerifyToken(e.target.value)}
                  placeholder="Paste verification token..."
                  className="nexora-input text-xs font-mono"
                />
                <button
                  type="button"
                  onClick={async () => {
                    await nexoraApi.verifyEmail(verifyToken);
                    sessionStorage.removeItem("nexora_verify_token");
                    setStatusMsg("Email verified!");
                    queryClient.invalidateQueries({ queryKey: ["me"] });
                  }}
                  className="nexora-btn-secondary text-xs"
                >
                  Verify
                </button>
              </div>
            </div>
          )}
        </GlassCard>

        {/* AI Provider Management */}
        <GlassCard>
          <h2 className="font-display text-base font-semibold text-white flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-violet-400" />
            AI Provider Configuration
          </h2>
          <form onSubmit={handleSaveProvider} className="mt-4 space-y-3">
            <select
              value={providerName}
              onChange={(e) =>
                setProviderName(e.target.value as "gemini" | "openai" | "ollama")
              }
              className="nexora-input text-xs"
            >
              <option value="gemini">Google Gemini</option>
              <option value="openai">OpenAI</option>
              <option value="ollama">Ollama (Local Models)</option>
            </select>

            {providerName !== "ollama" ? (
              <input
                type="password"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder={`Enter ${providerName.toUpperCase()} API key (stored encrypted)`}
                className="nexora-input"
              />
            ) : (
              <input
                value={baseUrl}
                onChange={(e) => setBaseUrl(e.target.value)}
                placeholder="Ollama Base URL (e.g. http://localhost:11434)"
                className="nexora-input"
              />
            )}

            <input
              value={defaultModel}
              onChange={(e) => setDefaultModel(e.target.value)}
              placeholder={
                providerName === "gemini"
                  ? "Model (default: gemini-2.5-flash)"
                  : providerName === "openai"
                  ? "Model (default: gpt-4o-mini)"
                  : "Model (default: llama3.2)"
              }
              className="nexora-input text-xs"
            />

            <label className="flex items-center gap-2 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={isDefault}
                onChange={(e) => setIsDefault(e.target.checked)}
              />
              Set as default workspace AI provider
            </label>

            <button type="submit" className="nexora-btn-primary">
              Save Provider Settings
            </button>
          </form>

          <div className="mt-5 space-y-2 border-t border-slate-800 pt-4">
            {providers.map((p) => (
              <div
                key={p.provider_name}
                className="flex items-center justify-between gap-2 rounded-xl border border-slate-800 bg-midnight-950/70 px-3 py-2 text-xs"
              >
                <div>
                  <span className="font-semibold text-white">{p.display_name}</span>
                  <span className="ml-2 font-mono text-slate-400">
                    {p.masked_key || p.base_url || "unconfigured"}
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={p.health_status} />
                  <button
                    type="button"
                    onClick={() => handleHealthCheck(p.provider_name)}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-2 py-1 text-[11px] text-slate-300 hover:bg-midnight-800"
                  >
                    <Activity className="h-3 w-3 text-cyan-400" />
                    Test
                  </button>
                </div>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>

      {/* Subscription Management */}
      {subscription && (
        <GlassCard>
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 className="font-display text-base font-semibold text-white flex items-center gap-2">
                <CreditCard className="h-4 w-4 text-cyan-400" />
                Workspace Subscription Tier
              </h2>
              <p className="mt-1 text-xs text-slate-400">
                Current Tier: <span className="uppercase font-bold text-cyan-300">{subscription.plan_tier}</span> •{" "}
                {subscription.monthly_token_limit.toLocaleString()} tokens/mo •{" "}
                {subscription.monthly_agent_runs_limit.toLocaleString()} agent runs/mo
              </p>
            </div>
            <div className="flex gap-2">
              {(["core", "pro", "enterprise"] as const).map((tier) => (
                <button
                  key={tier}
                  type="button"
                  onClick={async () => {
                    await nexoraApi.updateSubscription(tier);
                    setStatusMsg(`Subscription updated to ${tier.toUpperCase()}.`);
                    refetchSub();
                  }}
                  className={
                    subscription.plan_tier === tier
                      ? "nexora-btn-primary py-1.5 px-3 text-xs uppercase"
                      : "nexora-btn-secondary py-1.5 px-3 text-xs uppercase"
                  }
                >
                  {tier}
                </button>
              ))}
            </div>
          </div>
        </GlassCard>
      )}

      {/* Account Security & Organizations */}
      <div className="grid gap-6 lg:grid-cols-2">
        <GlassCard>
          <h2 className="font-display text-base font-semibold text-white flex items-center gap-2">
            <Lock className="h-4 w-4 text-cyan-400" />
            Change Password
          </h2>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              try {
                await nexoraApi.changePassword({
                  current_password: currentPassword,
                  new_password: newPassword,
                });
                setCurrentPassword("");
                setNewPassword("");
                setStatusMsg("Password updated successfully.");
              } catch (err: unknown) {
                const msg =
                  (err as { response?: { data?: { detail?: string } } })?.response?.data
                    ?.detail || "Password change failed.";
                setStatusMsg(msg);
              }
            }}
            className="mt-4 space-y-3"
          >
            <input
              type="password"
              required
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              placeholder="Current password"
              className="nexora-input"
            />
            <input
              type="password"
              required
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              placeholder="New password (min 8 chars)"
              className="nexora-input"
            />
            <button type="submit" className="nexora-btn-secondary">
              Update Password
            </button>
          </form>
        </GlassCard>

        <GlassCard>
          <h2 className="font-display text-base font-semibold text-white flex items-center gap-2">
            <Building2 className="h-4 w-4 text-violet-400" />
            Organizations & Team Members ({organizations.length})
          </h2>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              if (!newOrgName.trim()) return;
              await nexoraApi.createOrganization({ name: newOrgName.trim() });
              setNewOrgName("");
              setStatusMsg("New workspace organization created.");
              await refetchOrgs();
              queryClient.invalidateQueries({ queryKey: ["organizations"] });
            }}
            className="mt-4 flex gap-2"
          >
            <input
              value={newOrgName}
              onChange={(e) => setNewOrgName(e.target.value)}
              placeholder="Create new organization workspace..."
              className="nexora-input text-xs"
            />
            <button type="submit" className="nexora-btn-primary text-xs shrink-0">
              Create
            </button>
          </form>

          <form
            onSubmit={async (e) => {
              e.preventDefault();
              if (!inviteEmail.trim()) return;
              try {
                await nexoraApi.addMember({ email: inviteEmail.trim(), role: inviteRole });
                setInviteEmail("");
                setStatusMsg("Member added to current organization.");
                refetchMembers();
              } catch (err: unknown) {
                const msg =
                  (err as { response?: { data?: { detail?: string } } })?.response?.data
                    ?.detail || "Unable to add member.";
                setStatusMsg(msg);
              }
            }}
            className="mt-3 flex flex-wrap gap-2"
          >
            <input
              type="email"
              value={inviteEmail}
              onChange={(e) => setInviteEmail(e.target.value)}
              placeholder="Add existing user by email..."
              className="nexora-input flex-1 text-xs"
            />
            <select
              value={inviteRole}
              onChange={(e) => setInviteRole(e.target.value as "org_admin" | "org_member")}
              className="nexora-input w-auto text-xs"
            >
              <option value="org_member">Member</option>
              <option value="org_admin">Admin</option>
            </select>
            <button type="submit" className="nexora-btn-secondary text-xs">
              <Users className="h-3.5 w-3.5" />
              Add
            </button>
          </form>

          <div className="mt-4 space-y-1.5 max-h-40 overflow-y-auto">
            {members.map((m) => (
              <div
                key={m.user_id}
                className="flex items-center justify-between gap-2 rounded-lg border border-slate-800 bg-midnight-950/70 px-3 py-1.5 text-xs"
              >
                <span className="truncate text-slate-200">
                  {m.full_name} <span className="text-slate-500">({m.email})</span>
                </span>
                <select
                  aria-label={`Role for ${m.email}`}
                  value={m.role}
                  onChange={async (e) => {
                    const role = e.target.value as "org_owner" | "org_admin" | "org_member";
                    try {
                      await nexoraApi.updateMemberRole(m.user_id, role);
                      setStatusMsg(`Updated ${m.email} role to ${role}.`);
                      refetchMembers();
                    } catch (err: unknown) {
                      const msg =
                        (err as { response?: { data?: { detail?: string } } })?.response?.data
                          ?.detail || "Unable to update member role.";
                      setStatusMsg(msg);
                    }
                  }}
                  className="rounded border border-slate-800 bg-midnight-900 px-2 py-0.5 font-mono text-[11px] text-cyan-300"
                >
                  <option value="org_owner">org_owner</option>
                  <option value="org_admin">org_admin</option>
                  <option value="org_member">org_member</option>
                </select>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>
    </div>
  );
}
