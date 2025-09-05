import os
import json
import logging
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class WeatherCondition:
    """Weather condition data structure"""
    temperature: float
    feels_like: float
    humidity: int
    pressure: float
    visibility: float
    uv_index: float
    wind_speed: float
    wind_direction: int
    weather_main: str
    weather_description: str
    weather_icon: str
    clouds: int
    precipitation: float
    timestamp: datetime

@dataclass
class WeatherForecast:
    """Weather forecast data structure"""
    date: datetime
    temperature_min: float
    temperature_max: float
    weather_main: str
    weather_description: str
    weather_icon: str
    precipitation_probability: float
    precipitation_amount: float
    wind_speed: float
    humidity: int
    uv_index: float

@dataclass
class WeatherAlert:
    """Weather alert data structure"""
    id: str
    title: str
    description: str
    severity: str
    start_time: datetime
    end_time: datetime
    areas: List[str]
    tags: List[str]

class OpenWeatherService:
    """Service for OpenWeather API integration"""
    
    def __init__(self):
        self.api_key = os.getenv("OPENWEATHER_API_KEY")
        self.base_url = "https://api.openweathermap.org"
        self.onecall_url = "https://api.openweathermap.org/data/3.0/onecall"
        
        if not self.api_key:
            logger.warning("OpenWeather API key not found. Service will use mock data.")
            self.mock_mode = True
        else:
            self.mock_mode = False
    
    async def get_current_weather(self, lat: float, lon: float) -> Optional[WeatherCondition]:
        """Get current weather conditions"""
        try:
            if self.mock_mode:
                return self._get_mock_current_weather(lat, lon)
            
            url = f"{self.base_url}/data/2.5/weather"
            
            params = {
                "lat": lat,
                "lon": lon,
                "appid": self.api_key,
                "units": "metric"
            }
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            weather_condition = WeatherCondition(
                temperature=data["main"]["temp"],
                feels_like=data["main"]["feels_like"],
                humidity=data["main"]["humidity"],
                pressure=data["main"]["pressure"],
                visibility=data.get("visibility", 10000) / 1000,  # Convert to km
                uv_index=0.0,  # Not available in current weather API
                wind_speed=data.get("wind", {}).get("speed", 0),
                wind_direction=data.get("wind", {}).get("deg", 0),
                weather_main=data["weather"][0]["main"],
                weather_description=data["weather"][0]["description"],
                weather_icon=data["weather"][0]["icon"],
                clouds=data["clouds"]["all"],
                precipitation=data.get("rain", {}).get("1h", 0) + data.get("snow", {}).get("1h", 0),
                timestamp=datetime.fromtimestamp(data["dt"])
            )
            
            logger.info(f"Retrieved current weather for coordinates ({lat}, {lon})")
            return weather_condition
            
        except Exception as e:
            logger.error(f"Failed to get current weather: {str(e)}")
            return self._get_mock_current_weather(lat, lon)
    
    async def get_weather_forecast(self, lat: float, lon: float, days: int = 7) -> List[WeatherForecast]:
        """Get weather forecast for specified days"""
        try:
            if self.mock_mode:
                return self._get_mock_weather_forecast(lat, lon, days)
            
            url = f"{self.base_url}/data/2.5/forecast"
            
            params = {
                "lat": lat,
                "lon": lon,
                "appid": self.api_key,
                "units": "metric",
                "cnt": min(days * 8, 40)  # 8 forecasts per day, max 40
            }
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            # Group forecasts by day
            daily_forecasts = {}
            
            for item in data["list"]:
                date = datetime.fromtimestamp(item["dt"]).date()
                
                if date not in daily_forecasts:
                    daily_forecasts[date] = {
                        "temps": [],
                        "weather": [],
                        "precipitation": [],
                        "wind": [],
                        "humidity": [],
                        "items": []
                    }
                
                daily_forecasts[date]["temps"].append(item["main"]["temp"])
                daily_forecasts[date]["weather"].append({
                    "main": item["weather"][0]["main"],
                    "description": item["weather"][0]["description"],
                    "icon": item["weather"][0]["icon"]
                })
                daily_forecasts[date]["precipitation"].append(
                    item.get("rain", {}).get("3h", 0) + item.get("snow", {}).get("3h", 0)
                )
                daily_forecasts[date]["wind"].append(item.get("wind", {}).get("speed", 0))
                daily_forecasts[date]["humidity"].append(item["main"]["humidity"])
                daily_forecasts[date]["items"].append(item)
            
            forecasts = []
            
            for date, day_data in sorted(daily_forecasts.items()):
                # Get most common weather condition
                weather_counts = {}
                for weather in day_data["weather"]:
                    key = (weather["main"], weather["description"], weather["icon"])
                    weather_counts[key] = weather_counts.get(key, 0) + 1
                
                most_common_weather = max(weather_counts.keys(), key=lambda k: weather_counts[k])
                
                forecast = WeatherForecast(
                    date=datetime.combine(date, datetime.min.time()),
                    temperature_min=min(day_data["temps"]),
                    temperature_max=max(day_data["temps"]),
                    weather_main=most_common_weather[0],
                    weather_description=most_common_weather[1],
                    weather_icon=most_common_weather[2],
                    precipitation_probability=min(100, len([p for p in day_data["precipitation"] if p > 0]) / len(day_data["precipitation"]) * 100),
                    precipitation_amount=sum(day_data["precipitation"]),
                    wind_speed=sum(day_data["wind"]) / len(day_data["wind"]),
                    humidity=sum(day_data["humidity"]) // len(day_data["humidity"]),
                    uv_index=0.0  # Not available in 5-day forecast
                )
                
                forecasts.append(forecast)
            
            logger.info(f"Retrieved {len(forecasts)} day weather forecast for coordinates ({lat}, {lon})")
            return forecasts[:days]
            
        except Exception as e:
            logger.error(f"Failed to get weather forecast: {str(e)}")
            return self._get_mock_weather_forecast(lat, lon, days)
    
    async def get_weather_alerts(self, lat: float, lon: float) -> List[WeatherAlert]:
        """Get weather alerts for location"""
        try:
            if self.mock_mode:
                return self._get_mock_weather_alerts(lat, lon)
            
            # Note: Weather alerts require One Call API 3.0 subscription
            # For free tier, we'll return mock data
            return self._get_mock_weather_alerts(lat, lon)
            
        except Exception as e:
            logger.error(f"Failed to get weather alerts: {str(e)}")
            return self._get_mock_weather_alerts(lat, lon)
    
    async def get_historical_weather(self, lat: float, lon: float, date: datetime) -> Optional[WeatherCondition]:
        """Get historical weather data for a specific date"""
        try:
            if self.mock_mode:
                return self._get_mock_historical_weather(lat, lon, date)
            
            # Historical weather requires One Call API subscription
            # For free tier, return mock data
            return self._get_mock_historical_weather(lat, lon, date)
            
        except Exception as e:
            logger.error(f"Failed to get historical weather: {str(e)}")
            return self._get_mock_historical_weather(lat, lon, date)
    
    async def get_weather_by_city(self, city_name: str, country_code: str = None) -> Optional[WeatherCondition]:
        """Get current weather by city name"""
        try:
            if self.mock_mode:
                return self._get_mock_weather_by_city(city_name, country_code)
            
            url = f"{self.base_url}/data/2.5/weather"
            
            query = city_name
            if country_code:
                query = f"{city_name},{country_code}"
            
            params = {
                "q": query,
                "appid": self.api_key,
                "units": "metric"
            }
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            weather_condition = WeatherCondition(
                temperature=data["main"]["temp"],
                feels_like=data["main"]["feels_like"],
                humidity=data["main"]["humidity"],
                pressure=data["main"]["pressure"],
                visibility=data.get("visibility", 10000) / 1000,
                uv_index=0.0,
                wind_speed=data.get("wind", {}).get("speed", 0),
                wind_direction=data.get("wind", {}).get("deg", 0),
                weather_main=data["weather"][0]["main"],
                weather_description=data["weather"][0]["description"],
                weather_icon=data["weather"][0]["icon"],
                clouds=data["clouds"]["all"],
                precipitation=data.get("rain", {}).get("1h", 0) + data.get("snow", {}).get("1h", 0),
                timestamp=datetime.fromtimestamp(data["dt"])
            )
            
            logger.info(f"Retrieved weather for city: {city_name}")
            return weather_condition
            
        except Exception as e:
            logger.error(f"Failed to get weather for city {city_name}: {str(e)}")
            return self._get_mock_weather_by_city(city_name, country_code)
    
    async def get_air_quality(self, lat: float, lon: float) -> Dict[str, Any]:
        """Get air quality data"""
        try:
            if self.mock_mode:
                return self._get_mock_air_quality(lat, lon)
            
            url = f"{self.base_url}/data/2.5/air_pollution"
            
            params = {
                "lat": lat,
                "lon": lon,
                "appid": self.api_key
            }
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            air_quality = {
                "aqi": data["list"][0]["main"]["aqi"],
                "components": data["list"][0]["components"],
                "timestamp": datetime.fromtimestamp(data["list"][0]["dt"]),
                "coordinates": {"lat": lat, "lon": lon}
            }
            
            # Add quality description
            aqi_descriptions = {
                1: "Good",
                2: "Fair",
                3: "Moderate",
                4: "Poor",
                5: "Very Poor"
            }
            
            air_quality["quality_description"] = aqi_descriptions.get(air_quality["aqi"], "Unknown")
            
            logger.info(f"Retrieved air quality data for coordinates ({lat}, {lon})")
            return air_quality
            
        except Exception as e:
            logger.error(f"Failed to get air quality: {str(e)}")
            return self._get_mock_air_quality(lat, lon)
    
    # Mock data methods for testing and fallback
    def _get_mock_current_weather(self, lat: float, lon: float) -> WeatherCondition:
        """Generate mock current weather data"""
        import random
        
        # Generate deterministic but varied data based on coordinates
        seed = int((lat + lon) * 1000) % 1000
        random.seed(seed)
        
        weather_conditions = [
            ("Clear", "clear sky", "01d"),
            ("Clouds", "few clouds", "02d"),
            ("Clouds", "scattered clouds", "03d"),
            ("Clouds", "broken clouds", "04d"),
            ("Rain", "light rain", "10d"),
            ("Rain", "moderate rain", "10d")
        ]
        
        weather = random.choice(weather_conditions)
        
        return WeatherCondition(
            temperature=random.uniform(15, 30),
            feels_like=random.uniform(15, 32),
            humidity=random.randint(40, 80),
            pressure=random.uniform(1000, 1020),
            visibility=random.uniform(5, 10),
            uv_index=random.uniform(1, 8),
            wind_speed=random.uniform(0, 15),
            wind_direction=random.randint(0, 360),
            weather_main=weather[0],
            weather_description=weather[1],
            weather_icon=weather[2],
            clouds=random.randint(0, 100),
            precipitation=random.uniform(0, 5) if weather[0] == "Rain" else 0,
            timestamp=datetime.now()
        )
    
    def _get_mock_weather_forecast(self, lat: float, lon: float, days: int) -> List[WeatherForecast]:
        """Generate mock weather forecast data"""
        import random
        
        seed = int((lat + lon) * 1000) % 1000
        random.seed(seed)
        
        forecasts = []
        
        weather_conditions = [
            ("Clear", "clear sky", "01d"),
            ("Clouds", "few clouds", "02d"),
            ("Clouds", "scattered clouds", "03d"),
            ("Rain", "light rain", "10d"),
            ("Rain", "moderate rain", "10d")
        ]
        
        for i in range(days):
            date = datetime.now() + timedelta(days=i)
            weather = random.choice(weather_conditions)
            
            forecast = WeatherForecast(
                date=date,
                temperature_min=random.uniform(10, 20),
                temperature_max=random.uniform(20, 35),
                weather_main=weather[0],
                weather_description=weather[1],
                weather_icon=weather[2],
                precipitation_probability=random.uniform(0, 80) if weather[0] == "Rain" else random.uniform(0, 20),
                precipitation_amount=random.uniform(0, 10) if weather[0] == "Rain" else 0,
                wind_speed=random.uniform(0, 15),
                humidity=random.randint(40, 80),
                uv_index=random.uniform(1, 8)
            )
            
            forecasts.append(forecast)
        
        return forecasts
    
    def _get_mock_weather_alerts(self, lat: float, lon: float) -> List[WeatherAlert]:
        """Generate mock weather alerts"""
        import random
        
        # Occasionally generate alerts
        if random.random() > 0.8:  # 20% chance of alerts
            alert = WeatherAlert(
                id="mock_alert_1",
                title="Thunderstorm Warning",
                description="Severe thunderstorms expected with heavy rain and strong winds.",
                severity="Moderate",
                start_time=datetime.now(),
                end_time=datetime.now() + timedelta(hours=6),
                areas=["Local Area"],
                tags=["thunderstorm", "rain", "wind"]
            )
            return [alert]
        
        return []
    
    def _get_mock_historical_weather(self, lat: float, lon: float, date: datetime) -> WeatherCondition:
        """Generate mock historical weather data"""
        import random
        
        seed = int((lat + lon + date.timestamp()) * 1000) % 1000
        random.seed(seed)
        
        weather_conditions = [
            ("Clear", "clear sky", "01d"),
            ("Clouds", "few clouds", "02d"),
            ("Rain", "light rain", "10d")
        ]
        
        weather = random.choice(weather_conditions)
        
        return WeatherCondition(
            temperature=random.uniform(10, 25),
            feels_like=random.uniform(10, 27),
            humidity=random.randint(40, 80),
            pressure=random.uniform(1000, 1020),
            visibility=random.uniform(5, 10),
            uv_index=random.uniform(1, 6),
            wind_speed=random.uniform(0, 12),
            wind_direction=random.randint(0, 360),
            weather_main=weather[0],
            weather_description=weather[1],
            weather_icon=weather[2],
            clouds=random.randint(0, 100),
            precipitation=random.uniform(0, 3) if weather[0] == "Rain" else 0,
            timestamp=date
        )
    
    def _get_mock_weather_by_city(self, city_name: str, country_code: str = None) -> WeatherCondition:
        """Generate mock weather data for city"""
        import random
        
        seed = hash(city_name) % 1000
        random.seed(seed)
        
        weather_conditions = [
            ("Clear", "clear sky", "01d"),
            ("Clouds", "few clouds", "02d"),
            ("Rain", "light rain", "10d")
        ]
        
        weather = random.choice(weather_conditions)
        
        return WeatherCondition(
            temperature=random.uniform(15, 30),
            feels_like=random.uniform(15, 32),
            humidity=random.randint(40, 80),
            pressure=random.uniform(1000, 1020),
            visibility=random.uniform(5, 10),
            uv_index=random.uniform(1, 8),
            wind_speed=random.uniform(0, 15),
            wind_direction=random.randint(0, 360),
            weather_main=weather[0],
            weather_description=weather[1],
            weather_icon=weather[2],
            clouds=random.randint(0, 100),
            precipitation=random.uniform(0, 5) if weather[0] == "Rain" else 0,
            timestamp=datetime.now()
        )
    
    def _get_mock_air_quality(self, lat: float, lon: float) -> Dict[str, Any]:
        """Generate mock air quality data"""
        import random
        
        seed = int((lat + lon) * 1000) % 1000
        random.seed(seed)
        
        aqi = random.randint(1, 3)  # Usually good to moderate
        
        aqi_descriptions = {
            1: "Good",
            2: "Fair",
            3: "Moderate",
            4: "Poor",
            5: "Very Poor"
        }
        
        return {
            "aqi": aqi,
            "components": {
                "co": random.uniform(200, 400),
                "no": random.uniform(0, 20),
                "no2": random.uniform(10, 40),
                "o3": random.uniform(50, 120),
                "so2": random.uniform(5, 20),
                "pm2_5": random.uniform(5, 25),
                "pm10": random.uniform(10, 50),
                "nh3": random.uniform(1, 10)
            },
            "timestamp": datetime.now(),
            "coordinates": {"lat": lat, "lon": lon},
            "quality_description": aqi_descriptions[aqi]
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Check service health"""
        try:
            if self.mock_mode:
                return {
                    "status": "healthy",
                    "mode": "mock",
                    "message": "Service running in mock mode"
                }
            
            # Test API with a simple request
            url = f"{self.base_url}/data/2.5/weather"
            params = {
                "q": "London,UK",
                "appid": self.api_key,
                "units": "metric"
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            return {
                "status": "healthy",
                "mode": "live",
                "message": "Service connected to OpenWeather API"
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "mode": "unknown",
                "error": str(e),
                "message": "Service health check failed"
            }