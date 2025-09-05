import os
from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, Text, JSON, ForeignKey, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, ARRAY
import uuid
from datetime import datetime

# Check if we're using PostgreSQL or SQLite
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./trip_planner.db")
IS_POSTGRESQL = DATABASE_URL.startswith("postgresql://")

# Import pgvector only if using PostgreSQL
if IS_POSTGRESQL:
    try:
        from pgvector.sqlalchemy import Vector
    except ImportError:
        Vector = None
else:
    Vector = None

# Database-agnostic type helpers
def get_uuid_column():
    if IS_POSTGRESQL:
        return Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    else:
        return Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

def get_uuid_foreign_key(table_column):
    if IS_POSTGRESQL:
        return Column(UUID(as_uuid=True), ForeignKey(table_column), nullable=False)
    else:
        return Column(String(36), ForeignKey(table_column), nullable=False)

def get_uuid_foreign_key_nullable(table_column):
    if IS_POSTGRESQL:
        return Column(UUID(as_uuid=True), ForeignKey(table_column), nullable=True)
    else:
        return Column(String(36), ForeignKey(table_column), nullable=True)

def get_array_column(item_type, default=None):
    if IS_POSTGRESQL:
        return Column(ARRAY(item_type), default=default or [])
    else:
        # For SQLite, store as JSON string
        return Column(JSON, default=default or [])

def get_vector_column(dimensions):
    if IS_POSTGRESQL and Vector:
        return Column(Vector(dimensions))
    else:
        # For SQLite, store as JSON array
        return Column(JSON)

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    
    id = get_uuid_column()
    email = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    preferences = relationship("UserPreference", back_populates="user", uselist=False)
    trips = relationship("Trip", back_populates="user")
    bookings = relationship("Booking", back_populates="user", foreign_keys="[Booking.user_id]")

class UserPreference(Base):
    __tablename__ = "user_preferences"
    
    id = get_uuid_column()
    user_id = get_uuid_foreign_key("users.id")
    
    # Budget preferences
    min_budget = Column(Integer, nullable=False)
    max_budget = Column(Integer, nullable=False)
    default_currency = Column(String(3), default="USD")
    
    # Travel preferences
    preferred_accommodation_types = get_array_column(String, [])
    preferred_transportation = get_array_column(String, [])
    travel_pace = Column(String(50), default="moderate")
    group_size_preference = Column(Integer, default=1)
    
    # Personal preferences
    dietary_restrictions = get_array_column(String, [])
    accessibility_needs = get_array_column(String, [])
    activity_preferences = get_array_column(String, [])
    
    # Vector embedding for similarity search
    preference_embedding = get_vector_column(1536)  # OpenAI embedding dimension
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="preferences")
    
    # Index for vector similarity search (PostgreSQL only)
    if IS_POSTGRESQL:
        __table_args__ = (
            Index('ix_preference_embedding', 'preference_embedding', postgresql_using='ivfflat'),
        )

class Trip(Base):
    __tablename__ = "trips"
    
    id = get_uuid_column()
    user_id = get_uuid_foreign_key("users.id")
    
    # Trip details
    title = Column(String(255), nullable=False)
    description = Column(Text)
    origin = Column(JSON, nullable=False)  # {city, country, coordinates}
    destinations = Column(JSON, nullable=False)  # Array of destination objects
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    trip_type = Column(String(50), nullable=False)
    
    # Budget and travelers
    budget = Column(Integer, nullable=False)
    travelers = Column(Integer, default=1)
    
    # Status and metadata
    status = Column(String(50), default="planning")  # planning, confirmed, completed, cancelled
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="trips")
    itineraries = relationship("Itinerary", back_populates="trip")
    bookings = relationship("Booking", back_populates="trip")
    agent_logs = relationship("AgentLog", back_populates="trip")

class Itinerary(Base):
    __tablename__ = "itineraries"
    
    id = get_uuid_column()
    trip_id = get_uuid_foreign_key("trips.id")
    
    # Itinerary details
    title = Column(String(255), nullable=False)
    description = Column(Text)
    daily_itinerary = Column(JSON, nullable=False)  # Array of daily plans
    flights = Column(JSON, default=[])  # Array of flight details
    accommodations = Column(JSON, default=[])  # Array of accommodation details
    
    # Costs and scoring
    total_cost = Column(Float, nullable=False)
    cost_breakdown = Column(JSON, default={})
    confidence_score = Column(Float, default=0.0)
    feasibility_score = Column(Float, default=0.0)
    
    # Agent metadata
    created_by_agent = Column(String(100), nullable=False)
    agent_reasoning = Column(JSON, default={})
    
    # Status
    is_selected = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    trip = relationship("Trip", back_populates="itineraries")

class Booking(Base):
    __tablename__ = "bookings"
    
    id = get_uuid_column()
    user_id = get_uuid_foreign_key("users.id")
    trip_id = get_uuid_foreign_key("trips.id")
    itinerary_id = get_uuid_foreign_key_nullable("itineraries.id")
    
    # Booking details
    booking_type = Column(String(50), nullable=False)  # flight, hotel, activity, package
    external_booking_id = Column(String(255))  # ID from external booking system
    confirmation_number = Column(String(255))
    
    # Payment details
    total_amount = Column(Float, nullable=False)
    currency = Column(String(3), default="USD")
    payment_status = Column(String(50), default="pending")
    stripe_payment_intent_id = Column(String(255))
    
    # Booking data
    booking_details = Column(JSON, nullable=False)
    cancellation_policy = Column(Text)
    
    # Status and dates
    status = Column(String(50), default="pending")  # pending, confirmed, cancelled, completed
    booking_date = Column(DateTime, default=datetime.utcnow)
    service_date = Column(DateTime)
    
    # Human-in-the-loop
    requires_approval = Column(Boolean, default=True)
    approved_by = get_uuid_foreign_key_nullable("users.id")
    approved_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="bookings", foreign_keys=[user_id])
    approver = relationship("User", foreign_keys=[approved_by])
    trip = relationship("Trip", back_populates="bookings")

class Agent(Base):
    __tablename__ = "agents"
    
    id = get_uuid_column()
    agent_type = Column(String(100), nullable=False)  # personalization, planner, feasibility, etc.
    name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Configuration and capabilities
    config = Column(JSON, default={})
    capabilities = get_array_column(String, [])
    
    # Status and performance
    status = Column(String(50), default="idle")
    current_task = Column(String(255))
    performance_metrics = Column(JSON, default={})
    
    # Metadata
    version = Column(String(50), default="1.0.0")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_activity = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    logs = relationship("AgentLog", back_populates="agent")

class AgentLog(Base):
    __tablename__ = "agent_logs"
    
    id = get_uuid_column()
    agent_id = get_uuid_foreign_key("agents.id")
    trip_id = get_uuid_foreign_key_nullable("trips.id")
    user_id = get_uuid_foreign_key_nullable("users.id")
    
    # Log details
    action = Column(String(255), nullable=False)
    message = Column(Text)
    log_level = Column(String(20), default="INFO")
    
    # Data and context
    input_data = Column(JSON)
    output_data = Column(JSON)
    context = Column(JSON)
    
    # Execution details
    execution_time_ms = Column(Integer)
    success = Column(Boolean, default=True)
    error_message = Column(Text)
    stack_trace = Column(Text)
    
    # Metadata
    session_id = Column(String(255))
    correlation_id = Column(String(255))
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    agent = relationship("Agent", back_populates="logs")
    trip = relationship("Trip", back_populates="agent_logs")

class FlightMonitoring(Base):
    __tablename__ = "flight_monitoring"
    
    id = get_uuid_column()
    booking_id = get_uuid_foreign_key("bookings.id")
    
    # Flight details
    flight_number = Column(String(20), nullable=False)
    airline_code = Column(String(10), nullable=False)
    departure_airport = Column(String(10), nullable=False)
    arrival_airport = Column(String(10), nullable=False)
    
    # Scheduled times
    scheduled_departure = Column(DateTime, nullable=False)
    scheduled_arrival = Column(DateTime, nullable=False)
    
    # Actual times
    actual_departure = Column(DateTime)
    actual_arrival = Column(DateTime)
    
    # Status information
    status = Column(String(50), default="scheduled")
    delay_minutes = Column(Integer, default=0)
    gate = Column(String(10))
    terminal = Column(String(10))
    
    # Monitoring metadata
    last_checked = Column(DateTime, default=datetime.utcnow)
    check_frequency_minutes = Column(Integer, default=30)
    is_active = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class DisruptionEvent(Base):
    __tablename__ = "disruption_events"
    
    id = get_uuid_column()
    
    # Event details
    event_type = Column(String(100), nullable=False)  # flight_delay, weather, strike, etc.
    severity = Column(String(20), nullable=False)  # low, medium, high, critical
    title = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Affected entities
    affected_trips = get_array_column(String, [])
    affected_bookings = get_array_column(String, [])
    affected_locations = Column(JSON, default=[])
    
    # Response and resolution
    suggested_actions = Column(JSON, default=[])
    auto_rebooking_available = Column(Boolean, default=False)
    requires_user_approval = Column(Boolean, default=True)
    resolution_status = Column(String(50), default="open")
    
    # Timing
    event_start = Column(DateTime, nullable=False)
    event_end = Column(DateTime)
    detected_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime)
    
    # Metadata
    source = Column(String(100))  # aviationstack, openweather, manual, etc.
    external_id = Column(String(255))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# Create indexes for better performance
Index('ix_trips_user_id_status', Trip.user_id, Trip.status)
Index('ix_bookings_user_id_status', Booking.user_id, Booking.status)
Index('ix_agent_logs_timestamp', AgentLog.timestamp)
Index('ix_agent_logs_agent_id', AgentLog.agent_id)
Index('ix_flight_monitoring_flight_number', FlightMonitoring.flight_number)
Index('ix_disruption_events_severity', DisruptionEvent.severity, DisruptionEvent.resolution_status)