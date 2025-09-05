import os
import json
import logging
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class FlightOffer:
    """Flight offer data structure"""
    id: str
    price: float
    currency: str
    departure_airport: str
    arrival_airport: str
    departure_time: datetime
    arrival_time: datetime
    duration: str
    airline: str
    flight_number: str
    cabin_class: str
    stops: int
    baggage_allowance: Dict
    fare_rules: Dict
    booking_class: str
    availability: int

@dataclass
class HotelOffer:
    """Hotel offer data structure"""
    id: str
    name: str
    price: float
    currency: str
    location: Dict
    check_in: datetime
    check_out: datetime
    room_type: str
    amenities: List[str]
    rating: float
    review_score: float
    cancellation_policy: str
    breakfast_included: bool
    wifi_included: bool
    distance_to_center: float

class AmadeusService:
    """Service for Amadeus API integration"""
    
    def __init__(self):
        self.api_key = os.getenv("AMADEUS_API_KEY")
        self.api_secret = os.getenv("AMADEUS_API_SECRET")
        self.base_url = "https://test.api.amadeus.com"  # Test environment
        self.access_token = None
        self.token_expires_at = None
        
        if not self.api_key or not self.api_secret:
            logger.warning("Amadeus API credentials not found. Service will use mock data.")
            self.mock_mode = True
        else:
            self.mock_mode = False
    
    async def authenticate(self) -> bool:
        """Authenticate with Amadeus API and get access token"""
        if self.mock_mode:
            return True
            
        try:
            if self.access_token and self.token_expires_at and datetime.now() < self.token_expires_at:
                return True
            
            auth_url = f"{self.base_url}/v1/security/oauth2/token"
            
            headers = {
                "Content-Type": "application/x-www-form-urlencoded"
            }
            
            data = {
                "grant_type": "client_credentials",
                "client_id": self.api_key,
                "client_secret": self.api_secret
            }
            
            response = requests.post(auth_url, headers=headers, data=data, timeout=30)
            response.raise_for_status()
            
            token_data = response.json()
            self.access_token = token_data["access_token"]
            expires_in = token_data.get("expires_in", 3600)
            self.token_expires_at = datetime.now() + timedelta(seconds=expires_in - 60)  # 1 minute buffer
            
            logger.info("Amadeus authentication successful")
            return True
            
        except Exception as e:
            logger.error(f"Amadeus authentication failed: {str(e)}")
            return False
    
    async def search_flights(self, 
                           origin: str, 
                           destination: str, 
                           departure_date: str,
                           return_date: str = None,
                           adults: int = 1,
                           cabin_class: str = "ECONOMY",
                           max_results: int = 10) -> List[FlightOffer]:
        """Search for flight offers"""
        try:
            if self.mock_mode:
                return self._get_mock_flight_offers(origin, destination, departure_date, return_date, adults)
            
            if not await self.authenticate():
                raise Exception("Authentication failed")
            
            url = f"{self.base_url}/v2/shopping/flight-offers"
            
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json"
            }
            
            params = {
                "originLocationCode": origin,
                "destinationLocationCode": destination,
                "departureDate": departure_date,
                "adults": adults,
                "travelClass": cabin_class,
                "max": max_results
            }
            
            if return_date:
                params["returnDate"] = return_date
            
            response = requests.get(url, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            flight_offers = []
            
            for offer in data.get("data", []):
                flight_offer = self._parse_flight_offer(offer)
                if flight_offer:
                    flight_offers.append(flight_offer)
            
            logger.info(f"Found {len(flight_offers)} flight offers for {origin} to {destination}")
            return flight_offers
            
        except Exception as e:
            logger.error(f"Flight search failed: {str(e)}")
            # Return mock data as fallback
            return self._get_mock_flight_offers(origin, destination, departure_date, return_date, adults)
    
    async def search_hotels(self,
                          city_code: str,
                          check_in: str,
                          check_out: str,
                          adults: int = 1,
                          rooms: int = 1,
                          max_results: int = 10) -> List[HotelOffer]:
        """Search for hotel offers"""
        try:
            if self.mock_mode:
                return self._get_mock_hotel_offers(city_code, check_in, check_out, adults, rooms)
            
            if not await self.authenticate():
                raise Exception("Authentication failed")
            
            # First get hotel list
            hotels_url = f"{self.base_url}/v1/reference-data/locations/hotels/by-city"
            
            headers = {
                "Authorization": f"Bearer {self.access_token}"
            }
            
            hotels_params = {
                "cityCode": city_code,
                "radius": 20,
                "radiusUnit": "KM",
                "hotelSource": "ALL"
            }
            
            hotels_response = requests.get(hotels_url, headers=headers, params=hotels_params, timeout=30)
            hotels_response.raise_for_status()
            
            hotels_data = hotels_response.json()
            hotel_ids = [hotel["hotelId"] for hotel in hotels_data.get("data", [])[:max_results]]
            
            if not hotel_ids:
                logger.warning(f"No hotels found for city code: {city_code}")
                return self._get_mock_hotel_offers(city_code, check_in, check_out, adults, rooms)
            
            # Get hotel offers
            offers_url = f"{self.base_url}/v3/shopping/hotel-offers"
            
            offers_params = {
                "hotelIds": ",".join(hotel_ids[:10]),  # Limit to 10 hotels
                "checkInDate": check_in,
                "checkOutDate": check_out,
                "adults": adults,
                "roomQuantity": rooms
            }
            
            offers_response = requests.get(offers_url, headers=headers, params=offers_params, timeout=30)
            offers_response.raise_for_status()
            
            offers_data = offers_response.json()
            hotel_offers = []
            
            for hotel_data in offers_data.get("data", []):
                hotel_offer = self._parse_hotel_offer(hotel_data, check_in, check_out)
                if hotel_offer:
                    hotel_offers.append(hotel_offer)
            
            logger.info(f"Found {len(hotel_offers)} hotel offers for {city_code}")
            return hotel_offers
            
        except Exception as e:
            logger.error(f"Hotel search failed: {str(e)}")
            # Return mock data as fallback
            return self._get_mock_hotel_offers(city_code, check_in, check_out, adults, rooms)
    
    async def get_flight_price_analysis(self, origin: str, destination: str, departure_date: str) -> Dict[str, Any]:
        """Get flight price analysis and predictions"""
        try:
            if self.mock_mode:
                return self._get_mock_price_analysis(origin, destination, departure_date)
            
            if not await self.authenticate():
                raise Exception("Authentication failed")
            
            url = f"{self.base_url}/v1/analytics/itinerary-price-metrics"
            
            headers = {
                "Authorization": f"Bearer {self.access_token}"
            }
            
            params = {
                "originIataCode": origin,
                "destinationIataCode": destination,
                "departureDate": departure_date
            }
            
            response = requests.get(url, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            analysis = {
                "origin": origin,
                "destination": destination,
                "departure_date": departure_date,
                "price_metrics": data.get("data", []),
                "currency": "USD",
                "analysis_date": datetime.now().isoformat()
            }
            
            return analysis
            
        except Exception as e:
            logger.error(f"Price analysis failed: {str(e)}")
            return self._get_mock_price_analysis(origin, destination, departure_date)
    
    async def validate_fare_rules(self, flight_offer_id: str) -> Dict[str, Any]:
        """Validate fare rules for a flight offer"""
        try:
            if self.mock_mode:
                return self._get_mock_fare_rules(flight_offer_id)
            
            # Note: This would require the flight offer pricing API
            # For now, return mock data
            return self._get_mock_fare_rules(flight_offer_id)
            
        except Exception as e:
            logger.error(f"Fare rules validation failed: {str(e)}")
            return self._get_mock_fare_rules(flight_offer_id)
    
    def _parse_flight_offer(self, offer_data: Dict) -> Optional[FlightOffer]:
        """Parse Amadeus flight offer data"""
        try:
            itinerary = offer_data["itineraries"][0]  # First itinerary
            segment = itinerary["segments"][0]  # First segment
            
            price = float(offer_data["price"]["total"])
            currency = offer_data["price"]["currency"]
            
            departure_time = datetime.fromisoformat(segment["departure"]["at"].replace("Z", "+00:00"))
            arrival_time = datetime.fromisoformat(segment["arrival"]["at"].replace("Z", "+00:00"))
            
            flight_offer = FlightOffer(
                id=offer_data["id"],
                price=price,
                currency=currency,
                departure_airport=segment["departure"]["iataCode"],
                arrival_airport=segment["arrival"]["iataCode"],
                departure_time=departure_time,
                arrival_time=arrival_time,
                duration=itinerary["duration"],
                airline=segment["carrierCode"],
                flight_number=segment["number"],
                cabin_class=offer_data["travelerPricings"][0]["fareDetailsBySegment"][0]["cabin"],
                stops=len(itinerary["segments"]) - 1,
                baggage_allowance=offer_data["travelerPricings"][0].get("fareDetailsBySegment", [{}])[0].get("includedCheckedBags", {}),
                fare_rules={},
                booking_class=offer_data["travelerPricings"][0]["fareDetailsBySegment"][0]["class"],
                availability=offer_data.get("numberOfBookableSeats", 9)
            )
            
            return flight_offer
            
        except Exception as e:
            logger.error(f"Failed to parse flight offer: {str(e)}")
            return None
    
    def _parse_hotel_offer(self, hotel_data: Dict, check_in: str, check_out: str) -> Optional[HotelOffer]:
        """Parse Amadeus hotel offer data"""
        try:
            hotel = hotel_data["hotel"]
            offer = hotel_data["offers"][0]  # First offer
            
            price = float(offer["price"]["total"])
            currency = offer["price"]["currency"]
            
            check_in_date = datetime.fromisoformat(check_in)
            check_out_date = datetime.fromisoformat(check_out)
            
            hotel_offer = HotelOffer(
                id=hotel["hotelId"],
                name=hotel["name"],
                price=price,
                currency=currency,
                location={
                    "latitude": hotel.get("geoCode", {}).get("latitude"),
                    "longitude": hotel.get("geoCode", {}).get("longitude"),
                    "address": hotel.get("address", {})
                },
                check_in=check_in_date,
                check_out=check_out_date,
                room_type=offer["room"]["type"],
                amenities=hotel.get("amenities", []),
                rating=float(hotel.get("rating", 0)),
                review_score=0.0,  # Not available in Amadeus
                cancellation_policy=offer["policies"].get("cancellation", {}).get("type", "UNKNOWN"),
                breakfast_included="BREAKFAST" in offer.get("boardType", ""),
                wifi_included="WIFI" in hotel.get("amenities", []),
                distance_to_center=0.0  # Would need additional calculation
            )
            
            return hotel_offer
            
        except Exception as e:
            logger.error(f"Failed to parse hotel offer: {str(e)}")
            return None
    
    # Mock data methods for testing and fallback
    def _get_mock_flight_offers(self, origin: str, destination: str, departure_date: str, return_date: str = None, adults: int = 1) -> List[FlightOffer]:
        """Generate mock flight offers for testing"""
        mock_offers = []
        
        base_price = 300 + hash(f"{origin}{destination}") % 500
        departure_dt = datetime.fromisoformat(departure_date)
        
        airlines = ["AA", "DL", "UA", "BA", "LH"]
        cabin_classes = ["ECONOMY", "PREMIUM_ECONOMY", "BUSINESS"]
        
        for i in range(5):
            price_variation = 1 + (i * 0.2)
            
            mock_offer = FlightOffer(
                id=f"mock_flight_{i+1}",
                price=base_price * price_variation,
                currency="USD",
                departure_airport=origin,
                arrival_airport=destination,
                departure_time=departure_dt + timedelta(hours=i*2),
                arrival_time=departure_dt + timedelta(hours=i*2 + 8),
                duration="PT8H00M",
                airline=airlines[i % len(airlines)],
                flight_number=f"{airlines[i % len(airlines)]}{1000 + i}",
                cabin_class=cabin_classes[i % len(cabin_classes)],
                stops=i % 2,
                baggage_allowance={"quantity": 1, "weight": 23, "weightUnit": "KG"},
                fare_rules={"refundable": i % 2 == 0, "changeable": True},
                booking_class="Y",
                availability=9 - i
            )
            
            mock_offers.append(mock_offer)
        
        return mock_offers
    
    def _get_mock_hotel_offers(self, city_code: str, check_in: str, check_out: str, adults: int = 1, rooms: int = 1) -> List[HotelOffer]:
        """Generate mock hotel offers for testing"""
        mock_offers = []
        
        base_price = 100 + hash(city_code) % 200
        check_in_dt = datetime.fromisoformat(check_in)
        check_out_dt = datetime.fromisoformat(check_out)
        
        hotel_names = [
            "Grand Plaza Hotel",
            "City Center Inn",
            "Luxury Suites",
            "Budget Lodge",
            "Business Hotel"
        ]
        
        room_types = ["STANDARD", "DELUXE", "SUITE", "EXECUTIVE", "PRESIDENTIAL"]
        
        for i in range(5):
            price_variation = 1 + (i * 0.3)
            
            mock_offer = HotelOffer(
                id=f"mock_hotel_{i+1}",
                name=hotel_names[i],
                price=base_price * price_variation,
                currency="USD",
                location={
                    "latitude": 40.7128 + (i * 0.01),
                    "longitude": -74.0060 + (i * 0.01),
                    "address": {"lines": [f"{100 + i*10} Main Street"], "cityName": city_code}
                },
                check_in=check_in_dt,
                check_out=check_out_dt,
                room_type=room_types[i],
                amenities=["WIFI", "PARKING", "POOL", "GYM"][:(i+1)],
                rating=3.0 + (i * 0.5),
                review_score=7.0 + (i * 0.5),
                cancellation_policy="FREE_CANCELLATION" if i % 2 == 0 else "NON_REFUNDABLE",
                breakfast_included=i % 2 == 0,
                wifi_included=True,
                distance_to_center=1.0 + (i * 0.5)
            )
            
            mock_offers.append(mock_offer)
        
        return mock_offers
    
    def _get_mock_price_analysis(self, origin: str, destination: str, departure_date: str) -> Dict[str, Any]:
        """Generate mock price analysis for testing"""
        base_price = 300 + hash(f"{origin}{destination}") % 500
        
        return {
            "origin": origin,
            "destination": destination,
            "departure_date": departure_date,
            "price_metrics": [
                {
                    "priceMetric": "MINIMUM",
                    "amount": str(base_price * 0.8),
                    "currency": "USD"
                },
                {
                    "priceMetric": "MAXIMUM",
                    "amount": str(base_price * 1.5),
                    "currency": "USD"
                },
                {
                    "priceMetric": "MEDIAN",
                    "amount": str(base_price),
                    "currency": "USD"
                }
            ],
            "currency": "USD",
            "analysis_date": datetime.now().isoformat(),
            "recommendation": "BOOK_NOW" if hash(departure_date) % 2 == 0 else "WAIT"
        }
    
    def _get_mock_fare_rules(self, flight_offer_id: str) -> Dict[str, Any]:
        """Generate mock fare rules for testing"""
        return {
            "flight_offer_id": flight_offer_id,
            "fare_rules": {
                "refundable": hash(flight_offer_id) % 2 == 0,
                "changeable": True,
                "change_fee": 50.0 if hash(flight_offer_id) % 3 == 0 else 0.0,
                "cancellation_fee": 25.0,
                "advance_purchase_required": False,
                "minimum_stay": None,
                "maximum_stay": "1Y",
                "blackout_dates": [],
                "baggage_included": True,
                "seat_selection_fee": 15.0
            },
            "terms_and_conditions": [
                "Ticket is non-transferable",
                "Changes subject to availability",
                "Refunds processed within 7-10 business days"
            ],
            "validated_at": datetime.now().isoformat()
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
            
            auth_success = await self.authenticate()
            
            return {
                "status": "healthy" if auth_success else "unhealthy",
                "mode": "live",
                "authenticated": auth_success,
                "message": "Service connected to Amadeus API" if auth_success else "Authentication failed"
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "mode": "unknown",
                "error": str(e),
                "message": "Service health check failed"
            }