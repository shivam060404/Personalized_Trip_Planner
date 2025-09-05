from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
from loguru import logger

from .openweather_service import OpenWeatherService, WeatherCondition, WeatherForecast, WeatherAlert
from utils.config import get_settings

@dataclass
class WeatherService:
    """Unified weather service interface"""
    
    def __init__(self):
        self.settings = get_settings()
        self.openweather = OpenWeatherService()
    
    async def get_current_weather(self, location: str) -> Dict[str, Any]:
        """Get current weather for a location"""
        try:
            return await self.openweather.get_current_weather(location)
        except Exception as e:
            logger.error(f"Failed to get current weather for {location}: {e}")
            return {"error": str(e)}
    
    async def get_forecast(self, location: str, days: int = 7) -> List[Dict[str, Any]]:
        """Get weather forecast for a location"""
        try:
            return await self.openweather.get_forecast(location, days)
        except Exception as e:
            logger.error(f"Failed to get forecast for {location}: {e}")
            return []
    
    async def get_weather_alerts(self, location: str) -> List[Dict[str, Any]]:
        """Get weather alerts for a location"""
        try:
            return await self.openweather.get_weather_alerts(location)
        except Exception as e:
            logger.error(f"Failed to get weather alerts for {location}: {e}")
            return []
    
    async def check_travel_conditions(self, origin: str, destination: str, travel_date: datetime) -> Dict[str, Any]:
        """Check weather conditions for travel between two locations"""
        try:
            origin_weather = await self.get_current_weather(origin)
            dest_weather = await self.get_current_weather(destination)
            
            # Get forecasts if travel date is in the future
            if travel_date.date() > datetime.now().date():
                origin_forecast = await self.get_forecast(origin)
                dest_forecast = await self.get_forecast(destination)
            else:
                origin_forecast = []
                dest_forecast = []
            
            return {
                "origin": {
                    "location": origin,
                    "current_weather": origin_weather,
                    "forecast": origin_forecast
                },
                "destination": {
                    "location": destination,
                    "current_weather": dest_weather,
                    "forecast": dest_forecast
                },
                "travel_recommendation": self._get_travel_recommendation(origin_weather, dest_weather)
            }
        except Exception as e:
            logger.error(f"Failed to check travel conditions: {e}")
            return {"error": str(e)}
    
    def _get_travel_recommendation(self, origin_weather: Dict[str, Any], dest_weather: Dict[str, Any]) -> str:
        """Generate travel recommendation based on weather conditions"""
        # Simple recommendation logic
        if "error" in origin_weather or "error" in dest_weather:
            return "Unable to assess weather conditions"
        
        # Check for severe weather conditions
        severe_conditions = ["thunderstorm", "snow", "fog", "tornado"]
        
        origin_condition = origin_weather.get("condition", {}).get("main", "").lower()
        dest_condition = dest_weather.get("condition", {}).get("main", "").lower()
        
        if any(condition in origin_condition for condition in severe_conditions):
            return "Caution: Severe weather conditions at origin"
        
        if any(condition in dest_condition for condition in severe_conditions):
            return "Caution: Severe weather conditions at destination"
        
        return "Weather conditions are favorable for travel"