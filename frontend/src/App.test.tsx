import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { describe, expect, it, vi, afterEach } from "vitest";
import LandingPage from "./pages/LandingPage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import DashboardPage from "./pages/DashboardPage";
import AutomationPage from "./pages/AutomationPage";
import { nexoraApi } from "./services/api/nexora";

function renderWithProviders(ui: React.ReactNode) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>
  );
}

afterEach(() => {
  vi.restoreAllMocks();
});

describe("NEXORA Frontend Core Pages", () => {
  it("renders LandingPage branding, tagline, and 9 agents", () => {
    renderWithProviders(<LandingPage />);
    expect(screen.getAllByText(/NEXORA/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Think Beyond\./i).length).toBeGreaterThan(0);
    expect(screen.getByText(/9 Specialized Autonomous Agents/i)).toBeInTheDocument();
  });

  it("renders LoginPage without hardcoded credentials", () => {
    renderWithProviders(<LoginPage />);
    const emailInput = screen.getByLabelText(/Email Address/i) as HTMLInputElement;
    const passInput = screen.getByLabelText(/Password/i) as HTMLInputElement;
    expect(emailInput.value).toBe("");
    expect(passInput.value).toBe("");
  });

  it("renders RegisterPage form controls", () => {
    renderWithProviders(<RegisterPage />);
    expect(screen.getByLabelText(/Full Name/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Work Email/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Create Account/i })).toBeInTheDocument();
  });

  it("renders DashboardPage with live API overview data and command input", async () => {
    vi.spyOn(nexoraApi, "getDashboardOverview").mockResolvedValue({
      greeting: "Good evening",
      user_name: "Ashima Architect",
      organization_name: "NEXORA Labs",
      active_tasks_count: 2,
      completed_tasks_count: 5,
      conversations_count: 3,
      memories_count: 8,
      documents_count: 4,
      simulations_count: 1,
      workflows_count: 2,
      unread_notifications_count: 1,
      configured_providers_count: 0,
      recent_tasks: [],
      recent_conversations: [],
      agent_activity: [
        { slug: "personal", name: "Personal Intelligence Agent", category: "Personal", task_count: 3, status: "idle" },
      ],
      usage_summary: {
        total_tokens: 1200,
        input_tokens: 500,
        output_tokens: 700,
        estimated_cost_usd: 0.0004,
        agent_runs_count: 7,
        monthly_token_limit: 500000,
        monthly_agent_runs_limit: 1000,
        by_event_type: {},
        by_provider: {},
        daily_series: [],
      },
      notifications: [],
    });

    renderWithProviders(<DashboardPage />);
    await waitFor(() => {
      expect(screen.getByText(/Good evening, Ashima Architect/i)).toBeInTheDocument();
    });
    expect(
      screen.getByPlaceholderText(/What would you like NEXORA to accomplish\?/i)
    ).toBeInTheDocument();
    expect(screen.getByText(/No AI Provider Configured/i)).toBeInTheDocument();
  });

  it("renders AutomationPage workflows and confirmation status", async () => {
    vi.spyOn(nexoraApi, "listWorkflows").mockResolvedValue([
      {
        id: "wf-1",
        name: "Weekly Security Audit",
        trigger_type: "schedule",
        trigger_config: {},
        actions: [{ type: "send_email", label: "Email report", is_sensitive: true }],
        assigned_agent_slug: "security",
        requires_confirmation: true,
        is_enabled: true,
        created_at: new Date().toISOString(),
        executions: [],
      },
    ]);

    renderWithProviders(<AutomationPage />);
    await waitFor(() => {
      expect(screen.getByText(/Weekly Security Audit/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Confirmation Gated/i)).toBeInTheDocument();
  });
});
