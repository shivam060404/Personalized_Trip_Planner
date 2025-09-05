export interface TripPlanRequest {
  destination: string;
  start_date: string;
  end_date: string;
  travelers: number;
  budget: number;
  preferences?: string;
  travel_style: string;
  accommodation_type: string;
}

export interface TripPlanResponse {
  trip_id: string;
  status: string;
  itinerary: Itinerary;
  cost_breakdown: CostBreakdown;
  recommendations: Recommendation[];
  weather_forecast: WeatherInfo[];
  created_at: string;
  updated_at: string;
}

export interface Itinerary {
  id: string;
  trip_id: string;
  days: DayPlan[];
  total_duration: number;
  transportation: Transportation[];
  accommodations: Accommodation[];
}

export interface DayPlan {
  day: number;
  date: string;
  activities: Activity[];
  meals: Meal[];
  transportation: Transportation[];
  estimated_cost: number;
  notes?: string;
}

export interface Activity {
  id: string;
  name: string;
  description: string;
  location: Location;
  start_time: string;
  end_time: string;
  duration: number;
  cost: number;
  category: string;
  rating?: number;
  booking_required: boolean;
  booking_url?: string;
  images?: string[];
}

export interface Meal {
  id: string;
  name: string;
  restaurant: string;
  location: Location;
  time: string;
  cuisine_type: string;
  estimated_cost: number;
  rating?: number;
  reservation_required: boolean;
}

export interface Transportation {
  id: string;
  type: 'flight' | 'train' | 'bus' | 'car' | 'taxi' | 'walking';
  from: Location;
  to: Location;
  departure_time: string;
  arrival_time: string;
  duration: number;
  cost: number;
  provider?: string;
  booking_reference?: string;
  details?: any;
}

export interface Accommodation {
  id: string;
  name: string;
  type: string;
  location: Location;
  check_in: string;
  check_out: string;
  nights: number;
  cost_per_night: number;
  total_cost: number;
  rating?: number;
  amenities: string[];
  booking_url?: string;
  images?: string[];
}

export interface Location {
  name: string;
  address: string;
  latitude: number;
  longitude: number;
  city: string;
  country: string;
}

export interface CostBreakdown {
  total: number;
  flights: number;
  accommodations: number;
  activities: number;
  meals: number;
  transportation: number;
  miscellaneous: number;
  currency: string;
}

export interface Recommendation {
  id: string;
  type: 'activity' | 'restaurant' | 'attraction' | 'tip';
  title: string;
  description: string;
  location?: Location;
  cost?: number;
  rating?: number;
  priority: 'high' | 'medium' | 'low';
  reasons: string[];
}

export interface WeatherInfo {
  date: string;
  temperature_high: number;
  temperature_low: number;
  condition: string;
  humidity: number;
  precipitation_chance: number;
  wind_speed: number;
  description: string;
}

export interface BookingRequest {
  trip_id: string;
  items: BookingItem[];
  payment_method: string;
  contact_info: ContactInfo;
}

export interface BookingItem {
  type: 'flight' | 'accommodation' | 'activity';
  item_id: string;
  quantity: number;
  special_requests?: string;
}

export interface ContactInfo {
  email: string;
  phone: string;
  first_name: string;
  last_name: string;
}

export interface BookingResponse {
  booking_id: string;
  status: 'pending' | 'confirmed' | 'failed' | 'cancelled';
  confirmation_number?: string;
  total_cost: number;
  payment_status: string;
  items: BookedItem[];
  created_at: string;
}

export interface BookedItem {
  type: string;
  item_id: string;
  status: string;
  confirmation_number?: string;
  cost: number;
  details: any;
}

export interface Trip {
  id: string;
  destination: string;
  start_date: string;
  end_date: string;
  travelers: number;
  budget: number;
  status: string;
  itinerary?: Itinerary;
  bookings: BookingResponse[];
  created_at: string;
  updated_at: string;
}

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  preferences?: UserPreferences;
  created_at: string;
}

export interface UserPreferences {
  travel_style: string;
  accommodation_type: string;
  budget_range: string;
  interests: string[];
  dietary_restrictions: string[];
  accessibility_needs: string[];
}

export interface SystemHealth {
  status: string;
  components: {
    database: string;
    vector_db: string;
    agents: string;
    external_apis: string;
  };
  timestamp: string;
}

export interface AgentMetrics {
  agent_name: string;
  total_tasks: number;
  successful_tasks: number;
  failed_tasks: number;
  average_response_time: number;
  last_activity: string;
  status: string;
}