from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any, Union
from datetime import datetime, date
from enum import Enum

class TripType(str, Enum):
    LEISURE = "leisure"
    BUSINESS = "business"
    ADVENTURE = "adventure"
    ROMANTIC = "romantic"
    FAMILY = "family"
    SOLO = "solo"

class AccommodationType(str, Enum):
    HOTEL = "hotel"
    APARTMENT = "apartment"
    HOSTEL = "hostel"
    RESORT = "resort"
    BOUTIQUE = "boutique"

class TransportationType(str, Enum):
    FLIGHT = "flight"
    TRAIN = "train"
    CAR_RENTAL = "car_rental"
    BUS = "bus"

class BookingStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"

class AgentStatus(str, Enum):
    IDLE = "idle"
    WORKING = "working"
    WAITING_APPROVAL = "waiting_approval"
    ERROR = "error"

# User and Preferences Models
class UserPreferences(BaseModel):
    budget_range: tuple[int, int] = Field(..., description="Min and max budget in USD")
    preferred_accommodation: List[AccommodationType] = []
    preferred_transportation: List[TransportationType] = []
    dietary_restrictions: List[str] = []
    accessibility_needs: List[str] = []
    activity_preferences: List[str] = []
    travel_pace: str = Field(default="moderate", description="slow, moderate, fast")
    group_size: int = Field(default=1, ge=1, le=20)
    age_group: str = Field(default="adult", description="child, teen, adult, senior")

class UserProfile(BaseModel):
    user_id: str
    email: str
    name: str
    preferences: UserPreferences
    past_trips: List[str] = []
    created_at: datetime
    updated_at: datetime

# Trip Request Models
class Destination(BaseModel):
    city: str
    country: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    airport_code: Optional[str] = None

class TripRequest(BaseModel):
    user_id: str
    origin: Destination
    destinations: List[Destination]
    start_date: date
    end_date: date
    trip_type: TripType
    budget: int = Field(..., gt=0, description="Total budget in USD")
    travelers: int = Field(default=1, ge=1, le=20)
    preferences: Optional[UserPreferences] = None
    special_requirements: Optional[str] = None
    
    @validator('end_date')
    def end_date_after_start_date(cls, v, values):
        if 'start_date' in values and v <= values['start_date']:
            raise ValueError('End date must be after start date')
        return v

# Itinerary Models
class FlightDetails(BaseModel):
    airline: str
    flight_number: str
    departure_airport: str
    arrival_airport: str
    departure_time: datetime
    arrival_time: datetime
    duration: str
    price: float
    booking_class: str
    baggage_allowance: str

class AccommodationDetails(BaseModel):
    name: str
    type: AccommodationType
    address: str
    check_in: date
    check_out: date
    nights: int
    price_per_night: float
    total_price: float
    amenities: List[str]
    rating: float
    review_count: int

class ActivityDetails(BaseModel):
    name: str
    description: str
    location: str
    date: date
    start_time: Optional[str] = None
    duration: Optional[str] = None
    price: float
    category: str
    rating: Optional[float] = None
    booking_required: bool = False

class DayItinerary(BaseModel):
    date: date
    location: str
    activities: List[ActivityDetails]
    accommodation: Optional[AccommodationDetails] = None
    transportation: Optional[Dict[str, Any]] = None
    meals: List[Dict[str, Any]] = []
    estimated_cost: float

class TripItinerary(BaseModel):
    itinerary_id: str
    trip_request_id: str
    title: str
    description: str
    total_duration: int  # days
    daily_itinerary: List[DayItinerary]
    flights: List[FlightDetails]
    total_cost: float
    cost_breakdown: Dict[str, float]
    created_by_agent: str
    confidence_score: float = Field(ge=0, le=1)
    feasibility_score: float = Field(ge=0, le=1)

# Response Models
class TripResponse(BaseModel):
    request_id: str
    status: str
    proposed_itineraries: List[TripItinerary]
    agent_reasoning: Dict[str, str]
    processing_time: float
    warnings: List[str] = []
    next_steps: List[str] = []

# Agent Models
class AgentMessage(BaseModel):
    agent_id: str
    agent_type: str
    message: str
    timestamp: datetime
    data: Optional[Dict[str, Any]] = None

class AgentState(BaseModel):
    agent_id: str
    agent_type: str
    status: AgentStatus
    current_task: Optional[str] = None
    last_activity: datetime
    performance_metrics: Dict[str, float] = {}

# Booking Models
class BookingRequest(BaseModel):
    itinerary_id: str
    user_id: str
    selected_options: Dict[str, Any]
    payment_method: str
    billing_address: Dict[str, str]
    special_requests: Optional[str] = None

class BookingResponse(BaseModel):
    booking_id: str
    status: BookingStatus
    confirmation_number: Optional[str] = None
    payment_intent_id: Optional[str] = None
    total_amount: float
    requires_confirmation: bool
    booking_details: Dict[str, Any]
    cancellation_policy: str

# Monitoring Models
class FlightStatus(BaseModel):
    flight_number: str
    status: str  # on_time, delayed, cancelled, boarding, etc.
    scheduled_departure: datetime
    actual_departure: Optional[datetime] = None
    delay_minutes: Optional[int] = None
    gate: Optional[str] = None
    terminal: Optional[str] = None

class WeatherAlert(BaseModel):
    location: str
    alert_type: str
    severity: str
    description: str
    start_time: datetime
    end_time: Optional[datetime] = None
    impact_assessment: str

class DisruptionEvent(BaseModel):
    event_id: str
    type: str  # flight_delay, weather, strike, etc.
    affected_bookings: List[str]
    severity: str
    description: str
    suggested_actions: List[str]
    auto_rebooking_available: bool
    requires_user_approval: bool

# Audit Models
class AuditLog(BaseModel):
    log_id: str
    timestamp: datetime
    agent_id: str
    action: str
    details: Dict[str, Any]
    user_id: Optional[str] = None
    trip_id: Optional[str] = None
    success: bool
    error_message: Optional[str] = None

# API Response Models
class APIResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Any] = None
    errors: List[str] = []
    timestamp: datetime = Field(default_factory=datetime.now)

class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    per_page: int
    pages: int
    has_next: bool
    has_prev: bool