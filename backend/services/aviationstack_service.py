import os
import json
import logging
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class FlightStatus:
    """Flight status data structure"""
    flight_iata: str
    flight_icao: str
    flight_number: str
    airline_name: str
    airline_iata: str
    airline_icao: str
    status: str
    departure_airport: str
    departure_iata: str
    departure_icao: str
    departure_terminal: Optional[str]
    departure_gate: Optional[str]
    departure_scheduled: datetime
    departure_estimated: Optional[datetime]
    departure_actual: Optional[datetime]
    departure_delay: Optional[int]
    arrival_airport: str
    arrival_iata: str
    arrival_icao: str
    arrival_terminal: Optional[str]
    arrival_gate: Optional[str]
    arrival_scheduled: datetime
    arrival_estimated: Optional[datetime]
    arrival_actual: Optional[datetime]
    arrival_delay: Optional[int]
    aircraft_type: Optional[str]
    aircraft_registration: Optional[str]
    live_latitude: Optional[float]
    live_longitude: Optional[float]
    live_altitude: Optional[float]
    live_speed: Optional[float]
    live_direction: Optional[float]
    updated_at: datetime

@dataclass
class Airport:
    """Airport information data structure"""
    name: str
    iata_code: str
    icao_code: str
    country: str
    city: str
    timezone: str
    latitude: float
    longitude: float

@dataclass
class Airline:
    """Airline information data structure"""
    name: str
    iata_code: str
    icao_code: str
    country: str
    fleet_size: Optional[int]
    hub_airports: List[str]

class AviationStackService:
    """Service for AviationStack API integration"""
    
    def __init__(self):
        self.api_key = os.getenv("AVIATIONSTACK_API_KEY")
        self.base_url = "http://api.aviationstack.com/v1"
        
        if not self.api_key:
            logger.warning("AviationStack API key not found. Service will use mock data.")
            self.mock_mode = True
        else:
            self.mock_mode = False
    
    async def get_flight_status(self, flight_iata: str, date: str = None) -> Optional[FlightStatus]:
        """Get real-time flight status"""
        try:
            if self.mock_mode:
                return self._get_mock_flight_status(flight_iata, date)
            
            url = f"{self.base_url}/flights"
            
            params = {
                "access_key": self.api_key,
                "flight_iata": flight_iata,
                "limit": 1
            }
            
            if date:
                params["flight_date"] = date
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            if not data.get("data"):
                logger.warning(f"No flight data found for {flight_iata}")
                return self._get_mock_flight_status(flight_iata, date)
            
            flight_data = data["data"][0]
            flight_status = self._parse_flight_status(flight_data)
            
            logger.info(f"Retrieved flight status for {flight_iata}")
            return flight_status
            
        except Exception as e:
            logger.error(f"Failed to get flight status for {flight_iata}: {str(e)}")
            return self._get_mock_flight_status(flight_iata, date)
    
    async def get_flights_by_route(self, 
                                 departure_iata: str, 
                                 arrival_iata: str, 
                                 date: str = None,
                                 limit: int = 10) -> List[FlightStatus]:
        """Get flights by route"""
        try:
            if self.mock_mode:
                return self._get_mock_flights_by_route(departure_iata, arrival_iata, date, limit)
            
            url = f"{self.base_url}/flights"
            
            params = {
                "access_key": self.api_key,
                "dep_iata": departure_iata,
                "arr_iata": arrival_iata,
                "limit": limit
            }
            
            if date:
                params["flight_date"] = date
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            flights = []
            for flight_data in data.get("data", []):
                flight_status = self._parse_flight_status(flight_data)
                if flight_status:
                    flights.append(flight_status)
            
            logger.info(f"Retrieved {len(flights)} flights for route {departure_iata} to {arrival_iata}")
            return flights
            
        except Exception as e:
            logger.error(f"Failed to get flights by route: {str(e)}")
            return self._get_mock_flights_by_route(departure_iata, arrival_iata, date, limit)
    
    async def get_airport_info(self, iata_code: str) -> Optional[Airport]:
        """Get airport information"""
        try:
            if self.mock_mode:
                return self._get_mock_airport_info(iata_code)
            
            url = f"{self.base_url}/airports"
            
            params = {
                "access_key": self.api_key,
                "iata_code": iata_code
            }
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            if not data.get("data"):
                logger.warning(f"No airport data found for {iata_code}")
                return self._get_mock_airport_info(iata_code)
            
            airport_data = data["data"][0]
            
            airport = Airport(
                name=airport_data["airport_name"],
                iata_code=airport_data["iata_code"],
                icao_code=airport_data["icao_code"],
                country=airport_data["country_name"],
                city=airport_data["city_name"],
                timezone=airport_data.get("timezone", "UTC"),
                latitude=float(airport_data.get("latitude", 0)),
                longitude=float(airport_data.get("longitude", 0))
            )
            
            logger.info(f"Retrieved airport info for {iata_code}")
            return airport
            
        except Exception as e:
            logger.error(f"Failed to get airport info for {iata_code}: {str(e)}")
            return self._get_mock_airport_info(iata_code)
    
    async def get_airline_info(self, iata_code: str) -> Optional[Airline]:
        """Get airline information"""
        try:
            if self.mock_mode:
                return self._get_mock_airline_info(iata_code)
            
            url = f"{self.base_url}/airlines"
            
            params = {
                "access_key": self.api_key,
                "iata_code": iata_code
            }
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            if not data.get("data"):
                logger.warning(f"No airline data found for {iata_code}")
                return self._get_mock_airline_info(iata_code)
            
            airline_data = data["data"][0]
            
            airline = Airline(
                name=airline_data["airline_name"],
                iata_code=airline_data["iata_code"],
                icao_code=airline_data["icao_code"],
                country=airline_data["country_name"],
                fleet_size=airline_data.get("fleet_size"),
                hub_airports=airline_data.get("hub_airports", [])
            )
            
            logger.info(f"Retrieved airline info for {iata_code}")
            return airline
            
        except Exception as e:
            logger.error(f"Failed to get airline info for {iata_code}: {str(e)}")
            return self._get_mock_airline_info(iata_code)
    
    async def get_live_flights(self, 
                             limit: int = 100,
                             offset: int = 0,
                             airline_iata: str = None,
                             flight_status: str = None) -> List[FlightStatus]:
        """Get live flight data"""
        try:
            if self.mock_mode:
                return self._get_mock_live_flights(limit, offset, airline_iata, flight_status)
            
            url = f"{self.base_url}/flights"
            
            params = {
                "access_key": self.api_key,
                "limit": limit,
                "offset": offset
            }
            
            if airline_iata:
                params["airline_iata"] = airline_iata
            
            if flight_status:
                params["flight_status"] = flight_status
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            flights = []
            for flight_data in data.get("data", []):
                flight_status_obj = self._parse_flight_status(flight_data)
                if flight_status_obj:
                    flights.append(flight_status_obj)
            
            logger.info(f"Retrieved {len(flights)} live flights")
            return flights
            
        except Exception as e:
            logger.error(f"Failed to get live flights: {str(e)}")
            return self._get_mock_live_flights(limit, offset, airline_iata, flight_status)
    
    async def check_flight_disruptions(self, flight_iata: str, date: str = None) -> Dict[str, Any]:
        """Check for flight disruptions and delays"""
        try:
            flight_status = await self.get_flight_status(flight_iata, date)
            
            if not flight_status:
                return {
                    "flight_iata": flight_iata,
                    "disrupted": False,
                    "message": "Flight not found"
                }
            
            disruptions = []
            severity = "low"
            
            # Check departure delays
            if flight_status.departure_delay and flight_status.departure_delay > 15:
                disruptions.append({
                    "type": "departure_delay",
                    "delay_minutes": flight_status.departure_delay,
                    "message": f"Departure delayed by {flight_status.departure_delay} minutes"
                })
                
                if flight_status.departure_delay > 60:
                    severity = "high"
                elif flight_status.departure_delay > 30:
                    severity = "medium"
            
            # Check arrival delays
            if flight_status.arrival_delay and flight_status.arrival_delay > 15:
                disruptions.append({
                    "type": "arrival_delay",
                    "delay_minutes": flight_status.arrival_delay,
                    "message": f"Arrival delayed by {flight_status.arrival_delay} minutes"
                })
                
                if flight_status.arrival_delay > 60:
                    severity = "high"
                elif flight_status.arrival_delay > 30 and severity == "low":
                    severity = "medium"
            
            # Check flight status
            if flight_status.status.lower() in ["cancelled", "canceled"]:
                disruptions.append({
                    "type": "cancellation",
                    "message": "Flight has been cancelled"
                })
                severity = "critical"
            
            elif flight_status.status.lower() in ["diverted"]:
                disruptions.append({
                    "type": "diversion",
                    "message": "Flight has been diverted"
                })
                severity = "high"
            
            return {
                "flight_iata": flight_iata,
                "disrupted": len(disruptions) > 0,
                "severity": severity,
                "disruptions": disruptions,
                "current_status": flight_status.status,
                "last_updated": flight_status.updated_at.isoformat(),
                "recommendations": self._generate_disruption_recommendations(disruptions, severity)
            }
            
        except Exception as e:
            logger.error(f"Failed to check flight disruptions for {flight_iata}: {str(e)}")
            return {
                "flight_iata": flight_iata,
                "disrupted": False,
                "error": str(e),
                "message": "Unable to check flight status"
            }
    
    def _parse_flight_status(self, flight_data: Dict) -> Optional[FlightStatus]:
        """Parse AviationStack flight data"""
        try:
            def parse_datetime(dt_str):
                if not dt_str:
                    return None
                try:
                    return datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
                except:
                    return None
            
            departure = flight_data.get("departure", {})
            arrival = flight_data.get("arrival", {})
            airline = flight_data.get("airline", {})
            flight = flight_data.get("flight", {})
            aircraft = flight_data.get("aircraft", {})
            live = flight_data.get("live", {})
            
            # Calculate delays
            departure_delay = None
            if departure.get("scheduled") and departure.get("estimated"):
                scheduled = parse_datetime(departure["scheduled"])
                estimated = parse_datetime(departure["estimated"])
                if scheduled and estimated:
                    departure_delay = int((estimated - scheduled).total_seconds() / 60)
            
            arrival_delay = None
            if arrival.get("scheduled") and arrival.get("estimated"):
                scheduled = parse_datetime(arrival["scheduled"])
                estimated = parse_datetime(arrival["estimated"])
                if scheduled and estimated:
                    arrival_delay = int((estimated - scheduled).total_seconds() / 60)
            
            flight_status = FlightStatus(
                flight_iata=flight.get("iata", ""),
                flight_icao=flight.get("icao", ""),
                flight_number=flight.get("number", ""),
                airline_name=airline.get("name", ""),
                airline_iata=airline.get("iata", ""),
                airline_icao=airline.get("icao", ""),
                status=flight_data.get("flight_status", "unknown"),
                departure_airport=departure.get("airport", ""),
                departure_iata=departure.get("iata", ""),
                departure_icao=departure.get("icao", ""),
                departure_terminal=departure.get("terminal"),
                departure_gate=departure.get("gate"),
                departure_scheduled=parse_datetime(departure.get("scheduled")),
                departure_estimated=parse_datetime(departure.get("estimated")),
                departure_actual=parse_datetime(departure.get("actual")),
                departure_delay=departure_delay,
                arrival_airport=arrival.get("airport", ""),
                arrival_iata=arrival.get("iata", ""),
                arrival_icao=arrival.get("icao", ""),
                arrival_terminal=arrival.get("terminal"),
                arrival_gate=arrival.get("gate"),
                arrival_scheduled=parse_datetime(arrival.get("scheduled")),
                arrival_estimated=parse_datetime(arrival.get("estimated")),
                arrival_actual=parse_datetime(arrival.get("actual")),
                arrival_delay=arrival_delay,
                aircraft_type=aircraft.get("iata"),
                aircraft_registration=aircraft.get("registration"),
                live_latitude=live.get("latitude"),
                live_longitude=live.get("longitude"),
                live_altitude=live.get("altitude"),
                live_speed=live.get("speed_horizontal"),
                live_direction=live.get("direction"),
                updated_at=parse_datetime(live.get("updated")) or datetime.now()
            )
            
            return flight_status
            
        except Exception as e:
            logger.error(f"Failed to parse flight status: {str(e)}")
            return None
    
    def _generate_disruption_recommendations(self, disruptions: List[Dict], severity: str) -> List[str]:
        """Generate recommendations based on disruptions"""
        recommendations = []
        
        if severity == "critical":
            recommendations.extend([
                "Contact airline immediately for rebooking options",
                "Check for alternative flights with other airlines",
                "Consider ground transportation if distance permits",
                "Review travel insurance coverage for cancellations"
            ])
        
        elif severity == "high":
            recommendations.extend([
                "Monitor flight status closely for updates",
                "Consider rebooking to earlier or later flights",
                "Check with airline for meal vouchers or accommodation",
                "Notify connecting flights or ground transportation"
            ])
        
        elif severity == "medium":
            recommendations.extend([
                "Allow extra time for connections",
                "Check in online to save time at airport",
                "Monitor for further updates",
                "Consider arriving at airport slightly later"
            ])
        
        else:
            recommendations.extend([
                "Continue with normal travel plans",
                "Monitor for any last-minute changes"
            ])
        
        return recommendations
    
    # Mock data methods for testing and fallback
    def _get_mock_flight_status(self, flight_iata: str, date: str = None) -> FlightStatus:
        """Generate mock flight status data"""
        import random
        
        seed = hash(flight_iata) % 1000
        random.seed(seed)
        
        now = datetime.now()
        scheduled_departure = now + timedelta(hours=random.randint(1, 12))
        scheduled_arrival = scheduled_departure + timedelta(hours=random.randint(2, 8))
        
        # Simulate some delays
        delay_chance = random.random()
        departure_delay = random.randint(0, 120) if delay_chance > 0.7 else 0
        arrival_delay = departure_delay + random.randint(-15, 30) if departure_delay > 0 else 0
        
        statuses = ["scheduled", "active", "landed", "cancelled", "incident", "diverted"]
        status = random.choice(statuses)
        
        airlines = [
            ("American Airlines", "AA", "AAL"),
            ("Delta Air Lines", "DL", "DAL"),
            ("United Airlines", "UA", "UAL"),
            ("British Airways", "BA", "BAW"),
            ("Lufthansa", "LH", "DLH")
        ]
        
        airline = random.choice(airlines)
        
        airports = [
            ("John F. Kennedy International Airport", "JFK", "KJFK"),
            ("Los Angeles International Airport", "LAX", "KLAX"),
            ("London Heathrow Airport", "LHR", "EGLL"),
            ("Frankfurt Airport", "FRA", "EDDF"),
            ("Tokyo Haneda Airport", "HND", "RJTT")
        ]
        
        dep_airport = random.choice(airports)
        arr_airport = random.choice([a for a in airports if a != dep_airport])
        
        return FlightStatus(
            flight_iata=flight_iata,
            flight_icao=f"{airline[2]}{random.randint(100, 999)}",
            flight_number=str(random.randint(100, 9999)),
            airline_name=airline[0],
            airline_iata=airline[1],
            airline_icao=airline[2],
            status=status,
            departure_airport=dep_airport[0],
            departure_iata=dep_airport[1],
            departure_icao=dep_airport[2],
            departure_terminal=f"Terminal {random.randint(1, 5)}",
            departure_gate=f"{random.choice(['A', 'B', 'C'])}{random.randint(1, 50)}",
            departure_scheduled=scheduled_departure,
            departure_estimated=scheduled_departure + timedelta(minutes=departure_delay) if departure_delay > 0 else None,
            departure_actual=None,
            departure_delay=departure_delay if departure_delay > 0 else None,
            arrival_airport=arr_airport[0],
            arrival_iata=arr_airport[1],
            arrival_icao=arr_airport[2],
            arrival_terminal=f"Terminal {random.randint(1, 5)}",
            arrival_gate=f"{random.choice(['A', 'B', 'C'])}{random.randint(1, 50)}",
            arrival_scheduled=scheduled_arrival,
            arrival_estimated=scheduled_arrival + timedelta(minutes=arrival_delay) if arrival_delay > 0 else None,
            arrival_actual=None,
            arrival_delay=arrival_delay if arrival_delay > 0 else None,
            aircraft_type=random.choice(["B737", "A320", "B777", "A350", "B787"]),
            aircraft_registration=f"N{random.randint(100, 999)}{random.choice(['AA', 'BB', 'CC'])}",
            live_latitude=random.uniform(30, 60),
            live_longitude=random.uniform(-120, 10),
            live_altitude=random.uniform(30000, 42000),
            live_speed=random.uniform(400, 600),
            live_direction=random.uniform(0, 360),
            updated_at=now
        )
    
    def _get_mock_flights_by_route(self, departure_iata: str, arrival_iata: str, date: str = None, limit: int = 10) -> List[FlightStatus]:
        """Generate mock flights by route"""
        flights = []
        
        for i in range(min(limit, 5)):
            flight_iata = f"{departure_iata}{arrival_iata}{i+1}"
            flight = self._get_mock_flight_status(flight_iata, date)
            # Override airports to match route
            flight.departure_iata = departure_iata
            flight.arrival_iata = arrival_iata
            flights.append(flight)
        
        return flights
    
    def _get_mock_airport_info(self, iata_code: str) -> Airport:
        """Generate mock airport information"""
        import random
        
        seed = hash(iata_code) % 1000
        random.seed(seed)
        
        mock_airports = {
            "JFK": ("John F. Kennedy International Airport", "KJFK", "United States", "New York", 40.6413, -73.7781),
            "LAX": ("Los Angeles International Airport", "KLAX", "United States", "Los Angeles", 33.9425, -118.4081),
            "LHR": ("London Heathrow Airport", "EGLL", "United Kingdom", "London", 51.4700, -0.4543),
            "FRA": ("Frankfurt Airport", "EDDF", "Germany", "Frankfurt", 50.0379, 8.5622),
            "HND": ("Tokyo Haneda Airport", "RJTT", "Japan", "Tokyo", 35.5494, 139.7798)
        }
        
        if iata_code in mock_airports:
            data = mock_airports[iata_code]
            return Airport(
                name=data[0],
                iata_code=iata_code,
                icao_code=data[1],
                country=data[2],
                city=data[3],
                timezone="UTC",
                latitude=data[4],
                longitude=data[5]
            )
        
        # Generate random airport data
        return Airport(
            name=f"{iata_code} International Airport",
            iata_code=iata_code,
            icao_code=f"K{iata_code}",
            country="Unknown",
            city="Unknown",
            timezone="UTC",
            latitude=random.uniform(-90, 90),
            longitude=random.uniform(-180, 180)
        )
    
    def _get_mock_airline_info(self, iata_code: str) -> Airline:
        """Generate mock airline information"""
        mock_airlines = {
            "AA": ("American Airlines", "AAL", "United States", 800, ["DFW", "CLT", "PHX"]),
            "DL": ("Delta Air Lines", "DAL", "United States", 750, ["ATL", "DTW", "MSP"]),
            "UA": ("United Airlines", "UAL", "United States", 700, ["ORD", "DEN", "IAH"]),
            "BA": ("British Airways", "BAW", "United Kingdom", 250, ["LHR", "LGW"]),
            "LH": ("Lufthansa", "DLH", "Germany", 300, ["FRA", "MUC"])
        }
        
        if iata_code in mock_airlines:
            data = mock_airlines[iata_code]
            return Airline(
                name=data[0],
                iata_code=iata_code,
                icao_code=data[1],
                country=data[2],
                fleet_size=data[3],
                hub_airports=data[4]
            )
        
        return Airline(
            name=f"{iata_code} Airlines",
            iata_code=iata_code,
            icao_code=f"{iata_code}L",
            country="Unknown",
            fleet_size=100,
            hub_airports=[]
        )
    
    def _get_mock_live_flights(self, limit: int = 100, offset: int = 0, airline_iata: str = None, flight_status: str = None) -> List[FlightStatus]:
        """Generate mock live flights"""
        flights = []
        
        for i in range(min(limit, 10)):
            flight_iata = f"MOCK{i+offset+1:03d}"
            flight = self._get_mock_flight_status(flight_iata)
            
            if airline_iata:
                flight.airline_iata = airline_iata
            
            if flight_status:
                flight.status = flight_status
            
            flights.append(flight)
        
        return flights
    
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
            url = f"{self.base_url}/flights"
            params = {
                "access_key": self.api_key,
                "limit": 1
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            return {
                "status": "healthy",
                "mode": "live",
                "message": "Service connected to AviationStack API"
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "mode": "unknown",
                "error": str(e),
                "message": "Service health check failed"
            }