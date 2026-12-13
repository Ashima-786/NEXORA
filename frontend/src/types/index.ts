export interface UserSummary {
  id: string;
  email: string;
  full_name: string;
  is_verified: boolean;
  platform_role: string;
  organization_id: string;
  organization_name: string;
  organization_role: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: UserSummary;
  verification_token_preview?: string | null;
}

export interface UserProfile {
  avatar_url?: string | null;
  job_title?: string | null;
  bio?: string | null;
  timezone: string;
  theme_preference: string;
  preferred_provider?: string | null;
  preferred_model?: string | null;
  memory_enabled: boolean;
  notification_preferences: Record<string, boolean>;
}

export interface UserDetail {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_verified: boolean;
  platform_role: string;
  last_login_at?: string | null;
  created_at: string;
  profile?: UserProfile | null;
}

export interface Organization {
  id: string;
  name: string;
  slug: string;
  description?: string | null;
  owner_id: string;
  role: string;
  settings: Record<string, unknown>;
  created_at: string;
}

export interface Conversation {
  id: string;
  title: string;
  active_agent_slug?: string | null;
  summary?: string | null;
  is_archived: boolean;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface ChatMessage {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  agent_slug?: string | null;
  provider?: string | null;
  model?: string | null;
  verification_status: string;
  metadata: Record<string, unknown>;
  token_count: number;
  created_at: string;
}

export interface IntelligenceResponse {
  conversation_id: string;
  task_id: string;
  user_message: ChatMessage;
  assistant_message: ChatMessage;
  workflow_stage: string;
  agents_invoked: string[];
  verification_status: string;
  verification_notes: string[];
  provider_configured: boolean;
  provider?: string | null;
  model?: string | null;
}

export interface AIAgent {
  id: string;
  slug: string;
  name: string;
  category: string;
  description: string;
  capabilities: string[];
  permissions: string[];
  is_enabled: boolean;
  preferred_provider?: string | null;
  preferred_model?: string | null;
  temperature: string;
  max_steps: number;
  custom_instructions?: string | null;
  current_status: string;
  task_count: number;
  completed_count: number;
}

export interface TaskLog {
  id: string;
  agent_slug?: string | null;
  stage: string;
  level: string;
  message: string;
  payload: Record<string, unknown>;
  created_at: string;
}

export interface AgentTask {
  id: string;
  title: string;
  objective: string;
  workflow_mode: string;
  status: string;
  current_stage: string;
  requires_approval: boolean;
  approved_at?: string | null;
  plan_json: Record<string, unknown>;
  result_json: Record<string, unknown>;
  verification_status: string;
  error_message?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  created_at: string;
  logs: TaskLog[];
}

export interface MemoryItem {
  id: string;
  scope: "personal" | "project" | "conversation" | "document";
  project_name?: string | null;
  title: string;
  content: string;
  tags: string[];
  permissions: "private" | "organization" | "restricted";
  source_type: string;
  source_id?: string | null;
  related_memory_ids: string[];
  importance_score: number;
  similarity?: number | null;
  created_at: string;
  updated_at: string;
}

export interface MemoryGraph {
  nodes: Array<{ id: string; label: string; scope: string; importance: number }>;
  edges: Array<{ source: string; target: string; weight: number; relation: string }>;
}

export interface KnowledgeDocument {
  id: string;
  title: string;
  filename: string;
  content_type: string;
  summary?: string | null;
  chunk_count: number;
  status: string;
  permissions: string;
  created_at: string;
}

export interface SimulationScenario {
  id: string;
  name: string;
  scenario_type: string;
  parameters: Record<string, number>;
  deterministic_metrics: {
    ending_value: number;
    net_roi_percent: number;
    cumulative_cost: number;
    max_drawdown_percent: number;
  };
  time_series: Array<{
    month: string;
    projected_value: number;
    upper_bound: number;
    lower_bound: number;
    monthly_cost: number;
  }>;
  risk_score: number;
  confidence_interval: string;
  ai_narrative?: string | null;
}

export interface Simulation {
  id: string;
  title: string;
  description: string;
  domain: string;
  assumptions: string[];
  parameters: Record<string, number>;
  status: string;
  ai_analysis?: string | null;
  uncertainty_note: string;
  scenarios: SimulationScenario[];
  created_at: string;
}

export interface ResearchSession {
  id: string;
  topic: string;
  objective?: string | null;
  status: string;
  research_plan: string[];
  evidence_summary?: string | null;
  ai_interpretation?: string | null;
  fact_check_notes: Array<{ check: string; status: string; detail: string }>;
  confidence_score: number;
  report_markdown?: string | null;
  sources: Array<{
    id: string;
    title: string;
    source_type: string;
    url_or_ref?: string | null;
    excerpt: string;
    reliability_score: number;
    verified: boolean;
  }>;
  created_at: string;
}

export interface CreationArtifact {
  id: string;
  creation_type: string;
  title: string;
  prompt: string;
  files: Array<{ path: string; language: string; content: string }>;
  summary?: string | null;
  provider?: string | null;
  model?: string | null;
  deployment_status: string;
  file_count: number;
  created_at: string;
}

export interface WorkflowExecution {
  id: string;
  workflow_id: string;
  status: string;
  confirmed: boolean;
  logs: Array<{
    step: number;
    action: string;
    status: string;
    timestamp: string;
    detail: string;
  }>;
  result: Record<string, unknown>;
  error_message?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  created_at: string;
}

export interface AutomationWorkflow {
  id: string;
  name: string;
  description?: string | null;
  trigger_type: string;
  trigger_config: Record<string, unknown>;
  actions: Array<{
    type: string;
    label: string;
    target?: string | null;
    is_sensitive?: boolean;
    parameters?: Record<string, unknown>;
  }>;
  assigned_agent_slug: string;
  requires_confirmation: boolean;
  is_enabled: boolean;
  last_run_at?: string | null;
  created_at: string;
  executions: WorkflowExecution[];
}

export interface ProviderConfig {
  id?: string | null;
  provider_name: "gemini" | "openai" | "ollama";
  display_name: string;
  is_enabled: boolean;
  is_default: boolean;
  is_configured: boolean;
  masked_key: string;
  base_url?: string | null;
  default_model?: string | null;
  health_status: string;
  last_checked_at?: string | null;
  source: string;
}

export interface NotificationItem {
  id: string;
  category: string;
  severity: string;
  title: string;
  message: string;
  link?: string | null;
  is_read: boolean;
  created_at: string;
}

export interface UsageSummary {
  total_tokens: number;
  input_tokens: number;
  output_tokens: number;
  estimated_cost_usd: number;
  agent_runs_count: number;
  monthly_token_limit: number;
  monthly_agent_runs_limit: number;
  by_event_type: Record<string, number>;
  by_provider: Record<string, number>;
  daily_series: Array<{ date: string; tokens: number }>;
}

export interface DashboardOverview {
  greeting: string;
  user_name: string;
  organization_name: string;
  active_tasks_count: number;
  completed_tasks_count: number;
  conversations_count: number;
  memories_count: number;
  documents_count: number;
  simulations_count: number;
  workflows_count: number;
  unread_notifications_count: number;
  configured_providers_count: number;
  recent_tasks: Array<{
    id: string;
    title: string;
    status: string;
    current_stage: string;
    verification_status: string;
    created_at: string;
  }>;
  recent_conversations: Array<{
    id: string;
    title: string;
    active_agent_slug?: string | null;
    updated_at: string;
  }>;
  agent_activity: Array<{
    slug: string;
    name: string;
    category: string;
    task_count: number;
    status: string;
  }>;
  usage_summary: UsageSummary;
  notifications: NotificationItem[];
}

export interface SubscriptionInfo {
  id: string;
  plan_tier: "core" | "pro" | "enterprise";
  status: string;
  monthly_token_limit: number;
  monthly_agent_runs_limit: number;
  max_team_members: number;
  current_period_start: string;
  current_period_end: string;
}
