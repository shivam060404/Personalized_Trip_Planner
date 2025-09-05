# Database package for PostgreSQL and vector database operations

from .models import (
    Base,
    User,
    UserPreference,
    Trip,
    Itinerary,
    Booking,
    Agent,
    AgentLog,
    FlightMonitoring,
    DisruptionEvent
)
from .config import (
    db_config,
    get_db_session,
    get_async_db_session,
    get_async_db_session_dependency,
    setup_database,
    test_database_connection,
    close_database_connections
)

__all__ = [
    # Models
    "Base",
    "User",
    "UserPreference",
    "Trip",
    "Itinerary",
    "Booking",
    "Agent",
    "AgentLog",
    "FlightMonitoring",
    "DisruptionEvent",
    
    # Database configuration
    "db_config",
    "get_db_session",
    "get_async_db_session",
    "get_async_db_session_dependency",
    "setup_database",
    "test_database_connection",
    "close_database_connections"
]