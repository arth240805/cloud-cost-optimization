# Import Plotly Express for high-level charts, Plotly Graph Objects for custom figures, and pandas/numpy for data handling
import plotly.express as px, plotly.graph_objects as go, pandas as pd, numpy as np

# Color mapping for cloud providers (AWS=Orange, Azure=Blue, GCP=Google Blue)
PCOLORS = {"AWS": "#FF9900", "Azure": "#0078D4", "GCP": "#4285F4"}
# Extended color palette for categorical charts (e.g., services, clusters)
CCOLORS = px.colors.qualitative.Set3 + px.colors.qualitative.Pastel

# Apply a consistent light-themed layout to any Plotly figure
def _layout(fig, title, h):
    fig.update_layout(
        title=title, height=h, template="plotly_white",
        margin=dict(l=20, r=20, t=40, b=20), font=dict(size=12),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)"
    )
    fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor="rgba(255,255,255,0.1)")
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor="rgba(255,255,255,0.1)")
    return fig

# Create a multi-line time series chart showing cost trends over dates, grouped by a column (e.g., provider)
def create_cost_trend(df, dc="date", vc="cost", gc="provider", title="Daily Cost Trend", height=500):
    fig = px.line(df, x=dc, y=vc, color=gc, title=title, color_discrete_map=PCOLORS, template="plotly_white")
    return fig.update_layout(
        height=height, hovermode="x unified", xaxis_title="Date", yaxis_title="Cost ($)",
        margin=dict(l=20, r=20, t=40, b=20),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)"
    )

# Create an animated bar chart showing cumulative cost growth day-by-day for each provider
def create_animated_cost_trend(df, title="Animated Cost Trend (Day by Day)", height=500):
    df = df.sort_values(["provider", "date"]).copy()
    df["date_str"] = df["date"].astype(str)
    df["cumulative_cost"] = df.groupby("provider")["cost"].cumsum()
    fig = px.bar(
        df, x="provider", y="cumulative_cost", color="provider",
        animation_frame="date_str", animation_group="provider",
        range_y=[0, df["cumulative_cost"].max() * 1.1],
        title=title, color_discrete_map=PCOLORS, template="plotly_white",
        labels={"cumulative_cost": "Cumulative Cost ($)", "provider": ""}
    )
    fig.update_layout(
        height=height, showlegend=False,
        margin=dict(l=20, r=20, t=40, b=20),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        updatemenus=[dict(
            type="buttons", showactive=False,
            buttons=[
                dict(label="▶ Play", method="animate", args=[None, {
                    "frame": {"duration": 100, "redraw": True},
                    "transition": {"duration": 50, "easing": "cubic-in-out"},
                    "fromcurrent": True
                }]),
                dict(label="⏸ Pause", method="animate", args=[[None], {
                    "frame": {"duration": 0, "redraw": False},
                    "mode": "immediate", "transition": {"duration": 0}
                }])
            ], x=0.1, y=1.15, xanchor="left"
        )]
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor="rgba(255,255,255,0.1)")
    for frame in fig.frames:
        frame.layout.update(transition={"duration": 100, "easing": "cubic-in-out"})
    return fig

# Create an animated horizontal bar race showing monthly cost rankings by provider over time
def create_animated_bar_race(df, title="Monthly Cost Bar Race by Provider", height=500):
    m = df.copy()
    m["month"] = m["date"].dt.to_period("M").astype(str)
    m = m.groupby(["month", "provider"])["cost"].sum().reset_index().sort_values(["month", "cost"])
    fig = px.bar(
        m, x="cost", y="provider", color="provider", orientation="h",
        animation_frame="month", animation_group="provider",
        range_x=[0, m["cost"].max() * 1.15],
        title=title, color_discrete_map=PCOLORS, template="plotly_white",
        labels={"cost": "Monthly Cost ($)", "provider": ""}
    )
    fig.update_layout(
        height=height, showlegend=False,
        margin=dict(l=20, r=20, t=40, b=20),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(showgrid=True, gridwidth=1, gridcolor="rgba(255,255,255,0.1)"),
        yaxis=dict(showgrid=False),
        updatemenus=[dict(
            type="buttons", showactive=False,
            buttons=[
                dict(label="▶ Play", method="animate", args=[None, {
                    "frame": {"duration": 500, "redraw": True},
                    "transition": {"duration": 200, "easing": "cubic-in-out"},
                    "fromcurrent": True
                }]),
                dict(label="⏸ Pause", method="animate", args=[[None], {
                    "frame": {"duration": 0, "redraw": False},
                    "mode": "immediate", "transition": {"duration": 0}
                }])
            ], x=0.1, y=1.1, xanchor="left"
        )]
    )
    return fig

# Create a donut/ring pie chart showing cost distribution (e.g., by provider)
def create_cost_breakdown_pie(df, v="cost", n="provider", title="Cost Distribution", height=400):
    fig = px.pie(df, values=v, names=n, title=title, color_discrete_map=PCOLORS, template="plotly_white", hole=0.4)
    fig.update_traces(
        textposition="inside", textinfo="percent+label",
        hovertemplate="<b>%{label}</b><br>Cost: $%{value:,.2f}<br>%{percent}<extra></extra>",
        marker=dict(line=dict(color='rgba(255,255,255,0.3)', width=2))
    )
    return fig.update_layout(
        height=height, margin=dict(l=20, r=20, t=40, b=20),
        showlegend=False, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)"
    )

# Create a generic bar chart (vertical or horizontal) with optional color grouping
def create_bar_chart(df, x_col, y_col, color_col=None, title="", height=400, o="v"):
    fig = px.bar(
        df, x=(y_col if o == "h" else x_col),
        y=(x_col if o == "h" else y_col),
        color=color_col, title=title, orientation=o,
        color_discrete_sequence=CCOLORS, template="plotly_white"
    )
    fig.update_traces(marker=dict(line=dict(color='rgba(255,255,255,0.2)', width=1)))
    return fig.update_layout(
        height=height, margin=dict(l=20, r=20, t=40, b=20),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)"
    )

# Create a combined chart showing historical cost line + forecasted cost bars
def create_forecast_chart(hist, forecast, title="Cost Forecast", height=500):
    fig = go.Figure()
    # Historical data as a green line
    fig.add_trace(go.Scatter(
        x=hist["date"], y=hist["cost"], mode="lines", name="Historical",
        line=dict(color="#4CAF50", width=2),
        hovertemplate="<b>%{x}</b><br>Actual: $%{y:,.2f}<extra></extra>"
    ))
    # Forecasted data as orange bars
    fig.add_trace(go.Bar(
        x=forecast["month"], y=forecast["predicted_cost"], name="Forecast",
        marker_color="#FF9800", opacity=0.8,
        hovertemplate="<b>%{x}</b><br>Predicted: $%{y:,.2f}<extra></extra>"
    ))
    return fig.update_layout(
        title=title, height=height, template="plotly_white",
        hovermode="x unified", margin=dict(l=20, r=20, t=40, b=20),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)"
    )

# Create an anomaly detection chart showing normal points, anomalies (red X markers), and expected cost line
def create_anomaly_chart(anomaly_df, title="Anomaly Detection", height=500):
    fig = go.Figure()
    n = anomaly_df[~anomaly_df["is_anomaly"]]  # Normal data points
    a = anomaly_df[anomaly_df["is_anomaly"]]   # Anomalous data points

    # Normal cost trend line with markers
    fig.add_trace(go.Scatter(
        x=n["date"], y=n["total_cost"], mode="markers+lines", name="Normal",
        line=dict(color="#4CAF50", width=1, dash="dot"),
        marker=dict(size=5, color="#4CAF50")
    ))
    # Anomaly points highlighted with red X markers and deviation info
    fig.add_trace(go.Scatter(
        x=a["date"], y=a["total_cost"], mode="markers", name="Anomaly",
        marker=dict(size=12, color="#FF4444", symbol="x", line=dict(width=2, color="white")),
        customdata=a["deviation_pct"],
        hovertemplate="<b>⚠️ ANOMALY</b><br>Date: %{x}<br>Cost: $%{y:,.2f}<br>Deviation: %{customdata:.1f}%<extra></extra>"
    ))
    # Expected (baseline) cost line
    fig.add_trace(go.Scatter(
        x=anomaly_df["date"], y=anomaly_df["expected_cost"], mode="lines", name="Expected",
        line=dict(color="#FF9800", width=2, dash="dash")
    ))
    return fig.update_layout(
        title=title, height=height, template="plotly_white",
        hovermode="x unified", margin=dict(l=20, r=20, t=40, b=20),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)"
    )

# Create a grouped bar chart comparing monthly costs across multiple cloud providers
def create_multi_cloud_comparison(df, title="Multi-Cloud Comparison", height=400):
    m = df.copy()
    m["month"] = m["date"].dt.to_period("M").astype(str)
    m = m.groupby(["month", "provider"])["cost"].sum().reset_index()
    fig = px.bar(
        m, x="month", y="cost", color="provider", title=title,
        barmode="group", color_discrete_map=PCOLORS, template="plotly_white"
    )
    return fig.update_layout(
        height=height, margin=dict(l=20, r=20, t=40, b=20),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)"
    )

# Create a stacked bar chart showing cost distribution across environments (Prod, Staging, Dev, QA)
def create_environment_cost_chart(df, title="Cost by Environment", height=400):
    e = df.groupby(["environment", "provider"])["cost"].sum().reset_index()
    fig = px.bar(
        e, x="environment", y="cost", color="provider", title=title,
        barmode="stack", color_discrete_map=PCOLORS, template="plotly_white",
        category_orders={"environment": ["Production", "Staging", "Development", "QA"]}
    )
    return fig.update_layout(
        height=height, margin=dict(l=20, r=20, t=40, b=20),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)"
    )

# Create a scatter plot of CPU vs Memory utilization with bubble size = monthly cost
# Includes threshold lines to identify over-provisioned vs optimized resources
def create_utilization_scatter(resource_df, title="Resource Utilization", height=500):
    # Determine the appropriate size column: prefer 'cost' for daily data, 'monthly_cost' for inventory data
    size_col = "cost" if "cost" in resource_df.columns else "monthly_cost" if "monthly_cost" in resource_df.columns else None
    fig = px.scatter(
        resource_df, x="cpu_utilization_pct", y="memory_utilization_pct",
        size=size_col, color="provider", hover_name="instance_type",
        color_discrete_map=PCOLORS, template="plotly_white",
        labels={"cpu_utilization_pct": "CPU (%)", "memory_utilization_pct": "Memory (%)"}
    )
    # Threshold lines: CPU < 20% and Memory < 30% indicates over-provisioned
    fig.add_hline(y=30, line_dash="dash", line_color="gray", opacity=0.5)
    fig.add_vline(x=20, line_dash="dash", line_color="gray", opacity=0.5)
    fig.add_annotation(x=10, y=85, text="Over-provisioned", showarrow=False, font=dict(color="red", size=10))
    fig.add_annotation(x=60, y=85, text="Optimized", showarrow=False, font=dict(color="green", size=10))
    return fig.update_layout(
        height=height, margin=dict(l=20, r=20, t=40, b=20),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)"
    )

# Create a waterfall chart showing the breakdown of potential savings by category
def create_savings_waterfall(savings_breakdown, title="Savings Breakdown", height=400):
    cats = [c.replace("_", " ").title() for c in savings_breakdown.keys()]
    vals = list(savings_breakdown.values())
    fig = go.Figure(go.Waterfall(
        name="Savings", orientation="v", measure=["relative"] * len(cats),
        x=cats, y=vals, text=[f"${v:,.0f}" for v in vals], textposition="outside",
        connector={"line": {"color": "rgb(63, 63, 63)"}},
        decreasing={"marker": {"color": "#FF4444"}},
        increasing={"marker": {"color": "#4CAF50"}}
    ))
    return fig.update_layout(
        title=title, height=height, template="plotly_white",
        margin=dict(l=20, r=20, t=40, b=20),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)"
    )

# Create a scatter plot of service clusters based on total cost, volatility, and days active
def create_service_cluster_chart(cluster_df, title="Service Clustering", height=500):
    fig = px.scatter(
        cluster_df, x="total_cost", y="cost_volatility",
        color="cluster_label", size="days_active", hover_name="service",
        color_discrete_sequence=CCOLORS, template="plotly_white",
        labels={"total_cost": "Total Cost ($)", "cost_volatility": "Volatility"}
    )
    fig.update_xaxes(type="log")  # Log scale for better visualization of cost ranges
    return fig.update_layout(
        height=height, margin=dict(l=20, r=20, t=40, b=20),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)"
    )