import { useEffect, useMemo, useState, type ReactNode } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  Bell,
  Bot,
  Brain,
  ChevronLeft,
  ChevronRight,
  Command,
  Compass,
  Cpu,
  FlaskConical,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquareCode,
  PanelRightClose,
  PanelRightOpen,
  Search,
  Settings,
  ShieldCheck,
  Sparkles,
  Workflow,
  X,
} from "lucide-react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { nexoraApi } from "@/services/api/nexora";
import { wsClient } from "@/services/websocket/wsClient";
import { useAuthStore } from "@/store/authStore";
import { useUIStore } from "@/store/uiStore";
import { cn } from "@/utils/cn";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Command Center", icon: LayoutDashboard },
  { to: "/intelligence", label: "Intelligence Chat", icon: MessageSquareCode },
  { to: "/agents", label: "Agent Universe", icon: Bot },
  { to: "/memory", label: "Memory Universe", icon: Brain },
  { to: "/future-lab", label: "Future Lab", icon: FlaskConical },
  { to: "/creation-studio", label: "Creation Studio", icon: Sparkles },
  { to: "/research", label: "Research Universe", icon: Compass },
  { to: "/automation", label: "Automation Hub", icon: Workflow },
  { to: "/security", label: "Security Center", icon: ShieldCheck },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({ children }: { children: ReactNode }) {
  const location = useLocation();
  const navigate = useNavigate();
  const { user, refreshToken, activeOrganizationId, setActiveOrganization, updateUserSummary, clearSession } =
    useAuthStore();
  const {
    sidebarCollapsed,
    rightPanelOpen,
    commandPaletteOpen,
    wsConnected,
    globalSearchQuery,
    liveEvents,
    toggleSidebar,
    setRightPanelOpen,
    setCommandPaletteOpen,
    setGlobalSearchQuery,
  } = useUIStore();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);

  const queryClient = useQueryClient();

  const { data: organizations = [] } = useQuery({
    queryKey: ["organizations"],
    queryFn: () => nexoraApi.listOrganizations(),
  });

  const { data: notifications = [], refetch: refetchNotifs } = useQuery({
    queryKey: ["notifications"],
    queryFn: () => nexoraApi.listNotifications(),
    refetchInterval: 30000,
  });

  useEffect(() => {
    wsClient.connect();
    return () => wsClient.disconnect();
  }, []);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCommandPaletteOpen(!commandPaletteOpen);
      } else if (e.key === "Escape" && commandPaletteOpen) {
        setCommandPaletteOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [commandPaletteOpen, setCommandPaletteOpen]);

  const unreadCount = useMemo(
    () => notifications.filter((n) => !n.is_read).length,
    [notifications]
  );

  const filteredCommands = useMemo(() => {
    const q = globalSearchQuery.trim().toLowerCase();
    if (!q) return NAV_ITEMS;
    return NAV_ITEMS.filter((item) => item.label.toLowerCase().includes(q));
  }, [globalSearchQuery]);

  async function handleLogout() {
    try {
      await nexoraApi.logout({ refresh_token: refreshToken || undefined });
    } catch {
      // Clear local session regardless
    } finally {
      wsClient.disconnect();
      clearSession();
      navigate("/login");
    }
  }

  return (
    <div className="flex min-h-screen bg-midnight-950 text-slate-100">
      {/* Mobile Sidebar Overlay */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/70 backdrop-blur-sm lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      {/* Left Navigation */}
      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-50 flex flex-col border-r border-slate-800/80 bg-midnight-900/95 backdrop-blur-xl transition-all duration-200 lg:static",
          sidebarCollapsed ? "lg:w-20" : "lg:w-64",
          mobileMenuOpen ? "w-64 translate-x-0" : "-translate-x-full lg:translate-x-0"
        )}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-800/80 px-4">
          <Link to="/dashboard" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 via-indigo-500 to-violet-600 shadow-glow">
              <Cpu className="h-5 w-5 text-white" />
            </div>
            {!sidebarCollapsed && (
              <div>
                <span className="font-display text-base font-bold tracking-wider text-white">
                  NEXORA
                </span>
                <p className="text-[10px] uppercase tracking-widest text-cyan-400">
                  Intelligence OS
                </p>
              </div>
            )}
          </Link>
          <button
            type="button"
            onClick={toggleSidebar}
            className="hidden rounded-lg p-1.5 text-slate-400 hover:bg-midnight-800 hover:text-white lg:inline-flex"
            aria-label="Toggle navigation"
          >
            {sidebarCollapsed ? (
              <ChevronRight className="h-4 w-4" />
            ) : (
              <ChevronLeft className="h-4 w-4" />
            )}
          </button>
          <button
            type="button"
            onClick={() => setMobileMenuOpen(false)}
            className="rounded-lg p-1.5 text-slate-400 hover:text-white lg:hidden"
            aria-label="Close menu"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto p-3" aria-label="Main navigation">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = location.pathname === item.to;
            return (
              <Link
                key={item.to}
                to={item.to}
                onClick={() => setMobileMenuOpen(false)}
                className={cn(
                  "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all",
                  active
                    ? "bg-gradient-to-r from-blue-600/25 to-violet-600/20 text-cyan-200 border border-blue-500/40 shadow-glow"
                    : "text-slate-400 hover:bg-midnight-800/70 hover:text-slate-100 border border-transparent"
                )}
              >
                <Icon className={cn("h-4 w-4 shrink-0", active && "text-cyan-400")} />
                {!sidebarCollapsed && <span className="truncate">{item.label}</span>}
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-slate-800/80 p-3">
          {!sidebarCollapsed && user && (
            <div className="mb-2 rounded-xl bg-midnight-950/70 border border-slate-800/80 px-3 py-2 space-y-1.5">
              <p className="truncate text-xs font-semibold text-slate-200">
                {user.full_name}
              </p>
              {organizations.length > 1 ? (
                <select
                  aria-label="Active Organization"
                  value={activeOrganizationId || user.organization_id}
                  onChange={(e) => {
                    const org = organizations.find((o) => o.id === e.target.value);
                    setActiveOrganization(e.target.value);
                    if (org) {
                      updateUserSummary({
                        organization_id: org.id,
                        organization_name: org.name,
                        organization_role: org.role,
                      });
                    }
                    queryClient.invalidateQueries();
                  }}
                  className="w-full rounded-lg border border-slate-800 bg-midnight-900 px-2 py-1 text-[11px] text-cyan-300"
                >
                  {organizations.map((o) => (
                    <option key={o.id} value={o.id}>
                      {o.name} ({o.role})
                    </option>
                  ))}
                </select>
              ) : (
                <p className="truncate text-[11px] text-slate-400">
                  {user.organization_name}
                </p>
              )}
            </div>
          )}
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center gap-3 rounded-xl px-3 py-2 text-sm text-slate-400 hover:bg-rose-950/40 hover:text-rose-300 transition-colors"
          >
            <LogOut className="h-4 w-4 shrink-0" />
            {!sidebarCollapsed && <span>Sign Out</span>}
          </button>
        </div>
      </aside>

      {/* Main Content + Top Bar */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-3 border-b border-slate-800/80 bg-midnight-950/85 px-4 backdrop-blur-xl lg:px-6">
          <div className="flex items-center gap-3 flex-1 max-w-xl">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              className="rounded-lg p-2 text-slate-300 hover:bg-midnight-800 lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <button
              type="button"
              onClick={() => setCommandPaletteOpen(true)}
              className="flex w-full items-center justify-between gap-2 rounded-xl border border-slate-800 bg-midnight-900/70 px-3.5 py-2 text-sm text-slate-400 hover:border-blue-500/40 transition-colors"
            >
              <span className="flex items-center gap-2 truncate">
                <Search className="h-4 w-4 text-slate-500" />
                <span>Search NEXORA modules, agents, or commands...</span>
              </span>
              <kbd className="hidden items-center gap-1 rounded bg-midnight-800 px-1.5 py-0.5 font-mono text-[11px] text-slate-400 sm:inline-flex">
                <Command className="h-3 w-3" />K
              </kbd>
            </button>
          </div>

          <div className="flex items-center gap-2.5">
            <div
              className={cn(
                "hidden items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs sm:inline-flex",
                wsConnected
                  ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                  : "border-slate-700 bg-midnight-900 text-slate-400"
              )}
            >
              <span
                className={cn(
                  "h-1.5 w-1.5 rounded-full",
                  wsConnected ? "bg-emerald-400 animate-pulse" : "bg-slate-500"
                )}
              />
              {wsConnected ? "Live Telemetry" : "Sync Standby"}
            </div>

            <button
              type="button"
              onClick={() => navigate("/intelligence")}
              className="nexora-btn-secondary py-1.5 px-3 text-xs hidden sm:inline-flex"
            >
              <Sparkles className="h-3.5 w-3.5 text-cyan-400" />
              AI Assistant
            </button>

            {/* Notifications */}
            <div className="relative">
              <button
                type="button"
                onClick={() => setNotifOpen((v) => !v)}
                className="relative rounded-xl border border-slate-800 bg-midnight-900/80 p-2 text-slate-300 hover:border-blue-500/40"
                aria-label="Notifications"
              >
                <Bell className="h-4 w-4" />
                {unreadCount > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-blue-500 px-1 text-[10px] font-bold text-white">
                    {unreadCount}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="nexora-glass absolute right-0 mt-2 w-80 rounded-2xl p-3 shadow-2xl z-50">
                  <div className="mb-2 flex items-center justify-between">
                    <span className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                      Notifications
                    </span>
                    <button
                      type="button"
                      onClick={async () => {
                        await nexoraApi.markAllNotificationsRead();
                        refetchNotifs();
                      }}
                      className="text-xs text-cyan-400 hover:underline"
                    >
                      Mark all read
                    </button>
                  </div>
                  <div className="max-h-64 space-y-2 overflow-y-auto">
                    {notifications.length === 0 ? (
                      <p className="py-4 text-center text-xs text-slate-500">
                        No notifications yet.
                      </p>
                    ) : (
                      notifications.slice(0, 8).map((n) => (
                        <div
                          key={n.id}
                          onClick={async () => {
                            if (!n.is_read) {
                              await nexoraApi.markNotificationRead(n.id);
                              refetchNotifs();
                            }
                            if (n.link) navigate(n.link);
                            setNotifOpen(false);
                          }}
                          className={cn(
                            "cursor-pointer rounded-xl border p-2.5 text-xs transition-colors",
                            n.is_read
                              ? "border-slate-800/60 bg-midnight-950/40 text-slate-400"
                              : "border-blue-500/30 bg-blue-950/20 text-slate-200"
                          )}
                        >
                          <p className="font-semibold">{n.title}</p>
                          <p className="mt-0.5 text-slate-400">{n.message}</p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            <button
              type="button"
              onClick={() => setRightPanelOpen(!rightPanelOpen)}
              className="hidden rounded-xl border border-slate-800 bg-midnight-900/80 p-2 text-slate-300 hover:border-blue-500/40 xl:inline-flex"
              aria-label="Toggle context sidebar"
            >
              {rightPanelOpen ? (
                <PanelRightClose className="h-4 w-4" />
              ) : (
                <PanelRightOpen className="h-4 w-4" />
              )}
            </button>
          </div>
        </header>

        <div className="flex flex-1 min-w-0">
          <main className="min-w-0 flex-1 p-4 lg:p-6">{children}</main>

          {/* Context-aware Right Sidebar */}
          {rightPanelOpen && (
            <aside className="hidden w-72 shrink-0 border-l border-slate-800/80 bg-midnight-900/40 p-4 xl:flex xl:flex-col xl:gap-4">
              <div className="rounded-2xl border border-slate-800/80 bg-midnight-950/70 p-3.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-cyan-400">
                    Core Pipeline
                  </span>
                  <Activity className="h-3.5 w-3.5 text-cyan-400" />
                </div>
                <p className="mt-2 text-[11px] leading-relaxed text-slate-400">
                  UNDERSTAND → SIMULATE → PLAN → EXECUTE → VERIFY → LEARN
                </p>
              </div>

              <div className="flex-1 rounded-2xl border border-slate-800/80 bg-midnight-950/70 p-3.5">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                  Real-Time Stream
                </h4>
                <div className="mt-3 space-y-2">
                  {liveEvents.length === 0 ? (
                    <p className="text-xs text-slate-500">
                      Listening for task execution, simulation, and workflow events...
                    </p>
                  ) : (
                    liveEvents.slice(0, 8).map((ev) => (
                      <div
                        key={ev.id}
                        className="rounded-lg border border-slate-800/70 bg-midnight-900/70 p-2 text-[11px]"
                      >
                        <span className="font-mono text-cyan-400">{ev.type}</span>
                        <p className="mt-0.5 text-slate-300">{ev.message}</p>
                      </div>
                    ))
                  )}
                </div>
              </div>

              <div className="rounded-2xl border border-slate-800/80 bg-midnight-950/70 p-3.5">
                <p className="text-xs font-semibold text-slate-200">Quick Launch</p>
                <div className="mt-2 grid grid-cols-2 gap-2">
                  <button
                    type="button"
                    onClick={() => navigate("/future-lab")}
                    className="rounded-lg bg-midnight-800 px-2.5 py-2 text-xs text-slate-300 hover:bg-midnight-700"
                  >
                    Simulate
                  </button>
                  <button
                    type="button"
                    onClick={() => navigate("/memory")}
                    className="rounded-lg bg-midnight-800 px-2.5 py-2 text-xs text-slate-300 hover:bg-midnight-700"
                  >
                    Memory
                  </button>
                  <button
                    type="button"
                    onClick={() => navigate("/creation-studio")}
                    className="rounded-lg bg-midnight-800 px-2.5 py-2 text-xs text-slate-300 hover:bg-midnight-700"
                  >
                    Create
                  </button>
                  <button
                    type="button"
                    onClick={() => navigate("/settings")}
                    className="rounded-lg bg-midnight-800 px-2.5 py-2 text-xs text-slate-300 hover:bg-midnight-700"
                  >
                    Providers
                  </button>
                </div>
              </div>
            </aside>
          )}
        </div>
      </div>

      {/* Global Command Palette */}
      {commandPaletteOpen && (
        <div
          className="fixed inset-0 z-50 flex items-start justify-center bg-black/75 pt-24 p-4 backdrop-blur-sm"
          onClick={() => setCommandPaletteOpen(false)}
        >
          <div
            className="nexora-glass w-full max-w-lg rounded-2xl p-4 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center gap-2 border-b border-slate-800 pb-3">
              <Search className="h-4 w-4 text-cyan-400" />
              <input
                autoFocus
                value={globalSearchQuery}
                onChange={(e) => setGlobalSearchQuery(e.target.value)}
                placeholder="Jump to module or command..."
                className="w-full bg-transparent text-sm text-slate-100 placeholder:text-slate-500 focus:outline-none"
              />
              <button
                type="button"
                onClick={() => setCommandPaletteOpen(false)}
                className="text-xs text-slate-400 hover:text-white"
              >
                ESC
              </button>
            </div>
            <div className="mt-3 max-h-72 space-y-1 overflow-y-auto">
              {filteredCommands.map((item) => {
                const Icon = item.icon;
                return (
                  <button
                    key={item.to}
                    type="button"
                    onClick={() => {
                      navigate(item.to);
                      setCommandPaletteOpen(false);
                      setGlobalSearchQuery("");
                    }}
                    className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm text-slate-200 hover:bg-blue-600/20"
                  >
                    <Icon className="h-4 w-4 text-cyan-400" />
                    <span>{item.label}</span>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
