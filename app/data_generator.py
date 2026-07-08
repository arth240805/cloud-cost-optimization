# Import pandas for DataFrame operations and numpy for numerical computations (random generation, math)
import pandas as pd, numpy as np
from datetime import datetime, timedelta

# Set a fixed random seed for reproducible synthetic data generation
np.random.seed(42)

# Define the supported cloud providers, their regions, services, environments, and departments
PROVIDERS = ["AWS", "Azure", "GCP"]
REGIONS = {p: [f"{p}-region-{i}" for i in range(1, 6)] for p in PROVIDERS}
SERVICES = {
    "AWS": ["EC2", "S3", "RDS", "Lambda", "ELB", "CloudFront", "NAT Gateway", "EBS", "Redshift", "ECS"],
    "Azure": ["Virtual Machines", "Blob Storage", "SQL Database", "Functions", "Load Balancer", "CDN", "VPN Gateway", "Managed Disks", "Synapse", "AKS"],
    "GCP": ["Compute Engine", "Cloud Storage", "Cloud SQL", "Cloud Functions", "Cloud Load Balancing", "Cloud CDN", "Cloud NAT", "Persistent Disk", "BigQuery", "GKE"]
}
ENVIRONMENTS = ["Production", "Staging", "Development", "QA"]
DEPARTMENTS = ["Engineering", "Data Science", "DevOps", "Marketing", "Finance", "HR", "Sales"]

# Generate synthetic daily cost data for all providers over a given number of days
def generate_daily_costs(days=180):
    # Create a list of dates going back from today by the specified number of days
    base = datetime.now() - timedelta(days=days)
    dates = [base + timedelta(days=d) for d in range(days)]
    day_nums = np.arange(days)

    # Seasonal factor: sinusoidal variation over a 365-day cycle to simulate yearly patterns
    sf = 1 + 0.3 * np.sin(2 * np.pi * day_nums / 365)
    # Weekend factor: lower costs on weekends (Saturday/Sunday = 0.6, weekdays = 1.0)
    wf = np.array([1.0 if d.weekday() < 5 else 0.6 for d in dates])
    # Trend factor: slight upward trend over time (15% increase over the full range)
    tf = 1 + 0.15 * (day_nums / days)

    records = []
    # For each date, generate cost entries across providers with random services and regions
    for d_idx, date in enumerate(dates):
        factor = sf[d_idx] * wf[d_idx] * tf[d_idx]
        for p in PROVIDERS:
            base_cost = np.random.uniform(500, 2000) * factor
            # Randomly select 3-7 services for this provider on this date
            for s in np.random.choice(SERVICES[p], np.random.randint(3, 8), replace=False):
                records.append((
                    date, p, s, np.random.choice(REGIONS[p]),
                    np.random.choice(ENVIRONMENTS), np.random.choice(DEPARTMENTS),
                    round(base_cost * np.random.uniform(0.05, 0.4), 2),  # Cost allocated to this service
                    round(np.random.uniform(100, 10000), 2),            # Usage quantity
                    np.random.choice(["hours", "GB", "requests", "GB-months"])  # Unit of measurement
                ))

    # Return as a DataFrame with descriptive column names
    return pd.DataFrame(records, columns=[
        "date", "provider", "service", "region", "environment",
        "department", "cost", "usage_quantity", "usage_unit"
    ])

# Generate a synthetic inventory of cloud resources with utilization metrics and status
def generate_resource_inventory():
    resources = []
    types = {
        "EC2": "Compute", "S3": "Storage", "RDS": "Database", "Lambda": "Compute",
        "Virtual Machines": "Compute", "Blob Storage": "Storage",
        "Compute Engine": "Compute", "Cloud Storage": "Storage"
    }

    # For each provider and matching service type, create random resources
    for p in PROVIDERS:
        for s, f in types.items():
            if s in SERVICES.get(p, []):
                for i in range(np.random.randint(5, 50)):
                    resources.append({
                        "resource_id": f"{p[:2].lower()}-{s[:3].lower()}-{i+1:04d}",
                        "provider": p, "service": s, "family": f,
                        "region": np.random.choice(REGIONS[p]),
                        "environment": np.random.choice(ENVIRONMENTS),
                        "department": np.random.choice(DEPARTMENTS),
                        "monthly_cost": round(np.random.uniform(10, 5000), 2),
                        "cpu_utilization_pct": round(np.random.uniform(5, 95), 1),
                        "memory_utilization_pct": round(np.random.uniform(10, 90), 1),
                        "days_active": np.random.randint(1, 365),
                        "status": np.random.choice(["running", "stopped", "idle"])
                    })
    return pd.DataFrame(resources)

# Generate synthetic optimization recommendations with savings estimates and confidence scores
def generate_optimization_recommendations():
    items = [
        ("Rightsize Over-provisioned Instances", "Compute Rightsizing", "Low", lambda: np.random.uniform(5000, 50000)),
        ("Delete Orphaned Resources", "Resource Cleanup", "Very Low", lambda: np.random.uniform(1000, 15000)),
        ("Implement Storage Lifecycle Policies", "Storage Optimization", "Low", lambda: np.random.uniform(2000, 25000)),
        ("Purchase Reserved Instances", "Commitment Discounts", "Medium", lambda: np.random.uniform(10000, 100000)),
        ("Stop Idle Instances Off-Hours", "Scheduling", "Low", lambda: np.random.uniform(3000, 30000)),
        ("Migrate Cold Data to Lower Tiers", "Storage Optimization", "Very Low", lambda: np.random.uniform(4000, 35000)),
        ("Consolidate NAT Gateways", "Network Optimization", "Medium", lambda: np.random.uniform(1500, 12000)),
        ("Downsize Over-provisioned Databases", "Database Optimization", "Medium", lambda: np.random.uniform(3000, 40000)),
        ("Enable Auto-Scaling", "Auto-Scaling", "Low", lambda: np.random.uniform(5000, 45000)),
        ("Optimize Data Transfer Costs", "Network Optimization", "Low", lambda: np.random.uniform(2000, 20000))
    ]

    data = []
    for t, c, r, sv_fn in items:
        sv = sv_fn()  # Random savings amount within the predefined range
        cnt = np.random.randint(3, 50)  # Random number of affected resources
        data.append({
            "title": t, "category": c, "risk_level": r,
            "description": f"{t} - {cnt} resources affected.",
            "potential_monthly_savings": round(sv, 2),
            "potential_annual_savings": round(sv * 12, 2),
            "implementation_effort": np.random.choice(["Low", "Medium", "High"]),
            "impact_score": round(np.random.uniform(0.3, 1.0), 2),
            "affected_resources_count": cnt,
            "provider": np.random.choice(PROVIDERS),
            "status": np.random.choice(["pending", "in-progress", "completed", "dismissed"]),
            "ai_confidence": round(np.random.uniform(0.75, 0.99), 3)
        })
    return pd.DataFrame(data)

# Generate synthetic tag compliance data to show which resources are missing required tags
def generate_tag_compliance_data():
    tags = ["cost_center", "environment", "department", "owner", "project"]
    data = []
    for p in PROVIDERS:
        for _ in range(np.random.randint(100, 500)):
            # Randomly determine which tags are missing (15% probability per tag)
            missing = [t for t in tags if np.random.random() < 0.15]
            data.append({
                "resource_id": f"{p[:2].lower()}-res-{np.random.randint(1000, 9999)}",
                "provider": p, "service": np.random.choice(SERVICES[p]),
                "total_tags_required": len(tags),
                "tags_compliant": len(tags) - len(missing),
                "compliance_pct": round((len(tags) - len(missing)) / len(tags) * 100, 1),
                "missing_tags": ", ".join(missing) if missing else "None",
                "environment": np.random.choice(ENVIRONMENTS),
                "department": np.random.choice(DEPARTMENTS)
            })
    return pd.DataFrame(data)