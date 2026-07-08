# Import os for environment variables and SQLAlchemy for database engine and session management
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from .models import Base

# Database connection URL from environment variable, default to SQLite for demo/easy setup
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///cloud_optimizer.db")

# Module-level cache for engine and session factory (singleton pattern)
_engine = None
_Session = None

# Get or create the SQLAlchemy database engine with connection pooling
def get_engine():
    global _engine
    if _engine is None:
        # SQLite needs check_same_thread=False for multi-threaded access
        connect_args = {}
        if DATABASE_URL.startswith("sqlite"):
            connect_args["check_same_thread"] = False
        _engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args=connect_args)
    return _engine

# Get or create a scoped database session (thread-safe)
def get_session():
    global _Session
    if _Session is None:
        _Session = scoped_session(sessionmaker(bind=get_engine()))
    return _Session()

# Initialize the database by creating all tables defined in the ORM models
def init_db():
    Base.metadata.create_all(bind=get_engine())

# Drop all tables (useful for testing/reset)
def drop_all():
    Base.metadata.drop_all(bind=get_engine())

# Close the database session and dispose of the engine (cleanup)
def close_db():
    global _engine, _Session
    if _Session:
        _Session.remove()
        _Session = None
    if _engine:
        _engine.dispose()
        _engine = None