import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertCircle, Download, FlaskConical, Play, Trash2 } from "lucide-react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiClient } from "@/services/api/client";
import { nexoraApi } from "@/services/api/nexora";
import {
  EmptyState,
  GlassCard,
  LoadingSkeleton,
} from "@/components/common/UIPrimitives";
import type { Simulation } from "@/types";

export default function FutureLabPage() {
  const queryClient = useQueryClient();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [domain, setDomain] = useState("business");
  const [assumptions, setAssumptions] = useState("Steady adoption curve; stable unit costs");
  const [initialValue, setInitialValue] = useState(100000);
  const [growthRate, setGrowthRate] = useState(0.07);
  const [monthlyCost, setMonthlyCost] = useState(14000);
  const [volatility, setVolatility] = useState(0.14);
  const [horizonMonths, setHorizonMonths] = useState(12);
  const [running, setRunning] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const { data: simulations = [], isLoading } = useQuery({
    queryKey: ["simulations"],
    queryFn: () => nexoraApi.listSimulations(),
  });

  const activeSim: Simulation | undefined =
    simulations.find((s) => s.id === selectedId) || simulations[0];

  async function handleRun(e: FormEvent) {
    e.preventDefault();
    if (!title.trim() || !description.trim()) return;
    setRunning(true);
    try {
      const created = await nexoraApi.createSimulation({
        title,
        description,
        domain,
        assumptions: assumptions
          .split(";")
          .map((x) => x.trim())
          .filter(Boolean),
        parameters: {
          initial_value: Number(initialValue),
          monthly_growth_rate: Number(growthRate),
          monthly_cost: Number(monthlyCost),
          volatility: Number(volatility),
          horizon_months: Number(horizonMonths),
          adoption_rate: 0.3,
        },
        include_ai_analysis: true,
      });
      setSelectedId(created.id);
      setTitle("");
      setDescription("");
      queryClient.invalidateQueries({ queryKey: ["simulations"] });
    } finally {
      setRunning(false);
    }
  }

  const chartData =
    activeSim?.scenarios[0]?.time_series.map((pt, idx) => {
      const row: Record<string, string | number> = { month: pt.month };
      activeSim.scenarios.forEach((sc) => {
        row[sc.scenario_type] = sc.time_series[idx]?.projected_value ?? 0;
      });
      return row;
    }) || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">Future Lab</h1>
        <p className="text-sm text-slate-400">
          Multi-scenario forecasting engine separating deterministic projections from AI interpretation.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Scenario Builder */}
        <GlassCard className="lg:col-span-1">
          <h2 className="font-display text-base font-semibold text-white flex items-center gap-2">
            <FlaskConical className="h-4 w-4 text-cyan-400" />
            Configure Simulation
          </h2>
          <form onSubmit={handleRun} className="mt-4 space-y-3">
            <input
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Scenario title..."
              className="nexora-input"
            />
            <textarea
              required
              rows={2}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Objective & variables being simulated..."
              className="nexora-input"
            />
            <input
              value={assumptions}
              onChange={(e) => setAssumptions(e.target.value)}
              placeholder="Assumptions (semicolon-separated)"
              className="nexora-input text-xs"
            />
            <div className="grid grid-cols-2 gap-2 text-xs">
              <label className="space-y-1">
                <span className="text-slate-400">Domain</span>
                <select
                  value={domain}
                  onChange={(e) => setDomain(e.target.value)}
                  className="nexora-input text-xs"
                >
                  <option value="business">Business / ARR</option>
                  <option value="infrastructure">Cloud Scale</option>
                  <option value="product">Product Launch</option>
                  <option value="risk">Risk Modeling</option>
                </select>
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Horizon (Months)</span>
                <input
                  type="number"
                  min={3}
                  max={60}
                  value={horizonMonths}
                  onChange={(e) => setHorizonMonths(Number(e.target.value))}
                  className="nexora-input text-xs"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Initial Value ($)</span>
                <input
                  type="number"
                  value={initialValue}
                  onChange={(e) => setInitialValue(Number(e.target.value))}
                  className="nexora-input text-xs"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Monthly Cost ($)</span>
                <input
                  type="number"
                  value={monthlyCost}
                  onChange={(e) => setMonthlyCost(Number(e.target.value))}
                  className="nexora-input text-xs"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Growth Rate (0.07 = 7%)</span>
                <input
                  type="number"
                  step="0.01"
                  value={growthRate}
                  onChange={(e) => setGrowthRate(Number(e.target.value))}
                  className="nexora-input text-xs"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Volatility (0-1)</span>
                <input
                  type="number"
                  step="0.01"
                  min={0}
                  max={1}
                  value={volatility}
                  onChange={(e) => setVolatility(Number(e.target.value))}
                  className="nexora-input text-xs"
                />
              </label>
            </div>
            <button type="submit" disabled={running} className="nexora-btn-primary w-full">
              <Play className="h-4 w-4" />
              {running ? "Simulating..." : "Run Multi-Scenario Projection"}
            </button>
          </form>

          {/* Saved History */}
          <div className="mt-5 border-t border-slate-800 pt-4 space-y-2">
            <p className="text-xs font-semibold text-slate-400">Simulation History</p>
            {simulations.map((s) => (
              <div
                key={s.id}
                className="flex items-center justify-between rounded-xl border border-slate-800 bg-midnight-950/60 px-3 py-2 text-xs"
              >
                <button
                  type="button"
                  onClick={() => setSelectedId(s.id)}
                  className="truncate text-left font-medium text-slate-200 hover:text-cyan-300"
                >
                  {s.title}
                </button>
                <button
                  type="button"
                  onClick={async () => {
                    await nexoraApi.deleteSimulation(s.id);
                    queryClient.invalidateQueries({ queryKey: ["simulations"] });
                  }}
                  className="text-slate-500 hover:text-rose-400"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
          </div>
        </GlassCard>

        {/* Active Simulation Output */}
        <GlassCard className="lg:col-span-2">
          {isLoading ? (
            <LoadingSkeleton rows={5} />
          ) : !activeSim ? (
            <EmptyState
              title="No Simulation Selected"
              description="Configure assumptions and parameters on the left to compare Baseline, Optimistic, Conservative, and Stress scenarios."
            />
          ) : (
            <div className="space-y-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="font-display text-xl font-bold text-white">
                    {activeSim.title}
                  </h2>
                  <p className="text-xs text-slate-400">{activeSim.description}</p>
                </div>
                <button
                  type="button"
                  onClick={async () => {
                    const resp = await apiClient.get(
                      `/simulations/${activeSim.id}/export`,
                      { responseType: "blob" }
                    );
                    const url = URL.createObjectURL(
                      new Blob([resp.data], { type: "text/markdown" })
                    );
                    const link = document.createElement("a");
                    link.href = url;
                    link.download = `nexora-simulation-${activeSim.id.slice(0, 8)}.md`;
                    link.click();
                    URL.revokeObjectURL(url);
                  }}
                  className="nexora-btn-secondary py-1.5 px-3 text-xs"
                >
                  <Download className="h-3.5 w-3.5 text-cyan-400" />
                  Export Report
                </button>
              </div>

              <div className="flex items-start gap-2 rounded-xl border border-amber-500/30 bg-amber-950/25 p-3 text-xs text-amber-200">
                <AlertCircle className="h-4 w-4 shrink-0 text-amber-400 mt-0.5" />
                <span>{activeSim.uncertainty_note}</span>
              </div>

              {/* Chart */}
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="month" stroke="#64748b" fontSize={11} />
                    <YAxis stroke="#64748b" fontSize={11} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0b1122",
                        borderColor: "#1e293b",
                        borderRadius: "12px",
                      }}
                    />
                    <Legend />
                    <Line type="monotone" dataKey="optimistic" stroke="#22d3ee" strokeWidth={2} />
                    <Line type="monotone" dataKey="baseline" stroke="#3b82f6" strokeWidth={2} />
                    <Line type="monotone" dataKey="conservative" stroke="#a78bfa" strokeWidth={2} />
                    <Line type="monotone" dataKey="stress" stroke="#f43f5e" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>

              {/* Scenario Comparison Cards */}
              <div className="grid gap-3 sm:grid-cols-2">
                {activeSim.scenarios.map((sc) => (
                  <div
                    key={sc.id}
                    className="rounded-xl border border-slate-800 bg-midnight-950/70 p-3.5 text-xs"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-white">{sc.name}</span>
                      <span className="font-mono text-cyan-300">{sc.confidence_interval}</span>
                    </div>
                    <div className="mt-2 grid grid-cols-2 gap-1.5 text-slate-300">
                      <span>Ending: ${sc.deterministic_metrics.ending_value.toLocaleString()}</span>
                      <span>Net ROI: {sc.deterministic_metrics.net_roi_percent}%</span>
                      <span>Risk Score: {sc.risk_score}</span>
                      <span>Drawdown: {sc.deterministic_metrics.max_drawdown_percent}%</span>
                    </div>
                  </div>
                ))}
              </div>

              {activeSim.ai_analysis && (
                <div className="rounded-xl border border-slate-800 bg-midnight-950/70 p-4 text-xs">
                  <p className="font-mono uppercase tracking-wider text-violet-300 mb-1.5">
                    AI-Assisted Interpretation (Distinct from Deterministic Math)
                  </p>
                  <p className="whitespace-pre-wrap text-slate-300 leading-relaxed">
                    {activeSim.ai_analysis}
                  </p>
                </div>
              )}
            </div>
          )}
        </GlassCard>
      </div>
    </div>
  );
}
