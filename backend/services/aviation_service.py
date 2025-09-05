from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
from loguru import logger

from .aviationstack_service import AviationStackService, FlightStatus, Airport, Airline
from utils.config import get_settings

@dataclass
class AviationService:
    """Unified aviation service interface"""
    
    def __init__(self):
        self.settings = get_settings()
        self.aviationstack = AviationStackService()
    
    async def get_flight_status(self, flight_number: str, date: Optional[datetime] = None) -> Dict[str, Any]:
        """Get real-time flight status"""
        try:
            return await self.aviationstack.get_flight_status(flight_number, date)
        except Exception as e:
            logger.error(f"Failed to get flight status for {flight_number}: {e}")
            return {"error": str(e)}
    
    async def get_airport_info(self, airport_code: str) -> Dict[str, Any]:
        """Get airport information"""
        try:
            return await self.aviationstack.get_airport_info(airport_code)
        except Exception as e:
            logger.error(f"Failed to get airport info for {airport_code}: {e}")
            return {"error": str(e)}
    
    async def get_airline_info(self, airline_code: str) -> Dict[str, Any]:
        """Get airline information"""
        try:
            return await self.aviationstack.get_airline_info(airline_code)
        except Exception as e:
            logger.error(f"Failed to get airline info for {airline_code}: {e}")
            return {"error": str(e)}
    
    async def search_flights(self, origin: str, destination: str, departure_date: datetime, return_date: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """Search for flights between airports"""
        try:
            return await self.aviationstack.search_flights(origin, destination, departure_date, return_date)
        except Exception as e:
            logger.error(f"Failed to search flights from {origin} to {destination}: {e}")
            return []
    
    async def get_flight_delays(self, airport_code: str) -> List[Dict[str, Any]]:
        """Get current flight delays at an airport"""
        try:
            return await self.aviationstack.get_flight_delays(airport_code)
        except Exception as e:
            logger.error(f"Failed to get flight delays for {airport_code}: {e}")
            return []
    
    async def get_airport_departures(self, airport_code: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get departures from an airport"""
        try:
            return await self.aviationstack.get_departures(airport_code, limit)
        except Exception as e:
            logger.error(f"Failed to get departures for {airport_code}: {e}")
            return []
    
    async def get_airport_arrivals(self, airport_code: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get arrivals at an airport"""
        try:
            return await self.aviationstack.get_arrivals(airport_code, limit)
        except Exception as e:
            logger.error(f"Failed to get arrivals for {airport_code}: {e}")
            return []
    
    async def track_flight(self, flight_number: str, date: datetime) -> Dict[str, Any]:
        """Track a specific flight with detailed information"""
        try:
            flight_status = await self.get_flight_status(flight_number, date)
            
            if "error" in flight_status:
                return flight_status
            
            # Enhance with additional tracking information
            tracking_info = {
                "flight_number": flight_number,
                "date": date.isoformat(),
                "status": flight_status,
                "tracking_history": await self._get_flight_history(flight_number, date),
                "predictions": await self._predict_flight_delays(flight_status),
                "alternative_flights": await self._find_alternative_flights(flight_status)
            }
            
            return tracking_info
        except Exception as e:
            logger.error(f"Failed to track flight {flight_number}: {e}")
            return {"error": str(e)}
    
    async def _get_flight_history(self, flight_number: str, date: datetime) -> List[Dict[str, Any]]:
        """Get historical data for a flight"""
        try:
            # This would typically fetch historical flight data
            # For now, return mock history
            history = []
            for i in range(7):  # Last 7 days
                past_date = date - timedelta(days=i+1)
                history.append({
                    "date": past_date.isoformat(),
                    "status": "completed" if i > 0 else "scheduled",
                    "delay_minutes": 15 if i % 3 == 0 else 0,
                    "on_time_performance": 85.5
                })
            return history
        except Exception as e:
            logger.error(f"Failed to get flight history: {e}")
            return []
    
    async def _predict_flight_delays(self, flight_status: Dict[str, Any]) -> Dict[str, Any]:
        """Predict potential delays based on current conditions"""
        try:
            # Simple delay prediction logic
            current_delay = flight_status.get("delay_minutes", 0)
            weather_impact = flight_status.get("weather_impact", "none")
            airport_congestion = flight_status.get("airport_congestion", "low")
            
            predicted_delay = current_delay
            confidence = 0.8
            
            # Adjust prediction based on factors
            if weather_impact == "severe":
                predicted_delay += 60
                confidence = 0.6
            elif weather_impact == "moderate":
                predicted_delay += 30
                confidence = 0.7
            
            if airport_congestion == "high":
                predicted_delay += 45
                confidence *= 0.8
            elif airport_congestion == "medium":
                predicted_delay += 20
                confidence *= 0.9
            
            return {
                "predicted_delay_minutes": predicted_delay,
                "confidence_score": confidence,
                "factors": {
                    "weather_impact": weather_impact,
                    "airport_congestion": airport_congestion,
                    "current_delay": current_delay
                },
                "recommendation": self._get_delay_recommendation(predicted_delay)
            }
        except Exception as e:
            logger.error(f"Failed to predict flight delays: {e}")
            return {"error": str(e)}
    
    def _get_delay_recommendation(self, predicted_delay: int) -> str:
        """Get recommendation based on predicted delay"""
        if predicted_delay <= 15:
            return "Flight is likely to depart on time or with minimal delay"
        elif predicted_delay <= 60:
            return "Moderate delay expected. Consider arriving at airport as scheduled"
        elif predicted_delay <= 120:
            return "Significant delay expected. Monitor flight status closely"
        else:
            return "Major delay expected. Consider rebooking or alternative travel arrangements"
    
    async def _find_alternative_flights(self, flight_status: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Find alternative flights if current flight is delayed/cancelled"""
        try:
            origin = flight_status.get("origin")
            destination = flight_status.get("destination")
            departure_date = flight_status.get("scheduled_departure")
            
            if not all([origin, destination, departure_date]):
                return []
            
            # Parse departure date
            if isinstance(departure_date, str):
                departure_date = datetime.fromisoformat(departure_date.replace('Z', '+00:00'))
            
            # Search for alternative flights on the same day and next day
            alternatives = []
            for day_offset in [0, 1]:
                search_date = departure_date + timedelta(days=day_offset)
                flights = await self.search_flights(origin, destination, search_date)
                
                for flight in flights[:3]:  # Limit to 3 alternatives per day
                    alternatives.append({
                        "flight_number": flight.get("flight_number"),
                        "departure_time": flight.get("departure_time"),
                        "arrival_time": flight.get("arrival_time"),
                        "airline": flight.get("airline"),
                        "aircraft_type": flight.get("aircraft_type"),
                        "available_seats": flight.get("available_seats", "Unknown"),
                        "price_difference": flight.get("price_difference", 0)
                    })
            
            return alternatives[:5]  # Return top 5 alternatives
        except Exception as e:
            logger.error(f"Failed to find alternative flights: {e}")
            return []
    
    async def get_airport_weather_impact(self, airport_code: str) -> Dict[str, Any]:
        """Get weather impact assessment for an airport"""
        try:
            # This would integrate with weather services
            # For now, return mock weather impact data
            return {
                "airport_code": airport_code,
                "weather_conditions": "partly_cloudy",
                "visibility": "10+ miles",
                "wind_speed": "8 mph",
                "precipitation": "none",
                "impact_level": "minimal",
                "operational_status": "normal",
                "delays_expected": False,
                "runway_conditions": "dry",
                "last_updated": datetime.now().isoformat()
            }
        except Exception as e:
            logger.error(f"Failed to get weather impact for {airport_code}: {e}")
            return {"error": str(e)}