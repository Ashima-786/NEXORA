import { apiClient } from "./client";
import type {
  AIAgent,
  AgentTask,
  AutomationWorkflow,
  ChatMessage,
  Conversation,
  CreationArtifact,
  DashboardOverview,
  IntelligenceResponse,
  KnowledgeDocument,
  MemoryGraph,
  MemoryItem,
  NotificationItem,
  Organization,
  ProviderConfig,
  ResearchSession,
  Simulation,
  SubscriptionInfo,
  TokenResponse,
  UsageSummary,
  UserDetail,
  WorkflowExecution,
} from "@/types";

export const nexoraApi = {
  // Auth
  register: (data: {
    email: string;
    password: string;
    full_name: string;
    organization_name?: string;
  }) => apiClient.post<TokenResponse>("/auth/register", data).then((r) => r.data),

  login: (data: { email: string; password: string }) =>
    apiClient.post<TokenResponse>("/auth/login", data).then((r) => r.data),

  logout: (data?: { refresh_token?: string; revoke_all_sessions?: boolean }) =>
    apiClient.post("/auth/logout", data || {}).then((r) => r.data),

  forgotPassword: (email: string) =>
    apiClient
      .post<{ message: string; reset_token_preview?: string | null }>(
        "/auth/forgot-password",
        { email }
      )
      .then((r) => r.data),

  resetPassword: (token: string, new_password: string) =>
    apiClient
      .post("/auth/reset-password", { token, new_password })
      .then((r) => r.data),

  verifyEmail: (token: string) =>
    apiClient.post("/auth/verify-email", { token }).then((r) => r.data),

  revokeSession: (sessionId: string) =>
    apiClient.delete(`/auth/sessions/${sessionId}`).then((r) => r.data),

  // User & Orgs
  getMe: () => apiClient.get<UserDetail>("/users/me").then((r) => r.data),
  updateMe: (data: Record<string, unknown>) =>
    apiClient.patch<UserDetail>("/users/me", data).then((r) => r.data),
  changePassword: (data: { current_password: string; new_password: string }) =>
    apiClient.post("/users/me/change-password", data).then((r) => r.data),

  listOrganizations: () =>
    apiClient.get<Organization[]>("/organizations").then((r) => r.data),
  createOrganization: (data: { name: string; description?: string }) =>
    apiClient.post<Organization>("/organizations", data).then((r) => r.data),
  updateCurrentOrganization: (data: { name?: string; description?: string }) =>
    apiClient.patch<Organization>("/organizations/current", data).then((r) => r.data),
  listMembers: () =>
    apiClient
      .get<Array<{ user_id: string; email: string; full_name: string; role: string; joined_at: string }>>(
        "/organizations/current/members"
      )
      .then((r) => r.data),
  addMember: (data: { email: string; role: "org_admin" | "org_member" }) =>
    apiClient
      .post<{ user_id: string; email: string; full_name: string; role: string; joined_at: string }>(
        "/organizations/current/members",
        data
      )
      .then((r) => r.data),
  updateMemberRole: (memberUserId: string, role: "org_owner" | "org_admin" | "org_member") =>
    apiClient
      .patch(`/organizations/current/members/${memberUserId}`, { role })
      .then((r) => r.data),

  // Dashboard & Usage
  getDashboardOverview: () =>
    apiClient.get<DashboardOverview>("/dashboard/overview").then((r) => r.data),
  getUsageSummary: () =>
    apiClient.get<UsageSummary>("/usage/summary").then((r) => r.data),

  // Conversations & Intelligence
  listConversations: () =>
    apiClient.get<Conversation[]>("/conversations").then((r) => r.data),
  createConversation: (data: { title?: string; active_agent_slug?: string }) =>
    apiClient.post<Conversation>("/conversations", data).then((r) => r.data),
  getConversationMessages: (conversationId: string) =>
    apiClient
      .get<ChatMessage[]>(`/conversations/${conversationId}/messages`)
      .then((r) => r.data),
  deleteConversation: (conversationId: string) =>
    apiClient.delete(`/conversations/${conversationId}`).then((r) => r.data),

  executeIntelligence: (data: {
    prompt: string;
    conversation_id?: string | null;
    agent_slug?: string | null;
    provider?: string | null;
    model?: string | null;
    workflow_mode?: string;
    require_approval?: boolean;
    attached_document_ids?: string[];
  }) =>
    apiClient
      .post<IntelligenceResponse>("/intelligence/execute", data)
      .then((r) => r.data),

  streamIntelligence: async (
    data: {
      prompt: string;
      conversation_id?: string | null;
      agent_slug?: string | null;
      provider?: string | null;
      model?: string | null;
    },
    accessToken: string,
    orgId: string | null,
    handlers: {
      onMeta?: (conversationId: string) => void;
      onToken: (chunk: string) => void;
      onDone?: () => void;
    }
  ) => {
    const base = import.meta.env.VITE_API_BASE_URL || "/api/v1";
    const resp = await fetch(`${base}/intelligence/stream`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${accessToken}`,
        ...(orgId ? { "X-Organization-Id": orgId } : {}),
      },
      body: JSON.stringify(data),
    });
    if (!resp.ok || !resp.body) {
      throw new Error(`Streaming request failed (${resp.status})`);
    }
    const reader = resp.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const frames = buffer.split("\n\n");
      buffer = frames.pop() || "";
      for (const frame of frames) {
        const line = frame.trim();
        if (!line.startsWith("data:")) continue;
        const payload = JSON.parse(line.slice(5).trim());
        if (payload.type === "meta" && payload.conversation_id) {
          handlers.onMeta?.(payload.conversation_id);
        } else if (payload.type === "token" && payload.content) {
          handlers.onToken(payload.content);
        } else if (payload.type === "done") {
          handlers.onDone?.();
        }
      }
    }
  },

  // Agents & Tasks
  listAgents: () => apiClient.get<AIAgent[]>("/agents").then((r) => r.data),
  getAgentHistory: (slug: string) =>
    apiClient.get<AgentTask[]>(`/agents/${slug}/history`).then((r) => r.data),
  updateAgentConfig: (slug: string, data: Record<string, unknown>) =>
    apiClient.patch<AIAgent>(`/agents/${slug}/config`, data).then((r) => r.data),

  listTasks: () => apiClient.get<AgentTask[]>("/tasks").then((r) => r.data),
  createTask: (data: {
    title: string;
    objective: string;
    agent_slug?: string;
    workflow_mode?: string;
    requires_approval?: boolean;
  }) => apiClient.post<AgentTask>("/tasks", data).then((r) => r.data),
  approveTask: (taskId: string) =>
    apiClient.post<AgentTask>(`/tasks/${taskId}/approve`).then((r) => r.data),
  cancelTask: (taskId: string) =>
    apiClient.post<AgentTask>(`/tasks/${taskId}/cancel`).then((r) => r.data),

  // Memory & Knowledge
  listMemories: (scope?: string) =>
    apiClient
      .get<MemoryItem[]>("/memory", { params: scope ? { scope } : undefined })
      .then((r) => r.data),
  createMemory: (data: Record<string, unknown>) =>
    apiClient.post<MemoryItem>("/memory", data).then((r) => r.data),
  updateMemory: (id: string, data: Record<string, unknown>) =>
    apiClient.patch<MemoryItem>(`/memory/${id}`, data).then((r) => r.data),
  deleteMemory: (id: string) =>
    apiClient.delete(`/memory/${id}`).then((r) => r.data),
  searchMemories: (query: string, scope?: string) =>
    apiClient
      .post<MemoryItem[]>("/memory/search", { query, scope, limit: 12 })
      .then((r) => r.data),
  getMemoryGraph: () =>
    apiClient.get<MemoryGraph>("/memory/graph").then((r) => r.data),

  listDocuments: () =>
    apiClient.get<KnowledgeDocument[]>("/knowledge").then((r) => r.data),
  createDocument: (data: {
    title: string;
    filename: string;
    raw_content: string;
    permissions?: string;
  }) => apiClient.post<KnowledgeDocument>("/knowledge", data).then((r) => r.data),
  uploadDocument: (file: File, title?: string, permissions = "organization") => {
    const fd = new FormData();
    fd.append("file", file);
    if (title) fd.append("title", title);
    fd.append("permissions", permissions);
    return apiClient
      .post<KnowledgeDocument>("/knowledge/upload", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      .then((r) => r.data);
  },
  searchDocuments: (q: string) =>
    apiClient
      .get<
        Array<{
          document_id: string;
          document_title: string;
          chunk_index: number;
          chunk_text: string;
          similarity: number;
        }>
      >("/knowledge/search", { params: { q } })
      .then((r) => r.data),
  deleteDocument: (id: string) =>
    apiClient.delete(`/knowledge/${id}`).then((r) => r.data),

  // Simulations
  listSimulations: () =>
    apiClient.get<Simulation[]>("/simulations").then((r) => r.data),
  createSimulation: (data: Record<string, unknown>) =>
    apiClient.post<Simulation>("/simulations", data).then((r) => r.data),
  exportSimulationUrl: (id: string) => `/api/v1/simulations/${id}/export`,
  deleteSimulation: (id: string) =>
    apiClient.delete(`/simulations/${id}`).then((r) => r.data),

  // Research
  listResearch: () =>
    apiClient.get<ResearchSession[]>("/research").then((r) => r.data),
  createResearch: (data: {
    topic: string;
    objective?: string;
    include_knowledge_base?: boolean;
    include_memories?: boolean;
  }) => apiClient.post<ResearchSession>("/research", data).then((r) => r.data),
  deleteResearch: (id: string) =>
    apiClient.delete(`/research/${id}`).then((r) => r.data),

  // Creation Studio
  listCreations: () =>
    apiClient.get<CreationArtifact[]>("/creation").then((r) => r.data),
  createArtifact: (data: {
    creation_type: string;
    title: string;
    prompt: string;
    tech_stack?: string;
  }) => apiClient.post<CreationArtifact>("/creation", data).then((r) => r.data),
  deleteCreation: (id: string) =>
    apiClient.delete(`/creation/${id}`).then((r) => r.data),

  // Automation
  listWorkflows: () =>
    apiClient.get<AutomationWorkflow[]>("/automation").then((r) => r.data),
  createWorkflow: (data: Record<string, unknown>) =>
    apiClient.post<AutomationWorkflow>("/automation", data).then((r) => r.data),
  updateWorkflow: (id: string, data: Record<string, unknown>) =>
    apiClient.patch<AutomationWorkflow>(`/automation/${id}`, data).then((r) => r.data),
  executeWorkflow: (id: string, confirmed = false) =>
    apiClient
      .post<WorkflowExecution>(`/automation/${id}/execute`, { confirmed })
      .then((r) => r.data),
  confirmExecution: (executionId: string) =>
    apiClient
      .post<WorkflowExecution>(`/automation/executions/${executionId}/confirm`)
      .then((r) => r.data),
  retryExecution: (executionId: string) =>
    apiClient
      .post<WorkflowExecution>(`/automation/executions/${executionId}/retry`)
      .then((r) => r.data),
  deleteWorkflow: (id: string) =>
    apiClient.delete(`/automation/${id}`).then((r) => r.data),

  // Security & Providers
  listProviders: () =>
    apiClient.get<ProviderConfig[]>("/security/providers").then((r) => r.data),
  upsertProvider: (data: {
    provider_name: "gemini" | "openai" | "ollama";
    api_key?: string;
    base_url?: string;
    default_model?: string;
    is_enabled: boolean;
    is_default: boolean;
  }) => apiClient.put<ProviderConfig>("/security/providers", data).then((r) => r.data),
  testProviderHealth: (providerName: string) =>
    apiClient
      .post<{
        provider_name: string;
        status: string;
        configured: boolean;
        model?: string;
        detail: string;
        checked_at: string;
      }>(`/security/providers/${providerName}/health`)
      .then((r) => r.data),
  getSecurityOverview: () =>
    apiClient
      .get<{
        user_role: string;
        platform_role: string;
        email_verified: boolean;
        active_sessions: Array<{
          id: string;
          session_id: string;
          user_agent?: string;
          ip_address?: string;
          created_at: string;
          is_current: boolean;
        }>;
        providers: ProviderConfig[];
        login_history: Array<{
          id: string;
          action: string;
          status: string;
          ip_address?: string;
          created_at: string;
        }>;
        audit_logs: Array<{
          id: string;
          action: string;
          resource_type: string;
          status: string;
          details: Record<string, unknown>;
          created_at: string;
        }>;
        security_notifications: NotificationItem[];
      }>("/security/overview")
      .then((r) => r.data),

  // Notifications & Subscriptions
  listNotifications: () =>
    apiClient.get<NotificationItem[]>("/notifications").then((r) => r.data),
  markNotificationRead: (id: string) =>
    apiClient.post(`/notifications/${id}/read`).then((r) => r.data),
  markAllNotificationsRead: () =>
    apiClient.post("/notifications/read-all").then((r) => r.data),

  getSubscription: () =>
    apiClient.get<SubscriptionInfo>("/subscriptions/current").then((r) => r.data),
  updateSubscription: (plan_tier: "core" | "pro" | "enterprise") =>
    apiClient
      .put<SubscriptionInfo>("/subscriptions/current", { plan_tier })
      .then((r) => r.data),
};
