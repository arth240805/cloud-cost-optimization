# Import datetime for timestamp fields and SQLAlchemy for ORM model definitions
from datetime import datetime, date
from sqlalchemy import Column, Integer, Float, String, DateTime, Date, Text, ForeignKey, UniqueConstraint, Boolean, JSON
from sqlalchemy.orm import declarative_base, relationship

# Create the declarative base class that all ORM models will inherit from
Base = declarative_base()


# === MULTI-TENANCY MODELS ===

# Organization representing a tenant (company/account)
class Organization(Base):
    __tablename__ = "organizations"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text, default="")
    settings = Column(JSON, default=dict)  # JSON blob for org-level settings
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    # Relationships
    teams = relationship("Team", back_populates="organization", cascade="all, delete-orphan")
    users = relationship("User", back_populates="organization", cascade="all, delete-orphan")


# Team within an organization (e.g., Engineering, DevOps, Finance)
class Team(Base):
    __tablename__ = "teams"
    id = Column(Integer, primary_key=True, autoincrement=True)
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    # Relationships
    organization = relationship("Organization", back_populates="teams")
    users = relationship("User", back_populates="team")


# User model (replaces DEMO_USERS dict)
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, autoincrement=True)
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    name = Column(String(200), nullable=False)
    role = Column(String(50), nullable=False, default="viewer")  # super_admin, org_admin, team_lead, optimizer, viewer
    avatar = Column(String(10), default="👤")
    department = Column(String(100), default="")
    company = Column(String(200), default="")
    is_active = Column(Boolean, default=True)
    joined = Column(Date, default=date.today)
    last_login = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    # Relationships
    organization = relationship("Organization", back_populates="users")
    team = relationship("Team", back_populates="users")
    activities = relationship("UserActivity", back_populates="user", cascade="all, delete-orphan")


# User activity log
class UserActivity(Base):
    __tablename__ = "user_activities"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    action = Column(String(200), nullable=False)
    details = Column(Text, default="")
    timestamp = Column(DateTime, default=datetime.utcnow)
    # Relationship
    user = relationship("User", back_populates="activities")


# Granular permission assignments per role
class RolePermission(Base):
    __tablename__ = "role_permissions"
    id = Column(Integer, primary_key=True, autoincrement=True)
    role = Column(String(50), nullable=False, index=True)  # super_admin, org_admin, team_lead, optimizer, viewer
    resource_type = Column(String(100), nullable=False)  # costs, resources, users, teams, settings, recommendations
    action = Column(String(50), nullable=False)  # read, write, admin, approve
    created_at = Column(DateTime, default=datetime.utcnow)
    __table_args__ = (UniqueConstraint("role", "resource_type", "action", name="uq_role_permission"),)


# === EXISTING MODELS (updated with org_id for multi-tenancy) ===

# ORM model representing a cloud provider (e.g., AWS, Azure, GCP)
class Provider(Base):
    __tablename__ = "providers"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), unique=True, nullable=False)
    # One-to-many relationships to services and resources
    services = relationship("Service", back_populates="provider")
    resources = relationship("Resource", back_populates="provider_rel")


# ORM model representing a cloud service type (e.g., EC2, S3) linked to a provider
class Service(Base):
    __tablename__ = "services"
    id = Column(Integer, primary_key=True, autoincrement=True)
    provider_id = Column(Integer, ForeignKey("providers.id"), nullable=False)
    name = Column(String(100), nullable=False)
    family = Column(String(50))  # e.g., Compute, Storage, Database
    provider = relationship("Provider", back_populates="services")


# ORM model representing an individual cloud resource with utilization metrics
class Resource(Base):
    __tablename__ = "resources"
    id = Column(Integer, primary_key=True, autoincrement=True)
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)
    resource_id = Column(String(100), unique=True, nullable=False, index=True)
    provider_id = Column(Integer, ForeignKey("providers.id"), nullable=False)
    service_name = Column(String(100), nullable=False)
    family = Column(String(50))
    region = Column(String(50))
    environment = Column(String(50))  # Production, Staging, Development, QA
    department = Column(String(100))
    monthly_cost = Column(Float, default=0.0)
    cpu_utilization_pct = Column(Float, default=0.0)
    memory_utilization_pct = Column(Float, default=0.0)
    days_active = Column(Integer, default=0)
    status = Column(String(20))  # running, stopped, idle
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    provider_rel = relationship("Provider", back_populates="resources")
    # Multi-tenancy relationship
    organization = relationship("Organization")


# ORM model representing daily cost records per provider/service/region/environment
class DailyCost(Base):
    __tablename__ = "daily_costs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)
    date = Column(Date, nullable=False, index=True)
    provider = Column(String(50), nullable=False)
    service = Column(String(100), nullable=False)
    region = Column(String(50))
    environment = Column(String(50))
    department = Column(String(100))
    cost = Column(Float, nullable=False)
    usage_quantity = Column(Float, default=0.0)
    usage_unit = Column(String(50))  # hours, GB, requests, GB-months
    # Unique constraint prevents duplicate entries for the same combination
    __table_args__ = (UniqueConstraint("org_id", "date", "provider", "service", "region", "environment", name="uq_daily_cost"),)
    # Multi-tenancy relationship
    organization = relationship("Organization")


# ORM model representing detected cost anomalies with anomaly scores and detection method
class CostAnomaly(Base):
    __tablename__ = "cost_anomalies"
    id = Column(Integer, primary_key=True, autoincrement=True)
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)
    daily_cost_id = Column(Integer, ForeignKey("daily_costs.id"), nullable=True)
    date = Column(Date, nullable=False)
    provider = Column(String(50))
    service = Column(String(100))
    cost = Column(Float)
    expected_cost = Column(Float)
    anomaly_score = Column(Float)
    is_anomaly = Column(Integer, default=0)  # 0 = normal, 1 = anomaly
    method = Column(String(50))  # Which detection method flagged this (e.g., iforest, xgboost)
    detected_at = Column(DateTime, default=datetime.utcnow)
    organization = relationship("Organization")


# ORM model representing monthly cost forecasts with optional confidence bounds
class Forecast(Base):
    __tablename__ = "forecasts"
    id = Column(Integer, primary_key=True, autoincrement=True)
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)
    forecast_date = Column(Date, nullable=False)
    provider = Column(String(50))
    predicted_cost = Column(Float)
    lower_bound = Column(Float, nullable=True)
    upper_bound = Column(Float, nullable=True)
    model = Column(String(50), default="ensemble")  # Model used for this forecast
    created_at = Column(DateTime, default=datetime.utcnow)
    organization = relationship("Organization")


# ORM model representing cost optimization recommendations with savings estimates and AI confidence
class Recommendation(Base):
    __tablename__ = "recommendations"
    id = Column(Integer, primary_key=True, autoincrement=True)
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)
    title = Column(String(200), nullable=False)
    category = Column(String(100))  # e.g., Compute Rightsizing, Storage Optimization
    risk_level = Column(String(20))  # Low, Medium, High, Very Low
    description = Column(Text)
    potential_monthly_savings = Column(Float)
    potential_annual_savings = Column(Float)
    implementation_effort = Column(String(20))  # Low, Medium, High
    impact_score = Column(Float)  # 0.0 to 1.0
    affected_resources_count = Column(Integer)
    provider = Column(String(50))
    status = Column(String(20), default="pending")  # pending, in-progress, completed, dismissed
    ai_confidence = Column(Float)  # 0.0 to 1.0
    created_at = Column(DateTime, default=datetime.utcnow)
    organization = relationship("Organization")


# ORM model representing tag compliance data per resource at a given snapshot date
class TagCompliance(Base):
    __tablename__ = "tag_compliance"
    id = Column(Integer, primary_key=True, autoincrement=True)
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)
    resource_id = Column(String(100), nullable=False)
    provider = Column(String(50))
    service = Column(String(100))
    total_tags_required = Column(Integer)  # Total number of mandatory tags
    tags_compliant = Column(Integer)       # Number of tags that are properly set
    compliance_pct = Column(Float)         # Percentage of tags compliant
    missing_tags = Column(Text)            # Comma-separated list of missing tag names
    environment = Column(String(50))
    department = Column(String(100))
    snapshot_date = Column(Date, default=date.today)  # Date when compliance was checked
    organization = relationship("Organization")