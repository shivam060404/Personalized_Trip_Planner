from typing import Dict, Any, List, Optional, Tuple
import json
import asyncio
from datetime import datetime, timedelta
from loguru import logger

from semantic_kernel import Kernel
from semantic_kernel.functions import kernel_function
from langchain.tools import BaseTool
from langchain.schema import Document

from .base_agent import BaseAgent
from models.schemas import (
    TripRequest, Destination, FlightDetails, AccommodationDetails, 
    ActivityDetails, DayItinerary, TripItinerary
)
from services.amadeus_service import AmadeusService
from services.weather_service import WeatherService
from services.attractions_service import AttractionsService
from services.maps_service import MapsService
from utils.config import get_settings

class PlannerAgent(BaseAgent):
    """Agent responsible for core trip planning and itinerary generation"""
    
    def __init__(self, name: str, kernel: Kernel):
        super().__init__(
            name=name,
            agent_type="planner",
            kernel=kernel,
            description="Plans comprehensive trip itineraries using multiple APIs for flights, hotels, weather, and attractions"
        )
        
        self.settings = get_settings()
        self.amadeus_service = None
        self.weather_service = None
        self.attractions_service = None
        self.maps_service = None
        
        self.capabilities = [
            "flight_search",
            "hotel_search",
            "attraction_discovery",
            "weather_analysis",
            "route_planning",
            "itinerary_optimization",
            "schedule_generation"
        ]
    
    async def _initialize_resources(self):
        """Initialize API services"""
        try:
            # Initialize API services
            self.amadeus_service = AmadeusService()
            
            self.weather_service = WeatherService()
            
            self.attractions_service = AttractionsService()
            
            self.maps_service = MapsService()
            
            # Register kernel functions
            self._register_kernel_functions()
            
            logger.info("Planner Agent resources initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize Planner Agent resources: {str(e)}")
            raise
    
    def _register_kernel_functions(self):
        """Register kernel functions for this agent"""
        
        @kernel_function(
            description="Search for flights between destinations",
            name="search_flights"
        )
        def search_flights(origin: str, destination: str, departure_date: str, 
                          return_date: str = None, passengers: int = 1) -> str:
            """Search for flights using Amadeus API"""
            return self._search_flights_sync(origin, destination, departure_date, return_date, passengers)
        
        @kernel_function(
            description="Search for hotels in a destination",
            name="search_hotels"
        )
        def search_hotels(destination: str, check_in: str, check_out: str, 
                         guests: int = 1, budget_range: str = "moderate") -> str:
            """Search for hotels using Amadeus API"""
            return self._search_hotels_sync(destination, check_in, check_out, guests, budget_range)
        
        @kernel_function(
            description="Get weather forecast for destination",
            name="get_weather_forecast"
        )
        def get_weather_forecast(destination: str, start_date: str, end_date: str) -> str:
            """Get weather forecast for trip planning"""
            return self._get_weather_sync(destination, start_date, end_date)
        
        @kernel_function(
            description="Find attractions and activities",
            name="find_attractions"
        )
        def find_attractions(destination: str, activity_types: str, budget: str = "moderate") -> str:
            """Find attractions and activities in destination"""
            return self._find_attractions_sync(destination, activity_types, budget)
        
        @kernel_function(
            description="Plan optimal routes between locations",
            name="plan_routes"
        )
        def plan_routes(locations: str, transportation_mode: str = "driving") -> str:
            """Plan routes between multiple locations"""
            return self._plan_routes_sync(locations, transportation_mode)
        
        # Add functions to kernel
        for func_name, func in [
            ("search_flights", search_flights),
            ("search_hotels", search_hotels),
            ("get_weather_forecast", get_weather_forecast),
            ("find_attractions", find_attractions),
            ("plan_routes", plan_routes)
        ]:
            self.kernel.add_function(
                plugin_name="planner",
                function=func
            )
    
    async def process(self, trip_request: TripRequest, personalization_data: Dict = None) -> Dict[str, Any]:
        """Main processing method for trip planning"""
        try:
            logger.info(f"Processing trip planning for {len(trip_request.destinations)} destinations")
            
            # Step 1: Analyze trip requirements
            trip_analysis = await self._analyze_trip_requirements(trip_request, personalization_data)
            
            # Step 2: Search for flights
            flight_options = await self._search_flights_comprehensive(trip_request)
            
            # Step 3: Search for accommodations
            accommodation_options = await self._search_accommodations_comprehensive(trip_request)
            
            # Step 4: Get weather forecasts
            weather_data = await self._get_weather_forecasts(trip_request)
            
            # Step 5: Find attractions and activities
            attractions_data = await self._find_attractions_comprehensive(trip_request, personalization_data)
            
            # Step 6: Plan routes and transportation
            route_data = await self._plan_transportation_routes(trip_request)
            
            # Step 7: Generate optimized itineraries
            itineraries = await self._generate_itineraries(
                trip_request, flight_options, accommodation_options, 
                attractions_data, weather_data, route_data, personalization_data
            )
            
            # Step 8: Rank and optimize itineraries
            ranked_itineraries = await self._rank_itineraries(itineraries, trip_request, personalization_data)
            
            result = {
                "trip_analysis": trip_analysis,
                "flight_options": flight_options,
                "accommodation_options": accommodation_options,
                "weather_forecasts": weather_data,
                "attractions": attractions_data,
                "routes": route_data,
                "itineraries": ranked_itineraries,
                "planning_metadata": {
                    "total_options_considered": len(itineraries),
                    "api_calls_made": self._count_api_calls(),
                    "planning_duration": datetime.now(),
                    "confidence_score": self._calculate_confidence_score(ranked_itineraries)
                },
                "reasoning": self._generate_planning_reasoning(trip_analysis, ranked_itineraries)
            }
            
            logger.info(f"Trip planning completed with {len(ranked_itineraries)} itinerary options")
            return result
            
        except Exception as e:
            logger.error(f"Trip planning failed: {str(e)}")
            return await self.handle_error(e, {"destinations": [d.dict() for d in trip_request.destinations]})
    
    async def _analyze_trip_requirements(self, trip_request: TripRequest, personalization_data: Dict = None) -> Dict[str, Any]:
        """Analyze trip requirements and constraints"""
        try:
            analysis = {
                "trip_complexity": "simple",
                "multi_city": len(trip_request.destinations) > 1,
                "duration_days": (trip_request.end_date - trip_request.start_date).days,
                "budget_per_day": trip_request.budget / max((trip_request.end_date - trip_request.start_date).days, 1),
                "traveler_count": trip_request.travelers,
                "trip_type_analysis": self._analyze_trip_type(trip_request.trip_type),
                "seasonal_considerations": self._analyze_seasonal_factors(trip_request),
                "special_requirements": trip_request.special_requirements or [],
                "personalization_factors": []
            }
            
            # Determine trip complexity
            complexity_factors = 0
            if len(trip_request.destinations) > 2:
                complexity_factors += 2
            if analysis["duration_days"] > 7:
                complexity_factors += 1
            if trip_request.travelers > 4:
                complexity_factors += 1
            if trip_request.special_requirements:
                complexity_factors += 1
            
            if complexity_factors >= 3:
                analysis["trip_complexity"] = "complex"
            elif complexity_factors >= 1:
                analysis["trip_complexity"] = "moderate"
            
            # Add personalization factors
            if personalization_data:
                recommendations = personalization_data.get("recommendations", {})
                analysis["personalization_factors"] = recommendations.get("personalization_factors", [])
                analysis["user_preferences"] = personalization_data.get("user_profile", {}).get("preferences", {})
            
            return analysis
            
        except Exception as e:
            logger.error(f"Failed to analyze trip requirements: {str(e)}")
            return {"trip_complexity": "simple", "error": str(e)}
    
    def _analyze_trip_type(self, trip_type: str) -> Dict[str, Any]:
        """Analyze trip type and provide planning guidance"""
        trip_type_mapping = {
            "leisure": {
                "focus": "relaxation and sightseeing",
                "pace": "relaxed",
                "accommodation_priority": "comfort",
                "activity_types": ["cultural", "sightseeing", "dining", "shopping"]
            },
            "adventure": {
                "focus": "outdoor activities and experiences",
                "pace": "active",
                "accommodation_priority": "location",
                "activity_types": ["outdoor", "sports", "hiking", "adventure"]
            },
            "business": {
                "focus": "meetings and networking",
                "pace": "structured",
                "accommodation_priority": "business_facilities",
                "activity_types": ["business", "networking", "urban"]
            },
            "romantic": {
                "focus": "intimate experiences",
                "pace": "leisurely",
                "accommodation_priority": "ambiance",
                "activity_types": ["romantic", "dining", "scenic", "cultural"]
            },
            "family": {
                "focus": "family-friendly activities",
                "pace": "moderate",
                "accommodation_priority": "family_facilities",
                "activity_types": ["family", "educational", "entertainment", "outdoor"]
            }
        }
        
        return trip_type_mapping.get(trip_type, trip_type_mapping["leisure"])
    
    def _analyze_seasonal_factors(self, trip_request: TripRequest) -> Dict[str, Any]:
        """Analyze seasonal factors for trip planning"""
        start_month = trip_request.start_date.month
        
        seasonal_data = {
            "season": self._get_season(start_month),
            "weather_considerations": [],
            "activity_recommendations": [],
            "pricing_factors": []
        }
        
        # Add season-specific considerations
        if seasonal_data["season"] == "winter":
            seasonal_data["weather_considerations"] = ["cold_weather", "possible_snow", "shorter_days"]
            seasonal_data["activity_recommendations"] = ["indoor_activities", "winter_sports", "museums"]
            seasonal_data["pricing_factors"] = ["winter_rates", "holiday_premiums"]
        elif seasonal_data["season"] == "summer":
            seasonal_data["weather_considerations"] = ["hot_weather", "rain_possible", "longer_days"]
            seasonal_data["activity_recommendations"] = ["outdoor_activities", "beaches", "festivals"]
            seasonal_data["pricing_factors"] = ["peak_season", "summer_premiums"]
        
        return seasonal_data
    
    def _get_season(self, month: int) -> str:
        """Get season from month"""
        if month in [12, 1, 2]:
            return "winter"
        elif month in [3, 4, 5]:
            return "spring"
        elif month in [6, 7, 8]:
            return "summer"
        else:
            return "autumn"
    
    async def _search_flights_comprehensive(self, trip_request: TripRequest) -> List[Dict[str, Any]]:
        """Search for flights with comprehensive options"""
        try:
            flight_options = []
            
            # Handle multi-city vs round-trip
            if len(trip_request.destinations) == 1:
                # Round-trip flight
                origin = "NYC"  # Default origin, should be configurable
                destination = trip_request.destinations[0].city
                
                flights = await self.amadeus_service.search_flights(
                    origin=origin,
                    destination=destination,
                    departure_date=trip_request.start_date,
                    return_date=trip_request.end_date,
                    passengers=trip_request.travelers
                )
                
                flight_options.extend(flights)
                
            else:
                # Multi-city trip
                for i, destination in enumerate(trip_request.destinations):
                    if i == 0:
                        # First flight from origin
                        origin = "NYC"  # Default origin
                        dest = destination.city
                    else:
                        # Subsequent flights between destinations
                        origin = trip_request.destinations[i-1].city
                        dest = destination.city
                    
                    # Calculate approximate dates for each leg
                    total_days = (trip_request.end_date - trip_request.start_date).days
                    days_per_destination = total_days // len(trip_request.destinations)
                    departure_date = trip_request.start_date + timedelta(days=i * days_per_destination)
                    
                    flights = await self.amadeus_service.search_flights(
                        origin=origin,
                        destination=dest,
                        departure_date=departure_date,
                        passengers=trip_request.travelers
                    )
                    
                    flight_options.extend(flights)
                
                # Return flight from last destination
                if trip_request.destinations:
                    last_dest = trip_request.destinations[-1].city
                    return_flights = await self.amadeus_service.search_flights(
                        origin=last_dest,
                        destination="NYC",  # Default return destination
                        departure_date=trip_request.end_date,
                        passengers=trip_request.travelers
                    )
                    flight_options.extend(return_flights)
            
            return flight_options[:10]  # Limit to top 10 options
            
        except Exception as e:
            logger.error(f"Flight search failed: {str(e)}")
            return []
    
    async def _search_accommodations_comprehensive(self, trip_request: TripRequest) -> List[Dict[str, Any]]:
        """Search for accommodations in all destinations"""
        try:
            accommodation_options = []
            
            total_days = (trip_request.end_date - trip_request.start_date).days
            days_per_destination = total_days // len(trip_request.destinations) if trip_request.destinations else total_days
            
            for i, destination in enumerate(trip_request.destinations):
                # Calculate check-in and check-out dates for this destination
                check_in = trip_request.start_date + timedelta(days=i * days_per_destination)
                check_out = check_in + timedelta(days=days_per_destination)
                
                if i == len(trip_request.destinations) - 1:
                    # Last destination gets remaining days
                    check_out = trip_request.end_date
                
                hotels = await self.amadeus_service.search_hotels(
                    destination=destination.city,
                    check_in=check_in,
                    check_out=check_out,
                    guests=trip_request.travelers,
                    budget_max=trip_request.budget * 0.4  # 40% of budget for accommodation
                )
                
                # Add destination context to hotel data
                for hotel in hotels:
                    hotel["destination"] = destination.city
                    hotel["check_in"] = check_in
                    hotel["check_out"] = check_out
                
                accommodation_options.extend(hotels)
            
            return accommodation_options[:20]  # Limit to top 20 options
            
        except Exception as e:
            logger.error(f"Accommodation search failed: {str(e)}")
            return []
    
    async def _get_weather_forecasts(self, trip_request: TripRequest) -> Dict[str, Any]:
        """Get weather forecasts for all destinations"""
        try:
            weather_data = {}
            
            for destination in trip_request.destinations:
                forecast = await self.weather_service.get_forecast(
                    city=destination.city,
                    country=destination.country,
                    start_date=trip_request.start_date,
                    end_date=trip_request.end_date
                )
                
                weather_data[destination.city] = forecast
            
            return weather_data
            
        except Exception as e:
            logger.error(f"Weather forecast failed: {str(e)}")
            return {}
    
    async def _find_attractions_comprehensive(self, trip_request: TripRequest, personalization_data: Dict = None) -> Dict[str, List[Dict]]:
        """Find attractions and activities for all destinations"""
        try:
            attractions_data = {}
            
            # Get activity preferences from personalization
            activity_preferences = []
            if personalization_data:
                user_prefs = personalization_data.get("user_profile", {}).get("preferences", {})
                activity_preferences = user_prefs.get("activity_preferences", [])
            
            # Default activity types based on trip type
            trip_type_activities = self._analyze_trip_type(trip_request.trip_type)["activity_types"]
            all_activity_types = list(set(activity_preferences + trip_type_activities))
            
            for destination in trip_request.destinations:
                attractions = await self.attractions_service.search_attractions(
                    destination=destination.city,
                    activity_types=all_activity_types,
                    budget_per_person=trip_request.budget * 0.3 / trip_request.travelers  # 30% of budget for activities
                )
                
                attractions_data[destination.city] = attractions
            
            return attractions_data
            
        except Exception as e:
            logger.error(f"Attractions search failed: {str(e)}")
            return {}
    
    async def _plan_transportation_routes(self, trip_request: TripRequest) -> Dict[str, Any]:
        """Plan transportation routes between destinations and within cities"""
        try:
            route_data = {
                "inter_city_routes": [],
                "city_routes": {},
                "transportation_options": []
            }
            
            # Plan routes between cities for multi-city trips
            if len(trip_request.destinations) > 1:
                for i in range(len(trip_request.destinations) - 1):
                    origin = trip_request.destinations[i]
                    destination = trip_request.destinations[i + 1]
                    
                    route = await self.maps_service.get_route(
                        origin_city=origin.city,
                        destination_city=destination.city,
                        transportation_mode="driving"  # Default, could be configurable
                    )
                    
                    route_data["inter_city_routes"].append({
                        "from": origin.city,
                        "to": destination.city,
                        "route": route
                    })
            
            # Plan local transportation within each city
            for destination in trip_request.destinations:
                city_transport = await self.maps_service.get_city_transportation_options(
                    city=destination.city
                )
                
                route_data["city_routes"][destination.city] = city_transport
            
            return route_data
            
        except Exception as e:
            logger.error(f"Route planning failed: {str(e)}")
            return {}
    
    async def _generate_itineraries(self, trip_request: TripRequest, flight_options: List, 
                                   accommodation_options: List, attractions_data: Dict, 
                                   weather_data: Dict, route_data: Dict, 
                                   personalization_data: Dict = None) -> List[TripItinerary]:
        """Generate multiple itinerary options"""
        try:
            itineraries = []
            
            # Generate 3 different itinerary styles
            itinerary_styles = [
                {"name": "Balanced", "focus": "balance", "pace": "moderate"},
                {"name": "Budget-Friendly", "focus": "budget", "pace": "relaxed"},
                {"name": "Premium Experience", "focus": "luxury", "pace": "comfortable"}
            ]
            
            for style in itinerary_styles:
                itinerary = await self._create_itinerary(
                    trip_request, flight_options, accommodation_options,
                    attractions_data, weather_data, route_data,
                    style, personalization_data
                )
                
                if itinerary:
                    itineraries.append(itinerary)
            
            return itineraries
            
        except Exception as e:
            logger.error(f"Itinerary generation failed: {str(e)}")
            return []
    
    async def _create_itinerary(self, trip_request: TripRequest, flight_options: List,
                               accommodation_options: List, attractions_data: Dict,
                               weather_data: Dict, route_data: Dict, style: Dict,
                               personalization_data: Dict = None) -> Optional[TripItinerary]:
        """Create a single itinerary based on style preferences"""
        try:
            # Select best options based on style
            selected_flights = self._select_flights_by_style(flight_options, style)
            selected_accommodations = self._select_accommodations_by_style(accommodation_options, style)
            
            # Generate daily itineraries
            daily_itineraries = []
            current_date = trip_request.start_date
            
            total_days = (trip_request.end_date - trip_request.start_date).days
            days_per_destination = total_days // len(trip_request.destinations) if trip_request.destinations else total_days
            
            for i, destination in enumerate(trip_request.destinations):
                dest_days = days_per_destination
                if i == len(trip_request.destinations) - 1:
                    # Last destination gets remaining days
                    dest_days = (trip_request.end_date - current_date).days
                
                for day in range(dest_days):
                    day_itinerary = await self._create_day_itinerary(
                        destination, current_date, attractions_data.get(destination.city, []),
                        weather_data.get(destination.city, {}), style, personalization_data
                    )
                    
                    daily_itineraries.append(day_itinerary)
                    current_date += timedelta(days=1)
            
            # Calculate total cost
            total_cost = self._calculate_itinerary_cost(
                selected_flights, selected_accommodations, daily_itineraries
            )
            
            # Create itinerary object
            itinerary = TripItinerary(
                id=f"itinerary_{style['name'].lower().replace(' ', '_')}",
                name=f"{style['name']} Itinerary",
                description=f"A {style['focus']}-focused trip with {style['pace']} pacing",
                total_cost=total_cost,
                flights=selected_flights,
                accommodations=selected_accommodations,
                daily_itineraries=daily_itineraries,
                style_preferences=style
            )
            
            return itinerary
            
        except Exception as e:
            logger.error(f"Failed to create itinerary: {str(e)}")
            return None
    
    def _select_flights_by_style(self, flight_options: List, style: Dict) -> List[FlightDetails]:
        """Select flights based on itinerary style"""
        if not flight_options:
            return []
        
        if style["focus"] == "budget":
            # Sort by price, select cheapest
            sorted_flights = sorted(flight_options, key=lambda x: x.get("price", 0))
        elif style["focus"] == "luxury":
            # Sort by class and amenities
            sorted_flights = sorted(flight_options, key=lambda x: x.get("class_score", 0), reverse=True)
        else:
            # Balanced approach - consider price and convenience
            sorted_flights = sorted(flight_options, key=lambda x: x.get("balance_score", 0), reverse=True)
        
        # Convert to FlightDetails objects (simplified)
        selected_flights = []
        for flight in sorted_flights[:2]:  # Take top 2 flights
            flight_detail = FlightDetails(
                flight_number=flight.get("flight_number", "TBD"),
                airline=flight.get("airline", "TBD"),
                departure_airport=flight.get("departure_airport", "TBD"),
                arrival_airport=flight.get("arrival_airport", "TBD"),
                departure_time=flight.get("departure_time", datetime.now()),
                arrival_time=flight.get("arrival_time", datetime.now()),
                price=flight.get("price", 0),
                booking_class=flight.get("booking_class", "Economy")
            )
            selected_flights.append(flight_detail)
        
        return selected_flights
    
    def _select_accommodations_by_style(self, accommodation_options: List, style: Dict) -> List[AccommodationDetails]:
        """Select accommodations based on itinerary style"""
        if not accommodation_options:
            return []
        
        # Group by destination
        accommodations_by_dest = {}
        for acc in accommodation_options:
            dest = acc.get("destination", "unknown")
            if dest not in accommodations_by_dest:
                accommodations_by_dest[dest] = []
            accommodations_by_dest[dest].append(acc)
        
        selected_accommodations = []
        
        for dest, accommodations in accommodations_by_dest.items():
            if style["focus"] == "budget":
                # Select cheapest option
                best_acc = min(accommodations, key=lambda x: x.get("price_per_night", 0))
            elif style["focus"] == "luxury":
                # Select highest rated/most expensive
                best_acc = max(accommodations, key=lambda x: x.get("rating", 0) * x.get("price_per_night", 0))
            else:
                # Balanced - good value for money
                best_acc = max(accommodations, key=lambda x: x.get("rating", 0) / max(x.get("price_per_night", 1), 1))
            
            acc_detail = AccommodationDetails(
                name=best_acc.get("name", "TBD Hotel"),
                type="hotel",
                address=best_acc.get("address", "TBD"),
                check_in_date=best_acc.get("check_in", datetime.now().date()),
                check_out_date=best_acc.get("check_out", datetime.now().date()),
                price_per_night=best_acc.get("price_per_night", 0),
                rating=best_acc.get("rating", 0),
                amenities=best_acc.get("amenities", [])
            )
            selected_accommodations.append(acc_detail)
        
        return selected_accommodations
    
    async def _create_day_itinerary(self, destination: Destination, date: datetime,
                                   attractions: List, weather: Dict, style: Dict,
                                   personalization_data: Dict = None) -> DayItinerary:
        """Create itinerary for a single day"""
        try:
            activities = []
            
            # Select 2-4 activities based on style pace
            activity_count = {
                "relaxed": 2,
                "moderate": 3,
                "active": 4,
                "comfortable": 3
            }.get(style.get("pace", "moderate"), 3)
            
            # Filter and select activities
            suitable_attractions = attractions[:activity_count * 2]  # Get more options to choose from
            
            for i, attraction in enumerate(suitable_attractions[:activity_count]):
                activity = ActivityDetails(
                    name=attraction.get("name", f"Activity {i+1}"),
                    type=attraction.get("type", "sightseeing"),
                    description=attraction.get("description", ""),
                    duration_hours=attraction.get("duration", 2),
                    price=attraction.get("price", 0),
                    location=attraction.get("location", destination.city),
                    booking_required=attraction.get("booking_required", False)
                )
                activities.append(activity)
            
            # Create day itinerary
            day_itinerary = DayItinerary(
                date=date.date(),
                destination=destination.city,
                activities=activities,
                estimated_cost=sum(activity.price for activity in activities),
                weather_forecast=weather.get("summary", "No forecast available"),
                notes=f"Day in {destination.city} - {style['pace']} pace"
            )
            
            return day_itinerary
            
        except Exception as e:
            logger.error(f"Failed to create day itinerary: {str(e)}")
            return DayItinerary(
                date=date.date(),
                destination=destination.city,
                activities=[],
                estimated_cost=0,
                weather_forecast="No forecast available",
                notes="Error creating itinerary"
            )
    
    def _calculate_itinerary_cost(self, flights: List, accommodations: List, daily_itineraries: List) -> float:
        """Calculate total cost of itinerary"""
        try:
            total_cost = 0.0
            
            # Flight costs
            total_cost += sum(flight.price for flight in flights)
            
            # Accommodation costs
            for acc in accommodations:
                nights = (acc.check_out_date - acc.check_in_date).days
                total_cost += acc.price_per_night * nights
            
            # Activity costs
            total_cost += sum(day.estimated_cost for day in daily_itineraries)
            
            return total_cost
            
        except Exception as e:
            logger.error(f"Failed to calculate itinerary cost: {str(e)}")
            return 0.0
    
    async def _rank_itineraries(self, itineraries: List[TripItinerary], trip_request: TripRequest,
                               personalization_data: Dict = None) -> List[TripItinerary]:
        """Rank itineraries based on multiple criteria"""
        try:
            scored_itineraries = []
            
            for itinerary in itineraries:
                score = self._calculate_itinerary_score(itinerary, trip_request, personalization_data)
                scored_itineraries.append((itinerary, score))
            
            # Sort by score (highest first)
            scored_itineraries.sort(key=lambda x: x[1], reverse=True)
            
            # Return sorted itineraries
            return [itinerary for itinerary, score in scored_itineraries]
            
        except Exception as e:
            logger.error(f"Failed to rank itineraries: {str(e)}")
            return itineraries
    
    def _calculate_itinerary_score(self, itinerary: TripItinerary, trip_request: TripRequest,
                                  personalization_data: Dict = None) -> float:
        """Calculate score for an itinerary"""
        try:
            score = 0.0
            max_score = 100.0
            
            # Budget alignment (30 points)
            budget_ratio = itinerary.total_cost / trip_request.budget if trip_request.budget > 0 else 1
            if 0.8 <= budget_ratio <= 1.0:
                score += 30  # Perfect budget usage
            elif budget_ratio < 0.8:
                score += 20  # Under budget
            else:
                score += max(0, 30 - (budget_ratio - 1) * 50)  # Over budget penalty
            
            # Activity diversity (20 points)
            activity_types = set()
            for day in itinerary.daily_itineraries:
                for activity in day.activities:
                    activity_types.add(activity.type)
            
            diversity_score = min(len(activity_types) * 5, 20)
            score += diversity_score
            
            # Personalization alignment (25 points)
            if personalization_data:
                user_prefs = personalization_data.get("user_profile", {}).get("preferences", {})
                activity_prefs = user_prefs.get("activity_preferences", [])
                
                matching_activities = 0
                total_activities = 0
                
                for day in itinerary.daily_itineraries:
                    for activity in day.activities:
                        total_activities += 1
                        if activity.type in activity_prefs:
                            matching_activities += 1
                
                if total_activities > 0:
                    personalization_score = (matching_activities / total_activities) * 25
                    score += personalization_score
            
            # Style consistency (15 points)
            style_score = 15  # Default full points, could be more sophisticated
            score += style_score
            
            # Feasibility (10 points)
            feasibility_score = 10  # Default, would need more complex logic
            score += feasibility_score
            
            return min(score, max_score)
            
        except Exception as e:
            logger.error(f"Failed to calculate itinerary score: {str(e)}")
            return 0.0
    
    def _count_api_calls(self) -> int:
        """Count total API calls made during planning"""
        # This would track actual API calls made
        return 0
    
    def _calculate_confidence_score(self, itineraries: List[TripItinerary]) -> float:
        """Calculate confidence score for planning results"""
        if not itineraries:
            return 0.0
        
        # Base confidence on number of options and data quality
        base_score = min(len(itineraries) * 0.3, 1.0)
        
        # Adjust based on data completeness
        if itineraries[0].flights and itineraries[0].accommodations:
            base_score += 0.3
        
        if all(day.activities for day in itineraries[0].daily_itineraries):
            base_score += 0.2
        
        return min(base_score, 1.0)
    
    def _generate_planning_reasoning(self, trip_analysis: Dict, itineraries: List[TripItinerary]) -> str:
        """Generate reasoning for planning decisions"""
        try:
            reasoning_parts = []
            
            # Trip complexity analysis
            complexity = trip_analysis.get("trip_complexity", "simple")
            reasoning_parts.append(f"Trip classified as {complexity} complexity.")
            
            # Multi-city considerations
            if trip_analysis.get("multi_city"):
                reasoning_parts.append("Multi-city itinerary planned with optimized routing.")
            
            # Budget considerations
            if itineraries:
                best_itinerary = itineraries[0]
                reasoning_parts.append(f"Generated {len(itineraries)} itinerary options with costs ranging from ${min(i.total_cost for i in itineraries):.0f} to ${max(i.total_cost for i in itineraries):.0f}.")
            
            # Personalization factors
            personalization_factors = trip_analysis.get("personalization_factors", [])
            if personalization_factors:
                reasoning_parts.append(f"Personalization applied based on: {', '.join(personalization_factors)}.")
            
            # Seasonal considerations
            seasonal = trip_analysis.get("seasonal_considerations", {})
            if seasonal.get("season"):
                reasoning_parts.append(f"Planned for {seasonal['season']} season with appropriate activities.")
            
            return " ".join(reasoning_parts)
            
        except Exception as e:
            logger.error(f"Failed to generate planning reasoning: {str(e)}")
            return "Trip planning completed with comprehensive analysis."
    
    # Synchronous wrapper methods for kernel functions
    def _search_flights_sync(self, origin: str, destination: str, departure_date: str, 
                            return_date: str = None, passengers: int = 1) -> str:
        """Synchronous wrapper for flight search"""
        try:
            # This would call the actual Amadeus API
            result = {
                "flights": [
                    {
                        "flight_number": "AA123",
                        "airline": "American Airlines",
                        "price": 450,
                        "departure_time": departure_date,
                        "duration": "5h 30m"
                    }
                ],
                "search_params": {
                    "origin": origin,
                    "destination": destination,
                    "passengers": passengers
                }
            }
            return json.dumps(result)
        except Exception as e:
            return json.dumps({"error": str(e)})
    
    def _search_hotels_sync(self, destination: str, check_in: str, check_out: str, 
                           guests: int = 1, budget_range: str = "moderate") -> str:
        """Synchronous wrapper for hotel search"""
        try:
            result = {
                "hotels": [
                    {
                        "name": "Grand Hotel",
                        "price_per_night": 150,
                        "rating": 4.2,
                        "amenities": ["wifi", "pool", "gym"]
                    }
                ],
                "search_params": {
                    "destination": destination,
                    "guests": guests,
                    "budget_range": budget_range
                }
            }
            return json.dumps(result)
        except Exception as e:
            return json.dumps({"error": str(e)})
    
    def _get_weather_sync(self, destination: str, start_date: str, end_date: str) -> str:
        """Synchronous wrapper for weather forecast"""
        try:
            result = {
                "forecast": {
                    "summary": "Partly cloudy with temperatures 20-25°C",
                    "precipitation_chance": 30,
                    "temperature_range": "20-25°C"
                },
                "destination": destination
            }
            return json.dumps(result)
        except Exception as e:
            return json.dumps({"error": str(e)})
    
    def _find_attractions_sync(self, destination: str, activity_types: str, budget: str = "moderate") -> str:
        """Synchronous wrapper for attractions search"""
        try:
            result = {
                "attractions": [
                    {
                        "name": "City Museum",
                        "type": "cultural",
                        "price": 25,
                        "rating": 4.5,
                        "duration": "2-3 hours"
                    }
                ],
                "destination": destination,
                "activity_types": activity_types
            }
            return json.dumps(result)
        except Exception as e:
            return json.dumps({"error": str(e)})
    
    def _plan_routes_sync(self, locations: str, transportation_mode: str = "driving") -> str:
        """Synchronous wrapper for route planning"""
        try:
            result = {
                "route": {
                    "distance": "45 km",
                    "duration": "1h 15m",
                    "transportation_mode": transportation_mode
                },
                "locations": locations
            }
            return json.dumps(result)
        except Exception as e:
            return json.dumps({"error": str(e)})
    
    def get_system_message(self) -> str:
        """Get system message for this agent"""
        return """
        You are a Planner Agent specialized in creating comprehensive trip itineraries using multiple APIs and data sources.
        
        Your responsibilities:
        1. Search for flights using Amadeus API
        2. Find accommodations across destinations
        3. Discover attractions and activities
        4. Get weather forecasts for trip planning
        5. Plan optimal routes and transportation
        6. Generate multiple itinerary options
        7. Rank itineraries based on user preferences and constraints
        
        You have access to:
        - Amadeus API for flights and hotels
        - OpenWeather API for weather forecasts
        - GetYourGuide API for attractions
        - OpenRouteService for route planning
        - User personalization data
        
        Always consider:
        - Budget constraints and optimization
        - User preferences and trip type
        - Seasonal factors and weather conditions
        - Feasibility and logistics
        - Activity diversity and balance
        
        Generate practical, well-structured itineraries with clear reasoning for your choices.
        """