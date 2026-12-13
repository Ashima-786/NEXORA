"""Future Lab simulation engine: deterministic math separated from AI interpretation."""

from typing import Any

from app.schemas.lab import SimulationParameters


def run_deterministic_scenarios(params: SimulationParameters) -> list[dict[str, Any]]:
    """Compute multi-scenario deterministic projections without LLM involvement."""
    variants = [
        {
            "name": "Baseline Projection",
            "scenario_type": "baseline",
            "growth_mult": 1.0,
            "cost_mult": 1.0,
            "volatility_mult": 1.0,
            "confidence_interval": f"±{round(params.volatility * 100)}%",
        },
        {
            "name": "Optimistic Acceleration",
            "scenario_type": "optimistic",
            "growth_mult": 1.45,
            "cost_mult": 0.92,
            "volatility_mult": 0.85,
            "confidence_interval": f"±{round(params.volatility * 85)}%",
        },
        {
            "name": "Conservative Guardrail",
            "scenario_type": "conservative",
            "growth_mult": 0.65,
            "cost_mult": 1.05,
            "volatility_mult": 1.1,
            "confidence_interval": f"±{round(params.volatility * 110)}%",
        },
        {
            "name": "Downside Stress Test",
            "scenario_type": "stress",
            "growth_mult": 0.25,
            "cost_mult": 1.25,
            "volatility_mult": 1.6,
            "confidence_interval": f"±{round(params.volatility * 160)}%",
        },
    ]

    scenarios: list[dict[str, Any]] = []
    for variant in variants:
        eff_growth = params.monthly_growth_rate * variant["growth_mult"] * (0.5 + params.adoption_rate)
        eff_cost = params.monthly_cost * variant["cost_mult"]
        eff_vol = min(0.95, params.volatility * variant["volatility_mult"])

        current_val = params.initial_value
        cumulative_cost = 0.0
        peak_val = current_val
        min_val = current_val
        time_series: list[dict[str, Any]] = []

        for month in range(1, params.horizon_months + 1):
            gross_gain = current_val * eff_growth
            current_val = max(0.0, current_val + gross_gain - eff_cost)
            cumulative_cost += eff_cost
            peak_val = max(peak_val, current_val)
            min_val = min(min_val, current_val)

            spread = current_val * eff_vol
            time_series.append(
                {
                    "month": f"M{month}",
                    "projected_value": round(current_val, 2),
                    "upper_bound": round(current_val + spread, 2),
                    "lower_bound": round(max(0.0, current_val - spread), 2),
                    "monthly_cost": round(eff_cost, 2),
                }
            )

        net_roi_pct = round(
            ((current_val - params.initial_value) / params.initial_value) * 100.0, 2
        )
        max_drawdown_pct = (
            round(((peak_val - min_val) / peak_val) * 100.0, 2) if peak_val > 0 else 0.0
        )
        risk_score = round(
            min(1.0, max(0.05, eff_vol * 0.65 + (max_drawdown_pct / 200.0))), 3
        )

        scenarios.append(
            {
                "name": variant["name"],
                "scenario_type": variant["scenario_type"],
                "parameters": {
                    "effective_monthly_growth_rate": round(eff_growth, 4),
                    "effective_monthly_cost": round(eff_cost, 2),
                    "effective_volatility": round(eff_vol, 4),
                    "horizon_months": params.horizon_months,
                },
                "deterministic_metrics": {
                    "ending_value": round(current_val, 2),
                    "net_roi_percent": net_roi_pct,
                    "cumulative_cost": round(cumulative_cost, 2),
                    "max_drawdown_percent": max_drawdown_pct,
                },
                "time_series": time_series,
                "risk_score": risk_score,
                "confidence_interval": variant["confidence_interval"],
            }
        )
    return scenarios
