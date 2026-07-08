# Import system modules for path management, typing for type hints, and pandas for data operations
import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from typing import Optional, Dict, Any
import pandas as pd
from AI.agent import get_agent, Tool
from app.data_generator import generate_daily_costs, generate_resource_inventory, generate_optimization_recommendations, generate_tag_compliance_data
from app.cost_analyzer import CostAnalyzer

# Module-level cached analyzer instance (lazy-loaded)
_analyzer = None

# Get or create the CostAnalyzer singleton with 365 days of synthetic data
def _get_analyzer():
    global _analyzer
    if _analyzer is None:
        _analyzer = CostAnalyzer(generate_daily_costs(365), generate_resource_inventory())
    return _analyzer

# Convenience accessors for the analyzer's data
def _get_costs():
    return _get_analyzer().daily_costs

def _get_resources():
    return _get_analyzer().resources

# Tool: Return a comprehensive cost summary with totals, averages, and savings potential
def tool_cost_summary():
    a = _get_analyzer()
    c = _get_costs()
    s = a.estimate_savings_potential()
    total = round(c["cost"].sum(), 2)
    monthly = round(c[c["date"] >= c["date"].max() - pd.Timedelta(days=30)]["cost"].sum(), 2)
    avg = round(c.groupby("date")["cost"].sum().mean(), 2)
    return (f"Cloud Cost Summary:\n"
            f"- Total Annual Cost: ${total:,.2f}\n"
            f"- Monthly Run Rate: ${monthly:,.2f}\n"
            f"- Average Daily Cost: ${avg:,.2f}\n"
            f"- Services: {int(c['service'].nunique())}\n"
            f"- Providers: {int(c['provider'].nunique())}\n"
            f"- Resources: {len(_get_resources())}\n"
            f"- Potential Annual Savings: ${s['annual_savings']:,.2f}\n"
            f"- Potential Monthly Savings: ${s['monthly_savings']:,.2f}")

# Tool: Return cost trend data for a specified number of days
def tool_cost_trend(days=30):
    c = _get_costs()
    cut = c["date"].max() - pd.Timedelta(days=days)
    trend = c[c["date"] >= cut].groupby("date")["cost"].sum()
    if trend.empty:
        return "No cost data available for the specified period."
    return (f"Cost Trend (last {days} days):\n"
            f"- Period: {trend.index.min()} to {trend.index.max()}\n"
            f"- Total: ${trend.sum():,.2f}\n"
            f"- Daily Avg: ${trend.mean():,.2f}\n"
            f"- Min: ${trend.min():,.2f}\n"
            f"- Max: ${trend.max():,.2f}")

# Tool: Return costs broken down by cloud provider
def tool_cost_by_provider():
    bp = _get_costs().groupby("provider").agg(total=("cost", "sum"), records=("cost", "count")).round(2)
    lines = ["Costs by Provider:"]
    lines += [f"- {p}: ${r['total']:,.2f} ({r['records']} records)" for p, r in bp.iterrows()]
    return "\n".join(lines)

# Tool: Return the top N most expensive services across all providers
def tool_top_services(limit=5):
    top = _get_costs().groupby(["provider", "service"])["cost"].sum().nlargest(limit)
    lines = [f"Top {limit} Services by Cost:"]
    lines += [f"- {p}/{s}: ${c:,.2f}" for (p, s), c in top.items()]
    return "\n".join(lines)

# Tool: Find idle resources (CPU < 5%) sorted by highest monthly cost
def tool_idle_resources():
    idle = _get_resources()[_get_resources()["cpu_utilization_pct"] < 5].sort_values("monthly_cost", ascending=False)
    if idle.empty:
        return "No idle resources found."
    lines = ["Idle Resources (CPU < 5%):"]
    lines += [f"- {r['resource_id']} ({r['provider']}/{r['service']}): ${r['monthly_cost']:.2f}/mo, CPU: {r['cpu_utilization_pct']}%"
              for _, r in idle.head(10).iterrows()]
    return "\n".join(lines)

# Tool: Detect and report cost anomalies using Isolation Forest
def tool_anomalies():
    try:
        df = _get_analyzer().detect_cost_anomalies_isolation_forest()
        ac = int(df["is_anomaly"].sum())
        total = len(df)
        return (f"Anomaly Detection Results:\n"
                f"- Total records analyzed: {total}\n"
                f"- Anomalies found: {ac}\n"
                f"- Anomaly rate: {round(ac / total * 100, 2) if total > 0 else 0}%\n"
                f"- Recent anomalies: {df[df['is_anomaly']].head(5).to_dict('records') if ac > 0 else 'None'}")
    except Exception as e:
        return f"Error detecting anomalies: {e}"

# Tool: Generate cost forecast for the specified number of months using XGBoost
def tool_forecast(months=3):
    try:
        from ml.forecaster import forecast_monthly_costs_xgb
        monthly = _get_costs().resample("M", on="date")["cost"].sum().reset_index()
        fc = forecast_monthly_costs_xgb(monthly, periods=months)
        if fc is None or fc.empty:
            return "Forecast data not available."
        total = round(fc["predicted_cost"].sum(), 2)
        avg = round(fc["predicted_cost"].mean(), 2)
        lines = [f"Cost Forecast (next {months} months):"]
        lines += [f"- {r['month']}: ${r['predicted_cost']:,.2f}" for _, r in fc.iterrows()]
        lines += [f"\nTotal forecast: ${total:,.2f}", f"Monthly average: ${avg:,.2f}"]
        return "\n".join(lines)
    except Exception as e:
        return f"Forecasting error: {e}"

# Tool: Return AI-powered optimization recommendations with savings estimates
def tool_recommendations():
    recs = generate_optimization_recommendations()
    if recs.empty:
        return "No recommendations available."
    tm = round(recs["potential_monthly_savings"].sum(), 2)
    ta = round(recs["potential_annual_savings"].sum(), 2)
    lines = ["Optimization Recommendations:"]
    lines += [f"- {r['title']} (Impact: {r['impact_score']}, Savings: ${r['potential_monthly_savings']:.2f}/mo)"
              for _, r in recs.head(5).iterrows()]
    lines += [f"\nTotal Potential Savings: ${tm:,.2f}/mo (${ta:,.2f}/yr)"]
    return "\n".join(lines)

# Tool: Return tag compliance status across all cloud providers
def tool_tag_compliance():
    tags = generate_tag_compliance_data()
    if tags.empty:
        return "No tag compliance data available."
    overall = round(tags["compliance_pct"].mean(), 1)
    lines = [f"Tag Compliance (Overall: {overall}%):"]
    lines += [f"- {p}: {round(tags[tags['provider'] == p]['compliance_pct'].mean(), 1)}% "
              f"({len(tags[tags['provider'] == p])} resources)" for p in tags["provider"].unique()]
    return "\n".join(lines)

# Tool: Analyze cloud cost wastage from idle and over-provisioned resources
def tool_wastage_analysis():
    try:
        waste = _get_analyzer().get_wastage_analysis()
        if waste.empty:
            return "No wastage data found."
        total = round(waste["monthly_wastage"].sum(), 2)
        lines = ["Wastage Analysis:"]
        lines += [f"- {r['resource_id']}: {r['issue']} (${r['monthly_wastage']:.2f}/mo)"
                  for _, r in waste.head(10).iterrows()]
        lines += [f"\nTotal monthly wastage: ${total:,.2f}"]
        return "\n".join(lines)
    except Exception as e:
        return f"Error in wastage analysis: {e}"

# Register all integration tools with the agent for use in the chatbot workflow
def register_all_tools():
    agent = get_agent()
    tools = [
        Tool("cost_summary", "Get an overview of cloud costs including total, monthly, daily averages, and savings potential", tool_cost_summary),
        Tool("cost_trend", "Get cost trends over a specified number of days", tool_cost_trend),
        Tool("cost_by_provider", "Get costs broken down by cloud provider (AWS, Azure, GCP)", tool_cost_by_provider),
        Tool("top_services", "Get the top services by cost across all providers", tool_top_services),
        Tool("idle_resources", "Find idle or underutilized cloud resources", tool_idle_resources),
        Tool("anomalies", "Detect and report cost anomalies", tool_anomalies),
        Tool("forecast", "Get cost forecast for future months", tool_forecast),
        Tool("recommendations", "Get AI-powered optimization recommendations", tool_recommendations),
        Tool("tag_compliance", "Get tag compliance status across providers", tool_tag_compliance),
        Tool("wastage_analysis", "Analyze cloud cost wastage and inefficiencies", tool_wastage_analysis),
    ]
    for tool in tools:
        agent.register_tool(tool)
    print(f"[Integration] Registered 10 tools with agent (Llama 3.2)")

# Initialize the integration by registering all tools (called during app startup)
def initialize_integration():
    register_all_tools()