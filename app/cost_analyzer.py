# Import pandas for DataFrame operations and numpy for numerical computations
import pandas as pd, numpy as np
from datetime import datetime, timedelta
import warnings; warnings.filterwarnings('ignore')

# Core analysis engine that orchestrates cost analysis, anomaly detection, forecasting, and optimization
class CostAnalyzer:
    # Initialize with daily cost data and optional resource inventory DataFrame
    def __init__(self, daily_costs_df=None, resource_df=None, org_id=None):
        self.daily_costs = daily_costs_df
        self.resources = resource_df
        self.org_id = org_id  # Optional organization ID for multi-tenancy

    # Lazy-load the ML forecasting module to avoid circular imports
    def _get_forecaster(self):
        from ml.forecaster import fast_forecast
        return fast_forecast

    # Lazy-load the ML anomaly detection module
    def _get_anomaly(self):
        from ml.anomaly import detect_iforest
        return detect_iforest

    # Lazy-load the ML clustering modules (KMeans and XGBoost importance)
    def _get_clustering(self):
        from ml.clustering import cluster_kmeans, cluster_xgb_importance
        return cluster_kmeans, cluster_xgb_importance

    # Detect cost anomalies using Isolation Forest algorithm with configurable contamination rate
    def detect_cost_anomalies_isolation_forest(self, contamination=0.05):
        return self._get_anomaly()(self.daily_costs, contamination)

    # Ensemble anomaly detection (currently wraps Isolation Forest for extensibility)
    def detect_anomalies_ensemble(self, contamination=0.05):
        return self.detect_cost_anomalies_isolation_forest(contamination)

    # Forecast future monthly costs for a specified number of periods (months)
    def forecast_monthly_costs(self, periods=6):
        return self._get_forecaster()(self.daily_costs, periods)

    # Generate rightsizing recommendations based on CPU and memory utilization thresholds
    def get_rightsizing_recommendations(self):
        if self.resources is None:
            return pd.DataFrame()
        recs = []
        # Iterate through resources and classify based on utilization levels
        for _, r in self.resources.iterrows():
            # Critical: resources with CPU < 5% are considered idle and should be stopped/terminated
            if r["cpu_utilization_pct"] < 5:
                recs.append({
                    **r.to_dict(), "recommended_action": "Stop/Terminate (idle)",
                    "estimated_monthly_savings": r["monthly_cost"], "priority": "Critical"
                })
            # High/Medium: resources with low CPU (<20%) and low memory (<30%) can be downsized
            elif r["cpu_utilization_pct"] < 20 and r["memory_utilization_pct"] < 30:
                recs.append({
                    **r.to_dict(), "recommended_action": "Downsize instance type",
                    "estimated_monthly_savings": round(r["monthly_cost"] * 0.5, 2),
                    "priority": "High" if r["monthly_cost"] > 1000 else "Medium"
                })

        df = pd.DataFrame(recs)
        # Rename columns for clarity in the recommendations output
        if not df.empty:
            df = df.rename(columns={
                "cpu_utilization_pct": "cpu_utilization",
                "memory_utilization_pct": "memory_utilization",
                "monthly_cost": "current_monthly_cost"
            })
        # Sort by highest estimated savings first
        return df.sort_values("estimated_monthly_savings", ascending=False) if not df.empty else df

    # Summarize tag compliance data grouped by cloud provider
    def get_tag_compliance_summary(self, tag_df):
        if tag_df is None or tag_df.empty:
            return pd.DataFrame()
        # Aggregate metrics: total resources, average compliance, fully compliant count, non-compliant count
        s = tag_df.groupby("provider").agg(
            total_resources=("resource_id", "count"),
            avg_compliance=("compliance_pct", "mean"),
            fully_compliant=("compliance_pct", lambda x: (x == 100).sum()),
            non_compliant=("compliance_pct", lambda x: (x < 100).sum())
        ).reset_index()
        s["avg_compliance"] = s["avg_compliance"].round(1)
        s["compliance_rate"] = (s["fully_compliant"] / s["total_resources"] * 100).round(1)
        return s

    # Analyze cost wastage by identifying idle and over-provisioned resources
    def get_wastage_analysis(self):
        if self.resources is None:
            return pd.DataFrame()
        items = []
        # Idle resources (CPU < 5%): full monthly cost is considered wastage
        for _, r in self.resources[self.resources["cpu_utilization_pct"] < 5].iterrows():
            items.append({
                "resource_id": r["resource_id"], "provider": r["provider"],
                "service": r["service"], "issue": "Idle resource (CPU < 5%)",
                "monthly_wastage": r["monthly_cost"],
                "annual_wastage": r["monthly_cost"] * 12
            })
        # Over-provisioned resources (CPU 5-20%): 40% of cost is estimated wastage
        for _, r in self.resources[
            (self.resources["cpu_utilization_pct"] >= 5) &
            (self.resources["cpu_utilization_pct"] < 20)
        ].iterrows():
            items.append({
                "resource_id": r["resource_id"], "provider": r["provider"],
                "service": r["service"], "issue": "Over-provisioned (CPU 5-20%)",
                "monthly_wastage": round(r["monthly_cost"] * 0.4, 2),
                "annual_wastage": round(r["monthly_cost"] * 0.4 * 12, 2)
            })
        return pd.DataFrame(items).sort_values("monthly_wastage", ascending=False) if items else pd.DataFrame()

    # Cluster services by cost patterns to identify optimization opportunities
    def cluster_services_for_optimization(self):
        if self.daily_costs is None:
            return pd.DataFrame()
        kmeans, xgb_imp = self._get_clustering()
        # Aggregate costs by provider and service for clustering features
        agg = self.daily_costs.groupby(["provider", "service"]).agg(
            total_cost=("cost", "sum"),
            avg_daily_cost=("cost", "mean"),
            cost_volatility=("cost", "std"),
            days_active=("date", "nunique")
        ).reset_index()
        # Try XGBoost-based importance first, fall back to KMeans clustering
        try:
            return xgb_imp(self.daily_costs)
        except:
            return kmeans(agg, n_clusters=4)

    # Estimate total savings potential from rightsizing, idle resources, and storage optimization
    def estimate_savings_potential(self):
        savings = {}
        # Savings from rightsizing recommendations (downsizing/stopping underutilized resources)
        recs = self.get_rightsizing_recommendations()
        if not recs.empty:
            savings["rightsizing"] = recs["estimated_monthly_savings"].sum()
        # Savings from completely idle resources (CPU < 5%)
        if self.resources is not None:
            savings["idle_resources"] = self.resources[
                self.resources["cpu_utilization_pct"] < 5
            ]["monthly_cost"].sum()
            # Estimated 30% savings from storage optimization
            try:
                has_family = "family" in self.resources.columns
            except (KeyError, AttributeError, TypeError):
                has_family = False
            if has_family:
                st = self.resources[self.resources["family"] == "Storage"]
                savings["storage_optimization"] = st["monthly_cost"].sum() * 0.3
            else:
                # Infer storage services from the service column if family is not available
                storage_keywords = ["storage", "s3", "blob", "disk", "ebs"]
                try:
                    has_service = "service" in self.resources.columns
                except (KeyError, AttributeError, TypeError):
                    has_service = False
                if has_service:
                    mask = self.resources["service"].str.lower().str.contains(
                        "|".join(storage_keywords), na=False
                    )
                    st = self.resources[mask]
                    savings["storage_optimization"] = st["monthly_cost"].sum() * 0.3
                else:
                    savings["storage_optimization"] = 0.0
        # Calculate total and return breakdown with monthly and annual projections
        total = sum(savings.values())
        return {
            "monthly_savings": round(total, 2),
            "annual_savings": round(total * 12, 2),
            "breakdown": {k: round(v, 2) for k, v in savings.items()}
        }