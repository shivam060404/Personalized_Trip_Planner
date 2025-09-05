from typing import Dict, Any, List, Optional, Tuple
import json
import asyncio
from datetime import datetime, timedelta
from loguru import logger
import uuid

from semantic_kernel import Kernel
from semantic_kernel.functions import kernel_function
from langchain.tools import BaseTool

from .base_agent import BaseAgent
from models.schemas import (
    TripItinerary, FlightStatus, WeatherAlert, DisruptionEvent,
    FlightDetails, AccommodationDetails, ActivityDetails
)
from services.aviation_service import AviationStackService
from services.weather_service import OpenWeatherService
from services.notification_service import NotificationService
from utils.config import get_settings
from utils.disruption_analyzer import DisruptionAnalyzer

class MonitorAgent(BaseAgent):
    """Agent responsible for monitoring bookings and handling disruptions"""
    
    def __init__(self, name: str, kernel: Kernel):
        super().__init__(
            name=name,
            agent_type="monitor",
            kernel=kernel,
            description="Monitors real-time flight/weather disruptions and suggests recovery alternatives"
        )
        
        self.settings = get_settings()
        self.aviation_service = None
        self.weather_service = None
        self.notification_service = None
        self.disruption_analyzer = None
        
        self.capabilities = [
            "flight_monitoring",
            "weather_monitoring",
            "disruption_detection",
            "alternative_planning",
            "rebooking_suggestions",
            "notification_management",
            "recovery_coordination"
        ]
        
        # Monitoring state
        self.active_monitors = {}
        self.detected_disruptions = {}
        self.recovery_suggestions = {}
        
        # Monitoring intervals
        self.flight_check_interval = 300  # 5 minutes
        self.weather_check_interval = 600  # 10 minutes
        self.disruption_check_interval = 180  # 3 minutes
    
    async def _initialize_resources(self):
        """Initialize monitoring services"""
        try:
            # Initialize services
            self.aviation_service = AviationStackService()
            
            self.weather_service = OpenWeatherService()
            
            self.notification_service = NotificationService()
            
            self.disruption_analyzer = DisruptionAnalyzer()
            
            # Register kernel functions
            self._register_kernel_functions()
            
            # Start background monitoring tasks
            await self._start_monitoring_tasks()
            
            logger.info("Monitor Agent resources initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize Monitor Agent resources: {str(e)}")
            raise
    
    def _register_kernel_functions(self):
        """Register kernel functions for this agent"""
        
        @kernel_function(
            description="Start monitoring a booking for disruptions",
            name="start_monitoring"
        )
        def start_monitoring(booking_data: str, monitoring_config: str = "") -> str:
            """Start monitoring a booking"""
            return self._start_monitoring_sync(booking_data, monitoring_config)
        
        @kernel_function(
            description="Check for flight disruptions and delays",
            name="check_flight_status"
        )
        def check_flight_status(flight_info: str) -> str:
            """Check real-time flight status"""
            return self._check_flight_status_sync(flight_info)
        
        @kernel_function(
            description="Check weather conditions and alerts",
            name="check_weather_alerts"
        )
        def check_weather_alerts(location_data: str, travel_dates: str) -> str:
            """Check weather alerts for travel locations"""
            return self._check_weather_alerts_sync(location_data, travel_dates)
        
        @kernel_function(
            description="Analyze disruption impact and severity",
            name="analyze_disruption"
        )
        def analyze_disruption(disruption_data: str, booking_context: str) -> str:
            """Analyze disruption impact on booking"""
            return self._analyze_disruption_sync(disruption_data, booking_context)
        
        @kernel_function(
            description="Generate alternative options for disrupted bookings",
            name="generate_alternatives"
        )
        def generate_alternatives(disruption_info: str, preferences: str = "") -> str:
            """Generate alternative booking options"""
            return self._generate_alternatives_sync(disruption_info, preferences)
        
        @kernel_function(
            description="Send disruption notifications to travelers",
            name="send_disruption_alert"
        )
        def send_disruption_alert(alert_data: str, notification_channels: str = "all") -> str:
            """Send disruption alerts to travelers"""
            return self._send_disruption_alert_sync(alert_data, notification_channels)
        
        @kernel_function(
            description="Coordinate recovery actions for disrupted bookings",
            name="coordinate_recovery"
        )
        def coordinate_recovery(recovery_plan: str, approval_status: str = "pending") -> str:
            """Coordinate recovery actions"""
            return self._coordinate_recovery_sync(recovery_plan, approval_status)
        
        # Add functions to kernel
        for func_name, func in [
            ("start_monitoring", start_monitoring),
            ("check_flight_status", check_flight_status),
            ("check_weather_alerts", check_weather_alerts),
            ("analyze_disruption", analyze_disruption),
            ("generate_alternatives", generate_alternatives),
            ("send_disruption_alert", send_disruption_alert),
            ("coordinate_recovery", coordinate_recovery)
        ]:
            self.kernel.add_function(
                plugin_name="monitor",
                function=func
            )
    
    async def process(self, booking_data: Dict[str, Any], monitoring_config: Dict = None) -> Dict[str, Any]:
        """Main processing method for monitoring workflow"""
        try:
            booking_id = booking_data.get("booking_id")
            logger.info(f"Starting monitoring for booking: {booking_id}")
            
            # Step 1: Set up monitoring configuration
            monitor_config = await self._setup_monitoring_configuration(booking_data, monitoring_config)
            
            # Step 2: Initialize monitoring for all components
            monitoring_status = await self._initialize_component_monitoring(booking_data, monitor_config)
            
            # Step 3: Perform initial status checks
            initial_status = await self._perform_initial_status_checks(booking_data)
            
            # Step 4: Set up real-time monitoring loops
            monitoring_tasks = await self._setup_monitoring_loops(booking_id, monitor_config)
            
            # Step 5: Configure alert thresholds and notification preferences
            alert_config = await self._configure_alert_system(booking_data, monitor_config)
            
            result = {
                "monitoring_active": True,
                "booking_id": booking_id,
                "monitor_config": monitor_config,
                "monitoring_status": monitoring_status,
                "initial_status": initial_status,
                "active_tasks": len(monitoring_tasks),
                "alert_config": alert_config,
                "started_at": datetime.now(),
                "reasoning": self._generate_monitoring_reasoning(booking_data, monitor_config)
            }
            
            # Store monitoring configuration
            self.active_monitors[booking_id] = {
                "config": monitor_config,
                "status": monitoring_status,
                "tasks": monitoring_tasks,
                "alerts": alert_config,
                "started_at": datetime.now()
            }
            
            logger.info(f"Monitoring started successfully for booking: {booking_id}")
            return result
            
        except Exception as e:
            logger.error(f"Monitoring setup failed: {str(e)}")
            return await self.handle_error(e, {"booking_id": booking_data.get("booking_id")})
    
    async def _setup_monitoring_configuration(self, booking_data: Dict, monitoring_config: Dict = None) -> Dict[str, Any]:
        """Set up monitoring configuration"""
        try:
            default_config = {
                "flight_monitoring": {
                    "enabled": True,
                    "check_interval": self.flight_check_interval,
                    "alert_thresholds": {
                        "delay_minutes": 30,
                        "cancellation_risk": 0.1,
                        "gate_change": True
                    }
                },
                "weather_monitoring": {
                    "enabled": True,
                    "check_interval": self.weather_check_interval,
                    "alert_thresholds": {
                        "severe_weather": True,
                        "visibility_km": 1.0,
                        "wind_speed_kmh": 50,
                        "precipitation_mm": 25
                    }
                },
                "accommodation_monitoring": {
                    "enabled": True,
                    "check_interval": 3600,  # 1 hour
                    "alert_thresholds": {
                        "overbooking_risk": 0.05,
                        "facility_issues": True
                    }
                },
                "activity_monitoring": {
                    "enabled": True,
                    "check_interval": 1800,  # 30 minutes
                    "alert_thresholds": {
                        "cancellation_risk": 0.1,
                        "weather_dependent": True
                    }
                },
                "notification_preferences": {
                    "channels": ["email", "sms", "push"],
                    "urgency_levels": {
                        "low": ["email"],
                        "medium": ["email", "push"],
                        "high": ["email", "sms", "push"]
                    },
                    "quiet_hours": {
                        "start": "22:00",
                        "end": "07:00",
                        "timezone": "UTC"
                    }
                }
            }
            
            # Merge with provided configuration
            if monitoring_config:
                config = {**default_config, **monitoring_config}
            else:
                config = default_config
            
            # Customize based on booking components
            config = await self._customize_config_for_booking(config, booking_data)
            
            return config
            
        except Exception as e:
            logger.error(f"Monitoring configuration setup failed: {str(e)}")
            raise
    
    async def _customize_config_for_booking(self, config: Dict, booking_data: Dict) -> Dict[str, Any]:
        """Customize monitoring configuration based on booking details"""
        try:
            booking_details = booking_data.get("booking_details", {})
            
            # Adjust flight monitoring based on flight count and timing
            flights = booking_details.get("flights", [])
            if len(flights) > 2:  # Multiple flights - increase monitoring frequency
                config["flight_monitoring"]["check_interval"] = 180  # 3 minutes
            
            # Check for international flights - require more monitoring
            for flight in flights:
                if self._is_international_flight(flight):
                    config["flight_monitoring"]["alert_thresholds"]["delay_minutes"] = 15
                    config["weather_monitoring"]["check_interval"] = 300  # 5 minutes
                    break
            
            # Adjust weather monitoring based on destinations
            destinations = self._extract_destinations(booking_data)
            for destination in destinations:
                if self._is_weather_sensitive_destination(destination):
                    config["weather_monitoring"]["alert_thresholds"]["wind_speed_kmh"] = 30
                    config["weather_monitoring"]["alert_thresholds"]["precipitation_mm"] = 15
            
            # Adjust activity monitoring based on outdoor activities
            activities = booking_details.get("activities", [])
            outdoor_activities = [a for a in activities if self._is_outdoor_activity(a)]
            if outdoor_activities:
                config["activity_monitoring"]["check_interval"] = 900  # 15 minutes
                config["weather_monitoring"]["alert_thresholds"]["precipitation_mm"] = 10
            
            return config
            
        except Exception as e:
            logger.error(f"Config customization failed: {str(e)}")
            return config
    
    async def _initialize_component_monitoring(self, booking_data: Dict, config: Dict) -> Dict[str, Any]:
        """Initialize monitoring for all booking components"""
        try:
            monitoring_status = {
                "flights": [],
                "accommodations": [],
                "activities": [],
                "weather_locations": [],
                "total_components": 0,
                "active_monitors": 0
            }
            
            booking_details = booking_data.get("booking_details", {})
            
            # Initialize flight monitoring
            if config["flight_monitoring"]["enabled"]:
                for flight in booking_details.get("flights", []):
                    flight_monitor = await self._initialize_flight_monitor(flight, config)
                    monitoring_status["flights"].append(flight_monitor)
                    monitoring_status["active_monitors"] += 1
            
            # Initialize accommodation monitoring
            if config["accommodation_monitoring"]["enabled"]:
                for accommodation in booking_details.get("accommodations", []):
                    accommodation_monitor = await self._initialize_accommodation_monitor(accommodation, config)
                    monitoring_status["accommodations"].append(accommodation_monitor)
                    monitoring_status["active_monitors"] += 1
            
            # Initialize activity monitoring
            if config["activity_monitoring"]["enabled"]:
                for activity in booking_details.get("activities", []):
                    activity_monitor = await self._initialize_activity_monitor(activity, config)
                    monitoring_status["activities"].append(activity_monitor)
                    monitoring_status["active_monitors"] += 1
            
            # Initialize weather monitoring for all locations
            if config["weather_monitoring"]["enabled"]:
                locations = self._extract_all_locations(booking_data)
                for location in locations:
                    weather_monitor = await self._initialize_weather_monitor(location, config)
                    monitoring_status["weather_locations"].append(weather_monitor)
                    monitoring_status["active_monitors"] += 1
            
            monitoring_status["total_components"] = (
                len(monitoring_status["flights"]) +
                len(monitoring_status["accommodations"]) +
                len(monitoring_status["activities"]) +
                len(monitoring_status["weather_locations"])
            )
            
            return monitoring_status
            
        except Exception as e:
            logger.error(f"Component monitoring initialization failed: {str(e)}")
            raise
    
    async def _initialize_flight_monitor(self, flight: Dict, config: Dict) -> Dict[str, Any]:
        """Initialize monitoring for a specific flight"""
        try:
            monitor_config = {
                "flight_number": flight.get("flight_number"),
                "airline": flight.get("airline"),
                "departure_airport": flight.get("departure", {}).get("airport"),
                "arrival_airport": flight.get("arrival", {}).get("airport"),
                "scheduled_departure": flight.get("departure", {}).get("time"),
                "booking_reference": flight.get("booking_reference"),
                "monitor_id": str(uuid.uuid4()),
                "status": "active",
                "last_check": None,
                "last_status": "unknown",
                "alert_thresholds": config["flight_monitoring"]["alert_thresholds"],
                "check_interval": config["flight_monitoring"]["check_interval"]
            }
            
            return monitor_config
            
        except Exception as e:
            logger.error(f"Flight monitor initialization failed: {str(e)}")
            return {"status": "failed", "error": str(e)}
    
    async def _initialize_accommodation_monitor(self, accommodation: Dict, config: Dict) -> Dict[str, Any]:
        """Initialize monitoring for accommodation"""
        try:
            monitor_config = {
                "property_name": accommodation.get("property_name"),
                "booking_reference": accommodation.get("booking_reference"),
                "check_in_date": accommodation.get("check_in"),
                "check_out_date": accommodation.get("check_out"),
                "monitor_id": str(uuid.uuid4()),
                "status": "active",
                "last_check": None,
                "last_status": "confirmed",
                "alert_thresholds": config["accommodation_monitoring"]["alert_thresholds"],
                "check_interval": config["accommodation_monitoring"]["check_interval"]
            }
            
            return monitor_config
            
        except Exception as e:
            logger.error(f"Accommodation monitor initialization failed: {str(e)}")
            return {"status": "failed", "error": str(e)}
    
    async def _initialize_activity_monitor(self, activity: Dict, config: Dict) -> Dict[str, Any]:
        """Initialize monitoring for activity"""
        try:
            monitor_config = {
                "activity_name": activity.get("activity_name"),
                "booking_reference": activity.get("booking_reference"),
                "date": activity.get("date"),
                "time": activity.get("time"),
                "location": activity.get("location"),
                "monitor_id": str(uuid.uuid4()),
                "status": "active",
                "last_check": None,
                "last_status": "confirmed",
                "weather_dependent": self._is_weather_dependent_activity(activity),
                "alert_thresholds": config["activity_monitoring"]["alert_thresholds"],
                "check_interval": config["activity_monitoring"]["check_interval"]
            }
            
            return monitor_config
            
        except Exception as e:
            logger.error(f"Activity monitor initialization failed: {str(e)}")
            return {"status": "failed", "error": str(e)}
    
    async def _initialize_weather_monitor(self, location: Dict, config: Dict) -> Dict[str, Any]:
        """Initialize weather monitoring for location"""
        try:
            monitor_config = {
                "location_name": location.get("name"),
                "coordinates": location.get("coordinates"),
                "country": location.get("country"),
                "monitor_id": str(uuid.uuid4()),
                "status": "active",
                "last_check": None,
                "last_conditions": None,
                "active_alerts": [],
                "alert_thresholds": config["weather_monitoring"]["alert_thresholds"],
                "check_interval": config["weather_monitoring"]["check_interval"]
            }
            
            return monitor_config
            
        except Exception as e:
            logger.error(f"Weather monitor initialization failed: {str(e)}")
            return {"status": "failed", "error": str(e)}
    
    async def _perform_initial_status_checks(self, booking_data: Dict) -> Dict[str, Any]:
        """Perform initial status checks for all components"""
        try:
            initial_status = {
                "flight_statuses": [],
                "weather_conditions": [],
                "accommodation_status": [],
                "activity_status": [],
                "overall_status": "normal",
                "detected_issues": [],
                "checked_at": datetime.now()
            }
            
            booking_details = booking_data.get("booking_details", {})
            
            # Check flight statuses
            for flight in booking_details.get("flights", []):
                flight_status = await self._check_single_flight_status(flight)
                initial_status["flight_statuses"].append(flight_status)
                
                if flight_status.get("status") in ["delayed", "cancelled"]:
                    initial_status["detected_issues"].append({
                        "type": "flight",
                        "severity": "high" if flight_status.get("status") == "cancelled" else "medium",
                        "description": f"Flight {flight.get('flight_number')} is {flight_status.get('status')}"
                    })
            
            # Check weather conditions
            locations = self._extract_all_locations(booking_data)
            for location in locations:
                weather_status = await self._check_single_location_weather(location)
                initial_status["weather_conditions"].append(weather_status)
                
                if weather_status.get("alerts"):
                    for alert in weather_status["alerts"]:
                        initial_status["detected_issues"].append({
                            "type": "weather",
                            "severity": alert.get("severity", "medium"),
                            "description": f"Weather alert in {location.get('name')}: {alert.get('description')}"
                        })
            
            # Check accommodation status (simulated)
            for accommodation in booking_details.get("accommodations", []):
                accommodation_status = await self._check_single_accommodation_status(accommodation)
                initial_status["accommodation_status"].append(accommodation_status)
            
            # Check activity status (simulated)
            for activity in booking_details.get("activities", []):
                activity_status = await self._check_single_activity_status(activity)
                initial_status["activity_status"].append(activity_status)
            
            # Determine overall status
            if initial_status["detected_issues"]:
                high_severity_issues = [i for i in initial_status["detected_issues"] if i["severity"] == "high"]
                if high_severity_issues:
                    initial_status["overall_status"] = "critical"
                else:
                    initial_status["overall_status"] = "warning"
            
            return initial_status
            
        except Exception as e:
            logger.error(f"Initial status checks failed: {str(e)}")
            return {"overall_status": "error", "error": str(e)}
    
    async def _check_single_flight_status(self, flight: Dict) -> Dict[str, Any]:
        """Check status of a single flight"""
        try:
            flight_number = flight.get("flight_number")
            scheduled_departure = flight.get("departure", {}).get("time")
            
            # Use aviation service to check real-time status
            if self.aviation_service:
                flight_status = await self.aviation_service.get_flight_status(
                    flight_number=flight_number,
                    date=scheduled_departure.date() if scheduled_departure else datetime.now().date()
                )
                
                return {
                    "flight_number": flight_number,
                    "status": flight_status.get("flight_status", "unknown"),
                    "actual_departure": flight_status.get("departure", {}).get("actual"),
                    "actual_arrival": flight_status.get("arrival", {}).get("actual"),
                    "delay_minutes": flight_status.get("departure", {}).get("delay", 0),
                    "gate": flight_status.get("departure", {}).get("gate"),
                    "terminal": flight_status.get("departure", {}).get("terminal"),
                    "last_updated": datetime.now()
                }
            else:
                # Simulate flight status for demo
                import random
                statuses = ["on_time", "on_time", "on_time", "delayed", "on_time"]
                status = random.choice(statuses)
                delay = random.randint(15, 120) if status == "delayed" else 0
                
                return {
                    "flight_number": flight_number,
                    "status": status,
                    "delay_minutes": delay,
                    "gate": f"A{random.randint(1, 30)}",
                    "terminal": random.choice(["1", "2", "3"]),
                    "last_updated": datetime.now()
                }
                
        except Exception as e:
            logger.error(f"Flight status check failed: {str(e)}")
            return {"flight_number": flight.get("flight_number"), "status": "error", "error": str(e)}
    
    async def _check_single_location_weather(self, location: Dict) -> Dict[str, Any]:
        """Check weather conditions for a single location"""
        try:
            location_name = location.get("name")
            coordinates = location.get("coordinates")
            
            # Use weather service to check conditions
            if self.weather_service:
                weather_data = await self.weather_service.get_current_weather(
                    lat=coordinates.get("lat") if coordinates else None,
                    lon=coordinates.get("lon") if coordinates else None,
                    city=location_name
                )
                
                # Check for weather alerts
                alerts = await self.weather_service.get_weather_alerts(
                    lat=coordinates.get("lat") if coordinates else None,
                    lon=coordinates.get("lon") if coordinates else None
                )
                
                return {
                    "location": location_name,
                    "temperature": weather_data.get("main", {}).get("temp"),
                    "conditions": weather_data.get("weather", [{}])[0].get("description"),
                    "wind_speed": weather_data.get("wind", {}).get("speed"),
                    "visibility": weather_data.get("visibility"),
                    "precipitation": weather_data.get("rain", {}).get("1h", 0),
                    "alerts": alerts,
                    "last_updated": datetime.now()
                }
            else:
                # Simulate weather data for demo
                import random
                conditions = ["clear", "partly cloudy", "cloudy", "light rain", "heavy rain"]
                condition = random.choice(conditions)
                
                alerts = []
                if condition == "heavy rain":
                    alerts.append({
                        "severity": "medium",
                        "description": "Heavy rain expected",
                        "start_time": datetime.now(),
                        "end_time": datetime.now() + timedelta(hours=3)
                    })
                
                return {
                    "location": location_name,
                    "temperature": random.randint(15, 30),
                    "conditions": condition,
                    "wind_speed": random.randint(5, 25),
                    "visibility": random.randint(5, 15),
                    "precipitation": random.randint(0, 10) if "rain" in condition else 0,
                    "alerts": alerts,
                    "last_updated": datetime.now()
                }
                
        except Exception as e:
            logger.error(f"Weather check failed: {str(e)}")
            return {"location": location.get("name"), "status": "error", "error": str(e)}
    
    async def _check_single_accommodation_status(self, accommodation: Dict) -> Dict[str, Any]:
        """Check status of accommodation booking"""
        try:
            # Simulate accommodation status check
            import random
            statuses = ["confirmed", "confirmed", "confirmed", "overbooking_risk"]
            status = random.choice(statuses)
            
            return {
                "property_name": accommodation.get("property_name"),
                "booking_reference": accommodation.get("booking_reference"),
                "status": status,
                "check_in_date": accommodation.get("check_in"),
                "issues": ["Potential overbooking situation"] if status == "overbooking_risk" else [],
                "last_updated": datetime.now()
            }
            
        except Exception as e:
            logger.error(f"Accommodation status check failed: {str(e)}")
            return {"property_name": accommodation.get("property_name"), "status": "error", "error": str(e)}
    
    async def _check_single_activity_status(self, activity: Dict) -> Dict[str, Any]:
        """Check status of activity booking"""
        try:
            # Simulate activity status check
            import random
            statuses = ["confirmed", "confirmed", "weather_dependent", "confirmed"]
            status = random.choice(statuses)
            
            return {
                "activity_name": activity.get("activity_name"),
                "booking_reference": activity.get("booking_reference"),
                "status": status,
                "date": activity.get("date"),
                "weather_dependent": self._is_weather_dependent_activity(activity),
                "issues": ["Weather conditions may affect activity"] if status == "weather_dependent" else [],
                "last_updated": datetime.now()
            }
            
        except Exception as e:
            logger.error(f"Activity status check failed: {str(e)}")
            return {"activity_name": activity.get("activity_name"), "status": "error", "error": str(e)}
    
    async def _setup_monitoring_loops(self, booking_id: str, config: Dict) -> List[str]:
        """Set up continuous monitoring loops"""
        try:
            monitoring_tasks = []
            
            # Flight monitoring loop
            if config["flight_monitoring"]["enabled"]:
                task_id = f"flight_monitor_{booking_id}"
                asyncio.create_task(self._flight_monitoring_loop(booking_id, config))
                monitoring_tasks.append(task_id)
            
            # Weather monitoring loop
            if config["weather_monitoring"]["enabled"]:
                task_id = f"weather_monitor_{booking_id}"
                asyncio.create_task(self._weather_monitoring_loop(booking_id, config))
                monitoring_tasks.append(task_id)
            
            # Accommodation monitoring loop
            if config["accommodation_monitoring"]["enabled"]:
                task_id = f"accommodation_monitor_{booking_id}"
                asyncio.create_task(self._accommodation_monitoring_loop(booking_id, config))
                monitoring_tasks.append(task_id)
            
            # Activity monitoring loop
            if config["activity_monitoring"]["enabled"]:
                task_id = f"activity_monitor_{booking_id}"
                asyncio.create_task(self._activity_monitoring_loop(booking_id, config))
                monitoring_tasks.append(task_id)
            
            return monitoring_tasks
            
        except Exception as e:
            logger.error(f"Monitoring loops setup failed: {str(e)}")
            return []
    
    async def _flight_monitoring_loop(self, booking_id: str, config: Dict):
        """Continuous flight monitoring loop"""
        try:
            check_interval = config["flight_monitoring"]["check_interval"]
            
            while booking_id in self.active_monitors:
                monitor_data = self.active_monitors[booking_id]
                flight_monitors = monitor_data["status"]["flights"]
                
                for flight_monitor in flight_monitors:
                    if flight_monitor["status"] == "active":
                        # Check flight status
                        current_status = await self._check_single_flight_status({
                            "flight_number": flight_monitor["flight_number"],
                            "departure": {"time": flight_monitor["scheduled_departure"]}
                        })
                        
                        # Analyze for disruptions
                        disruption = await self._analyze_flight_disruption(
                            flight_monitor, current_status, config
                        )
                        
                        if disruption["detected"]:
                            await self._handle_flight_disruption(
                                booking_id, flight_monitor, disruption
                            )
                        
                        # Update monitor status
                        flight_monitor["last_check"] = datetime.now()
                        flight_monitor["last_status"] = current_status.get("status")
                
                await asyncio.sleep(check_interval)
                
        except Exception as e:
            logger.error(f"Flight monitoring loop failed: {str(e)}")
    
    async def _weather_monitoring_loop(self, booking_id: str, config: Dict):
        """Continuous weather monitoring loop"""
        try:
            check_interval = config["weather_monitoring"]["check_interval"]
            
            while booking_id in self.active_monitors:
                monitor_data = self.active_monitors[booking_id]
                weather_monitors = monitor_data["status"]["weather_locations"]
                
                for weather_monitor in weather_monitors:
                    if weather_monitor["status"] == "active":
                        # Check weather conditions
                        current_weather = await self._check_single_location_weather({
                            "name": weather_monitor["location_name"],
                            "coordinates": weather_monitor["coordinates"]
                        })
                        
                        # Analyze for weather alerts
                        weather_alert = await self._analyze_weather_alert(
                            weather_monitor, current_weather, config
                        )
                        
                        if weather_alert["detected"]:
                            await self._handle_weather_alert(
                                booking_id, weather_monitor, weather_alert
                            )
                        
                        # Update monitor status
                        weather_monitor["last_check"] = datetime.now()
                        weather_monitor["last_conditions"] = current_weather
                
                await asyncio.sleep(check_interval)
                
        except Exception as e:
            logger.error(f"Weather monitoring loop failed: {str(e)}")
    
    async def _accommodation_monitoring_loop(self, booking_id: str, config: Dict):
        """Continuous accommodation monitoring loop"""
        try:
            check_interval = config["accommodation_monitoring"]["check_interval"]
            
            while booking_id in self.active_monitors:
                monitor_data = self.active_monitors[booking_id]
                accommodation_monitors = monitor_data["status"]["accommodations"]
                
                for accommodation_monitor in accommodation_monitors:
                    if accommodation_monitor["status"] == "active":
                        # Check accommodation status
                        current_status = await self._check_single_accommodation_status({
                            "property_name": accommodation_monitor["property_name"],
                            "booking_reference": accommodation_monitor["booking_reference"]
                        })
                        
                        # Analyze for issues
                        if current_status.get("issues"):
                            await self._handle_accommodation_issue(
                                booking_id, accommodation_monitor, current_status
                            )
                        
                        # Update monitor status
                        accommodation_monitor["last_check"] = datetime.now()
                        accommodation_monitor["last_status"] = current_status.get("status")
                
                await asyncio.sleep(check_interval)
                
        except Exception as e:
            logger.error(f"Accommodation monitoring loop failed: {str(e)}")
    
    async def _activity_monitoring_loop(self, booking_id: str, config: Dict):
        """Continuous activity monitoring loop"""
        try:
            check_interval = config["activity_monitoring"]["check_interval"]
            
            while booking_id in self.active_monitors:
                monitor_data = self.active_monitors[booking_id]
                activity_monitors = monitor_data["status"]["activities"]
                
                for activity_monitor in activity_monitors:
                    if activity_monitor["status"] == "active":
                        # Check activity status
                        current_status = await self._check_single_activity_status({
                            "activity_name": activity_monitor["activity_name"],
                            "booking_reference": activity_monitor["booking_reference"],
                            "date": activity_monitor["date"]
                        })
                        
                        # Check weather impact for outdoor activities
                        if activity_monitor["weather_dependent"]:
                            weather_impact = await self._check_weather_impact_on_activity(
                                activity_monitor, config
                            )
                            
                            if weather_impact["affected"]:
                                await self._handle_activity_weather_impact(
                                    booking_id, activity_monitor, weather_impact
                                )
                        
                        # Update monitor status
                        activity_monitor["last_check"] = datetime.now()
                        activity_monitor["last_status"] = current_status.get("status")
                
                await asyncio.sleep(check_interval)
                
        except Exception as e:
            logger.error(f"Activity monitoring loop failed: {str(e)}")
    
    async def _configure_alert_system(self, booking_data: Dict, config: Dict) -> Dict[str, Any]:
        """Configure alert system for the booking"""
        try:
            alert_config = {
                "notification_channels": config["notification_preferences"]["channels"],
                "urgency_mapping": config["notification_preferences"]["urgency_levels"],
                "quiet_hours": config["notification_preferences"]["quiet_hours"],
                "alert_rules": {
                    "flight_delays": {
                        "threshold_minutes": config["flight_monitoring"]["alert_thresholds"]["delay_minutes"],
                        "urgency": "medium"
                    },
                    "flight_cancellations": {
                        "urgency": "high"
                    },
                    "severe_weather": {
                        "urgency": "medium"
                    },
                    "accommodation_issues": {
                        "urgency": "medium"
                    },
                    "activity_cancellations": {
                        "urgency": "low"
                    }
                },
                "escalation_rules": {
                    "no_response_minutes": 30,
                    "escalation_channels": ["sms", "phone"]
                }
            }
            
            return alert_config
            
        except Exception as e:
            logger.error(f"Alert system configuration failed: {str(e)}")
            return {"error": str(e)}
    
    async def _analyze_flight_disruption(self, flight_monitor: Dict, current_status: Dict, config: Dict) -> Dict[str, Any]:
        """Analyze flight status for disruptions"""
        try:
            disruption = {
                "detected": False,
                "type": None,
                "severity": "low",
                "details": {},
                "impact_assessment": {},
                "recommended_actions": []
            }
            
            status = current_status.get("status")
            delay_minutes = current_status.get("delay_minutes", 0)
            threshold_minutes = config["flight_monitoring"]["alert_thresholds"]["delay_minutes"]
            
            # Check for cancellation
            if status == "cancelled":
                disruption.update({
                    "detected": True,
                    "type": "cancellation",
                    "severity": "high",
                    "details": {
                        "flight_number": flight_monitor["flight_number"],
                        "original_departure": flight_monitor["scheduled_departure"],
                        "cancellation_time": datetime.now()
                    },
                    "recommended_actions": [
                        "Find alternative flights",
                        "Notify passenger immediately",
                        "Check rebooking options",
                        "Review accommodation needs"
                    ]
                })
            
            # Check for significant delay
            elif delay_minutes >= threshold_minutes:
                disruption.update({
                    "detected": True,
                    "type": "delay",
                    "severity": "high" if delay_minutes >= 120 else "medium",
                    "details": {
                        "flight_number": flight_monitor["flight_number"],
                        "delay_minutes": delay_minutes,
                        "new_departure_time": current_status.get("actual_departure"),
                        "reason": current_status.get("delay_reason", "Unknown")
                    },
                    "recommended_actions": [
                        "Notify passenger of delay",
                        "Check connecting flights",
                        "Review meal/accommodation vouchers",
                        "Monitor for further updates"
                    ]
                })
            
            # Check for gate changes
            if (current_status.get("gate") and 
                flight_monitor.get("last_gate") and 
                current_status["gate"] != flight_monitor["last_gate"]):
                
                if not disruption["detected"]:
                    disruption.update({
                        "detected": True,
                        "type": "gate_change",
                        "severity": "low"
                    })
                
                disruption["details"]["gate_change"] = {
                    "old_gate": flight_monitor.get("last_gate"),
                    "new_gate": current_status["gate"]
                }
                disruption["recommended_actions"].append("Notify passenger of gate change")
            
            return disruption
            
        except Exception as e:
            logger.error(f"Flight disruption analysis failed: {str(e)}")
            return {"detected": False, "error": str(e)}
    
    async def _analyze_weather_alert(self, weather_monitor: Dict, current_weather: Dict, config: Dict) -> Dict[str, Any]:
        """Analyze weather conditions for alerts"""
        try:
            alert = {
                "detected": False,
                "type": None,
                "severity": "low",
                "details": {},
                "affected_components": [],
                "recommended_actions": []
            }
            
            thresholds = config["weather_monitoring"]["alert_thresholds"]
            
            # Check for severe weather alerts
            weather_alerts = current_weather.get("alerts", [])
            if weather_alerts:
                alert.update({
                    "detected": True,
                    "type": "severe_weather",
                    "severity": "high",
                    "details": {
                        "location": weather_monitor["location_name"],
                        "alerts": weather_alerts,
                        "conditions": current_weather.get("conditions")
                    },
                    "recommended_actions": [
                        "Monitor flight delays",
                        "Check outdoor activity status",
                        "Consider alternative indoor activities",
                        "Notify travelers of conditions"
                    ]
                })
            
            # Check visibility
            visibility = current_weather.get("visibility", 10)
            if visibility < thresholds["visibility_km"]:
                alert.update({
                    "detected": True,
                    "type": "low_visibility",
                    "severity": "medium",
                    "details": {
                        "visibility_km": visibility,
                        "threshold_km": thresholds["visibility_km"]
                    }
                })
                alert["recommended_actions"].append("Monitor flight operations")
            
            # Check wind speed
            wind_speed = current_weather.get("wind_speed", 0)
            if wind_speed > thresholds["wind_speed_kmh"]:
                alert.update({
                    "detected": True,
                    "type": "high_winds",
                    "severity": "medium"
                })
                alert["details"]["wind_speed_kmh"] = wind_speed
                alert["recommended_actions"].append("Check outdoor activity safety")
            
            # Check precipitation
            precipitation = current_weather.get("precipitation", 0)
            if precipitation > thresholds["precipitation_mm"]:
                if not alert["detected"]:
                    alert.update({
                        "detected": True,
                        "type": "heavy_precipitation",
                        "severity": "low"
                    })
                alert["details"]["precipitation_mm"] = precipitation
                alert["recommended_actions"].append("Consider indoor alternatives")
            
            return alert
            
        except Exception as e:
            logger.error(f"Weather alert analysis failed: {str(e)}")
            return {"detected": False, "error": str(e)}
    
    async def _handle_flight_disruption(self, booking_id: str, flight_monitor: Dict, disruption: Dict):
        """Handle detected flight disruption"""
        try:
            disruption_id = str(uuid.uuid4())
            
            # Store disruption
            if booking_id not in self.detected_disruptions:
                self.detected_disruptions[booking_id] = []
            
            disruption_record = {
                "disruption_id": disruption_id,
                "type": "flight",
                "component_id": flight_monitor["monitor_id"],
                "disruption_data": disruption,
                "detected_at": datetime.now(),
                "status": "active",
                "notifications_sent": [],
                "recovery_actions": []
            }
            
            self.detected_disruptions[booking_id].append(disruption_record)
            
            # Send immediate notification
            await self._send_disruption_notification(
                booking_id, disruption_record, urgency="high" if disruption["severity"] == "high" else "medium"
            )
            
            # Generate recovery suggestions
            if disruption["type"] in ["cancellation", "delay"]:
                recovery_suggestions = await self._generate_flight_recovery_options(
                    booking_id, flight_monitor, disruption
                )
                disruption_record["recovery_suggestions"] = recovery_suggestions
            
            logger.info(f"Flight disruption handled: {disruption_id}")
            
        except Exception as e:
            logger.error(f"Flight disruption handling failed: {str(e)}")
    
    async def _handle_weather_alert(self, booking_id: str, weather_monitor: Dict, weather_alert: Dict):
        """Handle detected weather alert"""
        try:
            alert_id = str(uuid.uuid4())
            
            # Store alert
            if booking_id not in self.detected_disruptions:
                self.detected_disruptions[booking_id] = []
            
            alert_record = {
                "disruption_id": alert_id,
                "type": "weather",
                "component_id": weather_monitor["monitor_id"],
                "disruption_data": weather_alert,
                "detected_at": datetime.now(),
                "status": "active",
                "notifications_sent": [],
                "recovery_actions": []
            }
            
            self.detected_disruptions[booking_id].append(alert_record)
            
            # Send notification based on severity
            urgency = "high" if weather_alert["severity"] == "high" else "medium"
            await self._send_disruption_notification(booking_id, alert_record, urgency=urgency)
            
            # Generate weather-related suggestions
            weather_suggestions = await self._generate_weather_recovery_options(
                booking_id, weather_monitor, weather_alert
            )
            alert_record["recovery_suggestions"] = weather_suggestions
            
            logger.info(f"Weather alert handled: {alert_id}")
            
        except Exception as e:
            logger.error(f"Weather alert handling failed: {str(e)}")
    
    async def _send_disruption_notification(self, booking_id: str, disruption_record: Dict, urgency: str = "medium"):
        """Send disruption notification to traveler"""
        try:
            monitor_data = self.active_monitors.get(booking_id, {})
            alert_config = monitor_data.get("alerts", {})
            
            # Determine notification channels based on urgency
            channels = alert_config.get("urgency_mapping", {}).get(urgency, ["email"])
            
            # Check quiet hours
            if self._is_quiet_hours(alert_config.get("quiet_hours", {})) and urgency != "high":
                # Defer non-urgent notifications during quiet hours
                channels = ["email"]  # Only email during quiet hours
            
            notification_data = {
                "booking_id": booking_id,
                "disruption_type": disruption_record["type"],
                "severity": disruption_record["disruption_data"].get("severity"),
                "details": disruption_record["disruption_data"].get("details"),
                "recommended_actions": disruption_record["disruption_data"].get("recommended_actions"),
                "timestamp": datetime.now()
            }
            
            notifications_sent = []
            
            # Send via each channel
            for channel in channels:
                try:
                    if channel == "email":
                        result = await self._send_email_notification(notification_data)
                    elif channel == "sms":
                        result = await self._send_sms_notification(notification_data)
                    elif channel == "push":
                        result = await self._send_push_notification_alert(notification_data)
                    else:
                        continue
                    
                    notifications_sent.append({
                        "channel": channel,
                        "status": result.get("status", "sent"),
                        "sent_at": datetime.now()
                    })
                    
                except Exception as e:
                    logger.error(f"Notification via {channel} failed: {str(e)}")
                    notifications_sent.append({
                        "channel": channel,
                        "status": "failed",
                        "error": str(e),
                        "sent_at": datetime.now()
                    })
            
            disruption_record["notifications_sent"] = notifications_sent
            
        except Exception as e:
            logger.error(f"Disruption notification failed: {str(e)}")
    
    async def _generate_flight_recovery_options(self, booking_id: str, flight_monitor: Dict, disruption: Dict) -> List[Dict[str, Any]]:
        """Generate flight recovery options"""
        try:
            recovery_options = []
            
            if disruption["type"] == "cancellation":
                # Find alternative flights
                alternative_flights = await self._find_alternative_flights(
                    flight_monitor["departure_airport"],
                    flight_monitor["arrival_airport"],
                    flight_monitor["scheduled_departure"]
                )
                
                for alt_flight in alternative_flights:
                    recovery_options.append({
                        "type": "alternative_flight",
                        "priority": "high",
                        "description": f"Alternative flight {alt_flight['flight_number']}",
                        "details": alt_flight,
                        "cost_impact": alt_flight.get("price_difference", 0),
                        "time_impact": alt_flight.get("time_difference_hours", 0)
                    })
            
            elif disruption["type"] == "delay":
                delay_minutes = disruption["details"].get("delay_minutes", 0)
                
                if delay_minutes > 120:  # 2+ hour delay
                    # Suggest alternative flights
                    alternative_flights = await self._find_alternative_flights(
                        flight_monitor["departure_airport"],
                        flight_monitor["arrival_airport"],
                        flight_monitor["scheduled_departure"]
                    )
                    
                    for alt_flight in alternative_flights[:2]:  # Top 2 alternatives
                        recovery_options.append({
                            "type": "alternative_flight",
                            "priority": "medium",
                            "description": f"Earlier flight {alt_flight['flight_number']}",
                            "details": alt_flight,
                            "cost_impact": alt_flight.get("price_difference", 0)
                        })
                
                # Suggest compensation/vouchers
                recovery_options.append({
                    "type": "compensation",
                    "priority": "low",
                    "description": "Request delay compensation and meal vouchers",
                    "details": {
                        "compensation_amount": min(delay_minutes * 2, 600),  # $2 per minute, max $600
                        "meal_voucher": delay_minutes > 180,
                        "hotel_voucher": delay_minutes > 480
                    }
                })
            
            return recovery_options
            
        except Exception as e:
            logger.error(f"Flight recovery options generation failed: {str(e)}")
            return []
    
    async def _generate_weather_recovery_options(self, booking_id: str, weather_monitor: Dict, weather_alert: Dict) -> List[Dict[str, Any]]:
        """Generate weather-related recovery options"""
        try:
            recovery_options = []
            
            if weather_alert["type"] == "severe_weather":
                # Suggest indoor alternatives
                recovery_options.append({
                    "type": "indoor_alternatives",
                    "priority": "medium",
                    "description": "Switch to indoor activities",
                    "details": {
                        "suggested_activities": [
                            "Museums and galleries",
                            "Shopping centers",
                            "Indoor entertainment venues",
                            "Restaurants and cafes"
                        ]
                    }
                })
                
                # Suggest schedule adjustments
                recovery_options.append({
                    "type": "schedule_adjustment",
                    "priority": "low",
                    "description": "Reschedule outdoor activities",
                    "details": {
                        "suggestion": "Move outdoor activities to days with better weather",
                        "flexibility_required": True
                    }
                })
            
            elif weather_alert["type"] in ["heavy_precipitation", "high_winds"]:
                # Suggest protective measures
                recovery_options.append({
                    "type": "protective_measures",
                    "priority": "low",
                    "description": "Weather protection recommendations",
                    "details": {
                        "recommendations": [
                            "Bring waterproof clothing",
                            "Use covered transportation",
                            "Allow extra travel time",
                            "Check activity safety guidelines"
                        ]
                    }
                })
            
            return recovery_options
            
        except Exception as e:
            logger.error(f"Weather recovery options generation failed: {str(e)}")
            return []
    
    async def _find_alternative_flights(self, departure_airport: str, arrival_airport: str, 
                                      original_departure: datetime) -> List[Dict[str, Any]]:
        """Find alternative flights"""
        try:
            # In a real implementation, this would query flight search APIs
            # For demo purposes, generate mock alternatives
            
            import random
            airlines = ["AA", "DL", "UA", "WN", "B6"]
            alternatives = []
            
            for i in range(3):  # Generate 3 alternatives
                airline = random.choice(airlines)
                flight_number = f"{airline}{random.randint(100, 9999)}"
                
                # Generate departure times around original time
                time_offset_hours = random.randint(-4, 8)
                new_departure = original_departure + timedelta(hours=time_offset_hours)
                
                alternative = {
                    "flight_number": flight_number,
                    "airline": airline,
                    "departure_airport": departure_airport,
                    "arrival_airport": arrival_airport,
                    "departure_time": new_departure,
                    "arrival_time": new_departure + timedelta(hours=random.randint(2, 6)),
                    "price_difference": random.randint(-100, 300),
                    "time_difference_hours": time_offset_hours,
                    "availability": "available",
                    "booking_class": "economy",
                    "stops": random.randint(0, 1),
                    "aircraft_type": random.choice(["Boeing 737", "Airbus A320", "Boeing 777"])
                }
                
                alternatives.append(alternative)
            
            # Sort by time difference (prefer earlier flights)
            alternatives.sort(key=lambda x: abs(x["time_difference_hours"]))
            
            return alternatives
            
        except Exception as e:
            logger.error(f"Alternative flight search failed: {str(e)}")
            return []
    
    async def _send_email_notification(self, notification_data: Dict) -> Dict[str, Any]:
        """Send email notification"""
        try:
            # In a real implementation, this would use an email service
            # For demo purposes, simulate email sending
            
            email_content = {
                "to": "traveler@example.com",
                "subject": f"Travel Alert: {notification_data['disruption_type'].title()} Detected",
                "body": f"""
                Dear Traveler,
                
                We've detected a {notification_data['disruption_type']} affecting your booking {notification_data['booking_id']}.
                
                Details: {notification_data['details']}
                
                Recommended Actions:
                {chr(10).join(['- ' + action for action in notification_data['recommended_actions']])}
                
                We're monitoring the situation and will keep you updated.
                
                Best regards,
                AI Trip Planner Team
                """,
                "sent_at": datetime.now()
            }
            
            logger.info(f"Email notification sent for booking {notification_data['booking_id']}")
            return {"status": "sent", "details": email_content}
            
        except Exception as e:
            logger.error(f"Email notification failed: {str(e)}")
            return {"status": "failed", "error": str(e)}
    
    async def _send_sms_notification(self, notification_data: Dict) -> Dict[str, Any]:
        """Send SMS notification"""
        try:
            if self.notification_service:
                sms_message = f"Travel Alert: {notification_data['disruption_type']} detected for booking {notification_data['booking_id'][:8]}. Check email for details."
                
                result = await self.notification_service.send_sms(
                    to_phone="+1234567890",  # In real implementation, get from user profile
                    message=sms_message
                )
                
                return result
            else:
                # Simulate SMS sending
                logger.info(f"SMS notification sent for booking {notification_data['booking_id']}")
                return {"status": "sent", "message_id": str(uuid.uuid4())}
                
        except Exception as e:
            logger.error(f"SMS notification failed: {str(e)}")
            return {"status": "failed", "error": str(e)}
    
    async def _send_push_notification_alert(self, notification_data: Dict) -> Dict[str, Any]:
        """Send push notification"""
        try:
            # In a real implementation, this would use a push notification service
            # For demo purposes, simulate push notification
            
            push_data = {
                "title": f"Travel Alert: {notification_data['disruption_type'].title()}",
                "body": f"Issue detected with your booking. Tap for details.",
                "data": {
                    "booking_id": notification_data['booking_id'],
                    "disruption_type": notification_data['disruption_type'],
                    "severity": notification_data['severity']
                },
                "sent_at": datetime.now()
            }
            
            logger.info(f"Push notification sent for booking {notification_data['booking_id']}")
            return {"status": "sent", "details": push_data}
            
        except Exception as e:
            logger.error(f"Push notification failed: {str(e)}")
            return {"status": "failed", "error": str(e)}
    
    def _is_quiet_hours(self, quiet_hours_config: Dict) -> bool:
        """Check if current time is within quiet hours"""
        try:
            if not quiet_hours_config:
                return False
            
            from datetime import time
            import pytz
            
            timezone = quiet_hours_config.get("timezone", "UTC")
            tz = pytz.timezone(timezone)
            current_time = datetime.now(tz).time()
            
            start_time = time.fromisoformat(quiet_hours_config.get("start", "22:00"))
            end_time = time.fromisoformat(quiet_hours_config.get("end", "07:00"))
            
            if start_time <= end_time:
                return start_time <= current_time <= end_time
            else:  # Quiet hours span midnight
                return current_time >= start_time or current_time <= end_time
                
        except Exception as e:
            logger.error(f"Quiet hours check failed: {str(e)}")
            return False
    
    def _extract_destinations(self, booking_data: Dict) -> List[Dict[str, Any]]:
        """Extract destinations from booking data"""
        try:
            destinations = []
            booking_details = booking_data.get("booking_details", {})
            
            # Extract from flights
            for flight in booking_details.get("flights", []):
                arrival = flight.get("arrival", {})
                if arrival.get("city"):
                    destinations.append({
                        "name": arrival["city"],
                        "country": arrival.get("country"),
                        "airport": arrival.get("airport")
                    })
            
            # Extract from accommodations
            for accommodation in booking_details.get("accommodations", []):
                location = accommodation.get("location", {})
                if location.get("city"):
                    destinations.append({
                        "name": location["city"],
                        "country": location.get("country")
                    })
            
            # Remove duplicates
            unique_destinations = []
            seen_cities = set()
            for dest in destinations:
                city_name = dest["name"]
                if city_name not in seen_cities:
                    unique_destinations.append(dest)
                    seen_cities.add(city_name)
            
            return unique_destinations
            
        except Exception as e:
            logger.error(f"Destination extraction failed: {str(e)}")
            return []
    
    def _extract_all_locations(self, booking_data: Dict) -> List[Dict[str, Any]]:
        """Extract all locations from booking data for weather monitoring"""
        try:
            locations = []
            booking_details = booking_data.get("booking_details", {})
            
            # Extract from flights (both departure and arrival)
            for flight in booking_details.get("flights", []):
                departure = flight.get("departure", {})
                arrival = flight.get("arrival", {})
                
                for location_data in [departure, arrival]:
                    if location_data.get("city"):
                        locations.append({
                            "name": location_data["city"],
                            "country": location_data.get("country"),
                            "coordinates": location_data.get("coordinates")
                        })
            
            # Extract from accommodations
            for accommodation in booking_details.get("accommodations", []):
                location = accommodation.get("location", {})
                if location.get("city"):
                    locations.append({
                        "name": location["city"],
                        "country": location.get("country"),
                        "coordinates": location.get("coordinates")
                    })
            
            # Extract from activities
            for activity in booking_details.get("activities", []):
                location = activity.get("location", {})
                if location.get("city"):
                    locations.append({
                        "name": location["city"],
                        "country": location.get("country"),
                        "coordinates": location.get("coordinates")
                    })
            
            # Remove duplicates
            unique_locations = []
            seen_locations = set()
            for loc in locations:
                location_key = f"{loc['name']}_{loc.get('country', '')}"
                if location_key not in seen_locations:
                    unique_locations.append(loc)
                    seen_locations.add(location_key)
            
            return unique_locations
            
        except Exception as e:
            logger.error(f"Location extraction failed: {str(e)}")
            return []
    
    def _is_international_flight(self, flight: Dict) -> bool:
        """Check if flight is international"""
        try:
            departure_country = flight.get("departure", {}).get("country")
            arrival_country = flight.get("arrival", {}).get("country")
            
            return departure_country != arrival_country
            
        except Exception:
            return False
    
    def get_system_message(self) -> str:
        """Get the system message for the monitor agent"""
        return """
You are a Monitor Agent responsible for real-time monitoring of travel bookings and handling disruptions.

Your primary responsibilities:
1. Monitor flight status and detect delays, cancellations, or gate changes
2. Track weather conditions that might affect travel plans
3. Detect accommodation or activity disruptions
4. Analyze disruption severity and impact
5. Generate recovery options and alternatives
6. Send timely notifications to travelers
7. Coordinate with other agents for rebooking assistance

You have access to:
- Real-time flight tracking APIs
- Weather monitoring services
- Accommodation and activity status systems
- Notification services (email, SMS, push)
- Disruption analysis tools

Always prioritize traveler safety and minimize inconvenience when handling disruptions.
Provide clear, actionable information and multiple recovery options when possible.
"""
    
    def _is_weather_sensitive_destination(self, destination: Dict) -> bool:
        """Check if destination is weather-sensitive"""
        try:
            # List of weather-sensitive regions/countries
            weather_sensitive_regions = [
                "tropical", "monsoon", "hurricane", "typhoon", "cyclone",
                "caribbean", "southeast asia", "florida", "louisiana"
            ]
            
            destination_name = destination.get("name", "").lower()
            country = destination.get("country", "").lower()
            
            for region in weather_sensitive_regions:
                if region in destination_name or region in country:
                    return True
            
            return False
             
        except Exception:
            return False
    
    async def _check_weather_impact_on_activity(self, activity_monitor: Dict, config: Dict) -> Dict[str, Any]:
        """Check weather impact on activity"""
        try:
            location = {
                "name": activity_monitor.get("location", {}).get("city"),
                "coordinates": activity_monitor.get("location", {}).get("coordinates")
            }
            
            weather_data = await self._check_single_location_weather(location)
            
            impact = {
                "affected": False,
                "severity": "low",
                "reasons": [],
                "recommendations": []
            }
            
            # Check precipitation impact
            precipitation = weather_data.get("precipitation", 0)
            if precipitation > 5:  # More than 5mm
                impact["affected"] = True
                impact["severity"] = "medium" if precipitation > 15 else "low"
                impact["reasons"].append(f"Heavy precipitation: {precipitation}mm")
                impact["recommendations"].append("Consider indoor alternatives")
            
            # Check wind impact
            wind_speed = weather_data.get("wind_speed", 0)
            if wind_speed > 25:  # More than 25 km/h
                impact["affected"] = True
                impact["severity"] = "high" if wind_speed > 50 else "medium"
                impact["reasons"].append(f"High winds: {wind_speed} km/h")
                impact["recommendations"].append("Check activity safety guidelines")
            
            # Check weather alerts
            alerts = weather_data.get("alerts", [])
            if alerts:
                impact["affected"] = True
                impact["severity"] = "high"
                impact["reasons"].extend([alert.get("description") for alert in alerts])
                impact["recommendations"].append("Consider postponing outdoor activities")
            
            return impact
            
        except Exception as e:
            logger.error(f"Weather impact check failed: {str(e)}")
            return {"affected": False, "error": str(e)}
    
    async def _handle_accommodation_issue(self, booking_id: str, accommodation_monitor: Dict, status: Dict):
        """Handle accommodation issues"""
        try:
            issue_id = str(uuid.uuid4())
            
            issue_record = {
                "disruption_id": issue_id,
                "type": "accommodation",
                "component_id": accommodation_monitor["monitor_id"],
                "disruption_data": {
                    "type": "accommodation_issue",
                    "severity": "medium",
                    "details": status,
                    "recommended_actions": [
                        "Contact accommodation provider",
                        "Check alternative accommodations",
                        "Review booking terms"
                    ]
                },
                "detected_at": datetime.now(),
                "status": "active"
            }
            
            if booking_id not in self.detected_disruptions:
                self.detected_disruptions[booking_id] = []
            
            self.detected_disruptions[booking_id].append(issue_record)
            
            # Send notification
            await self._send_disruption_notification(booking_id, issue_record, urgency="medium")
            
            logger.info(f"Accommodation issue handled: {issue_id}")
            
        except Exception as e:
            logger.error(f"Accommodation issue handling failed: {str(e)}")
    
    async def _handle_activity_weather_impact(self, booking_id: str, activity_monitor: Dict, weather_impact: Dict):
        """Handle weather impact on activities"""
        try:
            impact_id = str(uuid.uuid4())
            
            impact_record = {
                "disruption_id": impact_id,
                "type": "activity_weather",
                "component_id": activity_monitor["monitor_id"],
                "disruption_data": {
                    "type": "weather_impact",
                    "severity": weather_impact["severity"],
                    "details": weather_impact,
                    "recommended_actions": weather_impact.get("recommendations", [])
                },
                "detected_at": datetime.now(),
                "status": "active"
            }
            
            if booking_id not in self.detected_disruptions:
                self.detected_disruptions[booking_id] = []
            
            self.detected_disruptions[booking_id].append(impact_record)
            
            # Send notification based on severity
            urgency = "high" if weather_impact["severity"] == "high" else "medium"
            await self._send_disruption_notification(booking_id, impact_record, urgency=urgency)
            
            logger.info(f"Activity weather impact handled: {impact_id}")
            
        except Exception as e:
            logger.error(f"Activity weather impact handling failed: {str(e)}")
    
    async def _start_monitoring_tasks(self):
        """Start background monitoring tasks"""
        try:
            # Start general monitoring tasks that run independently
            asyncio.create_task(self._cleanup_expired_monitors())
            asyncio.create_task(self._periodic_health_check())
            
            logger.info("Background monitoring tasks started")
            
        except Exception as e:
            logger.error(f"Failed to start monitoring tasks: {str(e)}")
    
    async def _cleanup_expired_monitors(self):
        """Cleanup expired monitoring sessions"""
        try:
            while True:
                current_time = datetime.now()
                expired_bookings = []
                
                for booking_id, monitor_data in self.active_monitors.items():
                    started_at = monitor_data.get("started_at")
                    if started_at and (current_time - started_at).days > 30:  # 30 days expiry
                        expired_bookings.append(booking_id)
                
                for booking_id in expired_bookings:
                    await self._stop_monitoring(booking_id)
                    logger.info(f"Expired monitoring session cleaned up: {booking_id}")
                
                await asyncio.sleep(3600)  # Check every hour
                
        except Exception as e:
            logger.error(f"Monitor cleanup failed: {str(e)}")
    
    async def _periodic_health_check(self):
        """Perform periodic health checks on monitoring services"""
        try:
            while True:
                # Check service health
                health_status = {
                    "aviation_service": await self._check_service_health(self.aviation_service),
                    "weather_service": await self._check_service_health(self.weather_service),
                    "notification_service": await self._check_service_health(self.notification_service)
                }
                
                # Log health status
                unhealthy_services = [service for service, status in health_status.items() if not status]
                if unhealthy_services:
                    logger.warning(f"Unhealthy monitoring services: {unhealthy_services}")
                
                await asyncio.sleep(1800)  # Check every 30 minutes
                
        except Exception as e:
            logger.error(f"Health check failed: {str(e)}")
    
    async def _check_service_health(self, service) -> bool:
        """Check if a service is healthy"""
        try:
            if service is None:
                return False
            
            # Perform a simple health check (implementation depends on service)
            # For demo purposes, assume services are healthy
            return True
            
        except Exception:
            return False
    
    async def _stop_monitoring(self, booking_id: str):
        """Stop monitoring for a booking"""
        try:
            if booking_id in self.active_monitors:
                monitor_data = self.active_monitors[booking_id]
                
                # Cancel any running tasks
                tasks = monitor_data.get("tasks", [])
                for task_id in tasks:
                    # In a real implementation, you would cancel the actual asyncio tasks
                    pass
                
                # Remove from active monitors
                del self.active_monitors[booking_id]
                
                # Clean up disruption records
                if booking_id in self.detected_disruptions:
                    del self.detected_disruptions[booking_id]
                
                logger.info(f"Monitoring stopped for booking: {booking_id}")
                
        except Exception as e:
            logger.error(f"Failed to stop monitoring: {str(e)}")
    
    def _generate_monitoring_reasoning(self, booking_data: Dict, monitor_config: Dict) -> str:
        """Generate reasoning for monitoring decisions"""
        try:
            reasoning_parts = []
            
            booking_details = booking_data.get("booking_details", {})
            
            # Flight monitoring reasoning
            flights = booking_details.get("flights", [])
            if flights:
                reasoning_parts.append(
                    f"Monitoring {len(flights)} flight(s) with {monitor_config['flight_monitoring']['check_interval']}s intervals"
                )
                
                international_flights = [f for f in flights if self._is_international_flight(f)]
                if international_flights:
                    reasoning_parts.append("Enhanced monitoring for international flights")
            
            # Weather monitoring reasoning
            locations = self._extract_all_locations(booking_data)
            if locations:
                reasoning_parts.append(
                    f"Weather monitoring for {len(locations)} location(s)"
                )
                
                sensitive_destinations = [d for d in locations if self._is_weather_sensitive_destination(d)]
                if sensitive_destinations:
                    reasoning_parts.append("Increased weather sensitivity for tropical/storm-prone regions")
            
            # Activity monitoring reasoning
            activities = booking_details.get("activities", [])
            outdoor_activities = [a for a in activities if self._is_outdoor_activity(a)]
            if outdoor_activities:
                reasoning_parts.append(
                    f"Weather-dependent monitoring for {len(outdoor_activities)} outdoor activity(ies)"
                )
            
            # Notification reasoning
            notification_channels = monitor_config.get("notification_preferences", {}).get("channels", [])
            reasoning_parts.append(
                f"Multi-channel notifications configured: {', '.join(notification_channels)}"
            )
            
            return "; ".join(reasoning_parts)
            
        except Exception as e:
            logger.error(f"Monitoring reasoning generation failed: {str(e)}")
            return "Standard monitoring configuration applied"
    
    # Synchronous wrapper methods for kernel functions
    def _start_monitoring_sync(self, booking_data: str, monitoring_config: str = "") -> str:
        """Synchronous wrapper for start_monitoring"""
        try:
            booking_dict = json.loads(booking_data)
            config_dict = json.loads(monitoring_config) if monitoring_config else {}
            
            # Run async method in event loop
            import asyncio
            try:
                loop = asyncio.get_event_loop()
                result = loop.run_until_complete(self.process(booking_dict, config_dict))
            except RuntimeError:
                # If no event loop is running, create a new one
                result = asyncio.run(self.process(booking_dict, config_dict))
            
            return json.dumps(result, default=str)
            
        except Exception as e:
            logger.error(f"Start monitoring sync failed: {str(e)}")
            return json.dumps({"error": str(e)})
    
    def _check_flight_status_sync(self, flight_info: str) -> str:
        """Synchronous wrapper for check_flight_status"""
        try:
            flight_dict = json.loads(flight_info)
            
            import asyncio
            try:
                loop = asyncio.get_event_loop()
                result = loop.run_until_complete(self._check_single_flight_status(flight_dict))
            except RuntimeError:
                result = asyncio.run(self._check_single_flight_status(flight_dict))
            
            return json.dumps(result, default=str)
            
        except Exception as e:
            logger.error(f"Check flight status sync failed: {str(e)}")
            return json.dumps({"error": str(e)})
    
    def _check_weather_alerts_sync(self, location_data: str, travel_dates: str) -> str:
        """Synchronous wrapper for check_weather_alerts"""
        try:
            location_dict = json.loads(location_data)
            
            import asyncio
            try:
                loop = asyncio.get_event_loop()
                result = loop.run_until_complete(self._check_single_location_weather(location_dict))
            except RuntimeError:
                result = asyncio.run(self._check_single_location_weather(location_dict))
            
            return json.dumps(result, default=str)
            
        except Exception as e:
            logger.error(f"Check weather alerts sync failed: {str(e)}")
            return json.dumps({"error": str(e)})
    
    def _analyze_disruption_sync(self, disruption_data: str, booking_context: str) -> str:
        """Synchronous wrapper for analyze_disruption"""
        try:
            disruption_dict = json.loads(disruption_data)
            context_dict = json.loads(booking_context)
            
            # Perform disruption analysis
            analysis = {
                "disruption_type": disruption_dict.get("type"),
                "severity": disruption_dict.get("severity", "medium"),
                "impact_assessment": {
                    "affected_components": disruption_dict.get("affected_components", []),
                    "estimated_delay_hours": disruption_dict.get("delay_hours", 0),
                    "cost_impact": disruption_dict.get("cost_impact", 0),
                    "passenger_impact": "high" if disruption_dict.get("severity") == "high" else "medium"
                },
                "recommended_actions": disruption_dict.get("recommended_actions", []),
                "recovery_options": disruption_dict.get("recovery_suggestions", []),
                "analyzed_at": datetime.now()
            }
            
            return json.dumps(analysis, default=str)
            
        except Exception as e:
            logger.error(f"Analyze disruption sync failed: {str(e)}")
            return json.dumps({"error": str(e)})
    
    def _generate_alternatives_sync(self, disruption_info: str, preferences: str = "") -> str:
        """Synchronous wrapper for generate_alternatives"""
        try:
            disruption_dict = json.loads(disruption_info)
            preferences_dict = json.loads(preferences) if preferences else {}
            
            import asyncio
            try:
                loop = asyncio.get_event_loop()
                if disruption_dict.get("type") == "flight":
                    result = loop.run_until_complete(
                        self._generate_flight_recovery_options(
                            disruption_dict.get("booking_id"),
                            disruption_dict.get("flight_monitor", {}),
                            disruption_dict
                        )
                    )
                else:
                    result = loop.run_until_complete(
                        self._generate_weather_recovery_options(
                            disruption_dict.get("booking_id"),
                            disruption_dict.get("weather_monitor", {}),
                            disruption_dict
                        )
                    )
            except RuntimeError:
                if disruption_dict.get("type") == "flight":
                    result = asyncio.run(
                        self._generate_flight_recovery_options(
                            disruption_dict.get("booking_id"),
                            disruption_dict.get("flight_monitor", {}),
                            disruption_dict
                        )
                    )
                else:
                    result = asyncio.run(
                        self._generate_weather_recovery_options(
                            disruption_dict.get("booking_id"),
                            disruption_dict.get("weather_monitor", {}),
                            disruption_dict
                        )
                    )
            
            return json.dumps(result, default=str)
            
        except Exception as e:
            logger.error(f"Generate alternatives sync failed: {str(e)}")
            return json.dumps({"error": str(e)})
    
    def _send_disruption_alert_sync(self, alert_data: str, notification_channels: str = "all") -> str:
        """Synchronous wrapper for send_disruption_alert"""
        try:
            alert_dict = json.loads(alert_data)
            
            import asyncio
            try:
                loop = asyncio.get_event_loop()
                result = loop.run_until_complete(
                    self._send_disruption_notification(
                        alert_dict.get("booking_id"),
                        alert_dict,
                        alert_dict.get("urgency", "medium")
                    )
                )
            except RuntimeError:
                result = asyncio.run(
                    self._send_disruption_notification(
                        alert_dict.get("booking_id"),
                        alert_dict,
                        alert_dict.get("urgency", "medium")
                    )
                )
            
            return json.dumps({"status": "sent", "channels": notification_channels}, default=str)
            
        except Exception as e:
            logger.error(f"Send disruption alert sync failed: {str(e)}")
            return json.dumps({"error": str(e)})
    
    def _coordinate_recovery_sync(self, recovery_plan: str, approval_status: str = "pending") -> str:
        """Synchronous wrapper for coordinate_recovery"""
        try:
            recovery_dict = json.loads(recovery_plan)
            
            coordination_result = {
                "recovery_id": str(uuid.uuid4()),
                "plan": recovery_dict,
                "approval_status": approval_status,
                "coordination_steps": [
                    "Recovery plan validated",
                    "Alternative options identified",
                    "Stakeholder notifications sent",
                    "Awaiting user approval" if approval_status == "pending" else "Executing recovery actions"
                ],
                "estimated_completion": datetime.now() + timedelta(hours=2),
                "coordinated_at": datetime.now()
            }
            
            return json.dumps(coordination_result, default=str)
            
        except Exception as e:
            logger.error(f"Coordinate recovery sync failed: {str(e)}")
            return json.dumps({"error": str(e)})
    
    def _is_outdoor_activity(self, activity: Dict) -> bool:
        """Check if activity is outdoor"""
        try:
            outdoor_keywords = [
                "hiking", "beach", "outdoor", "park", "garden", "safari",
                "tour", "walking", "cycling", "boat", "sailing", "fishing",
                "camping", "picnic", "festival", "market", "street"
            ]
            
            activity_name = activity.get("activity_name", "").lower()
            description = activity.get("description", "").lower()
            
            for keyword in outdoor_keywords:
                if keyword in activity_name or keyword in description:
                    return True
            
            return False
            
        except Exception:
            return False
    
    def _is_weather_dependent_activity(self, activity: Dict) -> bool:
        """Check if activity is weather-dependent"""
        try:
            weather_dependent_keywords = [
                "outdoor", "beach", "hiking", "cycling", "boat", "sailing",
                "picnic", "festival", "market", "tour", "walking", "park",
                "garden", "safari", "fishing", "camping", "sports"
            ]
            
            activity_name = activity.get("activity_name", "").lower()
            description = activity.get("description", "").lower()
            category = activity.get("category", "").lower()
            
            for keyword in weather_dependent_keywords:
                if keyword in activity_name or keyword in description or keyword in category:
                    return True
            
            return False
            
        except Exception:
            return False