import os
import json
import logging
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class Activity:
    """Activity/attraction data structure"""
    id: str
    title: str
    description: str
    short_description: str
    category: str
    subcategory: str
    duration: str
    price: float
    currency: str
    original_price: Optional[float]
    discount_percentage: Optional[float]
    rating: float
    review_count: int
    location: Dict[str, Any]
    images: List[str]
    highlights: List[str]
    included: List[str]
    excluded: List[str]
    meeting_point: str
    cancellation_policy: str
    languages: List[str]
    group_size_max: Optional[int]
    age_restriction: Optional[str]
    accessibility: List[str]
    availability: Dict[str, Any]
    booking_url: str
    provider: str
    last_updated: datetime

@dataclass
class ActivityAvailability:
    """Activity availability data structure"""
    activity_id: str
    date: datetime
    time_slots: List[Dict[str, Any]]
    available_spots: int
    price: float
    currency: str
    booking_deadline: Optional[datetime]
    special_requirements: List[str]

class GetYourGuideService:
    """Service for GetYourGuide API integration"""
    
    def __init__(self):
        self.api_key = os.getenv("GETYOURGUIDE_API_KEY")
        self.base_url = "https://api.getyourguide.com"
        
        if not self.api_key:
            logger.warning("GetYourGuide API key not found. Service will use mock data.")
            self.mock_mode = True
        else:
            self.mock_mode = False
    
    async def search_activities(self, 
                              location: str = None,
                              lat: float = None,
                              lon: float = None,
                              radius: int = 10,
                              category: str = None,
                              date_from: str = None,
                              date_to: str = None,
                              min_price: float = None,
                              max_price: float = None,
                              min_rating: float = None,
                              duration_min: int = None,
                              duration_max: int = None,
                              language: str = "en",
                              limit: int = 20) -> List[Activity]:
        """Search for activities and attractions"""
        try:
            if self.mock_mode:
                return self._get_mock_activities(location, lat, lon, category, limit)
            
            # Note: GetYourGuide API requires partnership agreement
            # For now, return mock data
            return self._get_mock_activities(location, lat, lon, category, limit)
            
        except Exception as e:
            logger.error(f"Failed to search activities: {str(e)}")
            return self._get_mock_activities(location, lat, lon, category, limit)
    
    async def get_activity_details(self, activity_id: str) -> Optional[Activity]:
        """Get detailed information about a specific activity"""
        try:
            if self.mock_mode:
                return self._get_mock_activity_details(activity_id)
            
            # Note: GetYourGuide API requires partnership agreement
            # For now, return mock data
            return self._get_mock_activity_details(activity_id)
            
        except Exception as e:
            logger.error(f"Failed to get activity details for {activity_id}: {str(e)}")
            return self._get_mock_activity_details(activity_id)
    
    async def get_activity_availability(self, 
                                      activity_id: str, 
                                      date_from: str, 
                                      date_to: str = None,
                                      participants: int = 1) -> List[ActivityAvailability]:
        """Get availability for an activity"""
        try:
            if self.mock_mode:
                return self._get_mock_activity_availability(activity_id, date_from, date_to, participants)
            
            # Note: GetYourGuide API requires partnership agreement
            # For now, return mock data
            return self._get_mock_activity_availability(activity_id, date_from, date_to, participants)
            
        except Exception as e:
            logger.error(f"Failed to get activity availability for {activity_id}: {str(e)}")
            return self._get_mock_activity_availability(activity_id, date_from, date_to, participants)
    
    async def get_categories(self) -> List[Dict[str, Any]]:
        """Get available activity categories"""
        try:
            if self.mock_mode:
                return self._get_mock_categories()
            
            # Note: GetYourGuide API requires partnership agreement
            # For now, return mock data
            return self._get_mock_categories()
            
        except Exception as e:
            logger.error(f"Failed to get categories: {str(e)}")
            return self._get_mock_categories()
    
    async def get_popular_activities(self, 
                                   location: str = None,
                                   lat: float = None,
                                   lon: float = None,
                                   limit: int = 10) -> List[Activity]:
        """Get popular activities for a location"""
        try:
            if self.mock_mode:
                return self._get_mock_popular_activities(location, lat, lon, limit)
            
            # Note: GetYourGuide API requires partnership agreement
            # For now, return mock data
            return self._get_mock_popular_activities(location, lat, lon, limit)
            
        except Exception as e:
            logger.error(f"Failed to get popular activities: {str(e)}")
            return self._get_mock_popular_activities(location, lat, lon, limit)
    
    async def search_by_keywords(self, 
                               keywords: str,
                               location: str = None,
                               lat: float = None,
                               lon: float = None,
                               limit: int = 20) -> List[Activity]:
        """Search activities by keywords"""
        try:
            if self.mock_mode:
                return self._get_mock_keyword_search(keywords, location, lat, lon, limit)
            
            # Note: GetYourGuide API requires partnership agreement
            # For now, return mock data
            return self._get_mock_keyword_search(keywords, location, lat, lon, limit)
            
        except Exception as e:
            logger.error(f"Failed to search by keywords '{keywords}': {str(e)}")
            return self._get_mock_keyword_search(keywords, location, lat, lon, limit)
    
    # Mock data methods for testing and fallback
    def _get_mock_activities(self, location: str = None, lat: float = None, lon: float = None, category: str = None, limit: int = 20) -> List[Activity]:
        """Generate mock activities data"""
        import random
        
        # Use location or coordinates to generate deterministic but varied data
        seed = hash(f"{location}{lat}{lon}{category}") % 1000
        random.seed(seed)
        
        categories = [
            "Tours & Sightseeing",
            "Museums & Exhibitions",
            "Food & Drink",
            "Outdoor Activities",
            "Entertainment",
            "Transportation",
            "Classes & Workshops",
            "Day Trips & Excursions"
        ]
        
        subcategories = {
            "Tours & Sightseeing": ["City Tours", "Walking Tours", "Bus Tours", "Bike Tours"],
            "Museums & Exhibitions": ["Art Museums", "History Museums", "Science Museums", "Special Exhibitions"],
            "Food & Drink": ["Food Tours", "Wine Tasting", "Cooking Classes", "Local Cuisine"],
            "Outdoor Activities": ["Hiking", "Water Sports", "Adventure Sports", "Nature Tours"],
            "Entertainment": ["Shows", "Concerts", "Nightlife", "Festivals"],
            "Transportation": ["Airport Transfers", "City Passes", "Hop-on Hop-off", "Private Transfers"],
            "Classes & Workshops": ["Art Classes", "Language Classes", "Craft Workshops", "Photography"],
            "Day Trips & Excursions": ["Multi-day Tours", "Day Trips", "Weekend Getaways", "Cultural Tours"]
        }
        
        activities = []
        
        for i in range(min(limit, 15)):
            selected_category = category if category and category in categories else random.choice(categories)
            selected_subcategory = random.choice(subcategories[selected_category])
            
            base_price = random.uniform(20, 200)
            discount = random.choice([None, random.uniform(10, 30)])
            final_price = base_price * (1 - (discount or 0) / 100)
            
            activity = Activity(
                id=f"mock_activity_{i+1}_{hash(f'{location}{category}') % 1000}",
                title=f"{selected_subcategory} in {location or 'City'} - Experience {i+1}",
                description=f"Join us for an amazing {selected_subcategory.lower()} experience that will give you unique insights into the local culture and history. This carefully curated experience includes professional guides and all necessary equipment.",
                short_description=f"Amazing {selected_subcategory.lower()} experience with professional guides",
                category=selected_category,
                subcategory=selected_subcategory,
                duration=f"{random.choice(['2 hours', '3 hours', '4 hours', 'Half day', 'Full day', '2 days'])}",
                price=round(final_price, 2),
                currency="USD",
                original_price=round(base_price, 2) if discount else None,
                discount_percentage=round(discount) if discount else None,
                rating=round(random.uniform(3.5, 5.0), 1),
                review_count=random.randint(50, 2000),
                location={
                    "name": location or "City Center",
                    "latitude": lat or random.uniform(40.0, 41.0),
                    "longitude": lon or random.uniform(-74.0, -73.0),
                    "address": f"{random.randint(100, 999)} Main Street, {location or 'City'}"
                },
                images=[
                    f"https://example.com/activity_{i+1}_1.jpg",
                    f"https://example.com/activity_{i+1}_2.jpg",
                    f"https://example.com/activity_{i+1}_3.jpg"
                ],
                highlights=[
                    f"Professional {selected_subcategory.lower()} guide",
                    "Small group experience",
                    "All equipment included",
                    "Photo opportunities"
                ],
                included=[
                    "Professional guide",
                    "All necessary equipment",
                    "Safety briefing",
                    "Group photos"
                ],
                excluded=[
                    "Food and drinks",
                    "Transportation to meeting point",
                    "Personal expenses",
                    "Tips (optional)"
                ],
                meeting_point=f"Main entrance of {location or 'City'} Visitor Center",
                cancellation_policy="Free cancellation up to 24 hours before the activity",
                languages=["English", random.choice(["Spanish", "French", "German", "Italian"])],
                group_size_max=random.choice([8, 12, 15, 20, None]),
                age_restriction=random.choice(["18+", "12+", "All ages", None]),
                accessibility=random.choice([
                    ["Wheelchair accessible"],
                    ["Not suitable for mobility issues"],
                    ["Moderate fitness required"],
                    []
                ]),
                availability={
                    "next_available": (datetime.now() + timedelta(days=random.randint(1, 7))).isoformat(),
                    "booking_window": "90 days",
                    "seasonal": random.choice([True, False])
                },
                booking_url=f"https://example.com/book/activity_{i+1}",
                provider="GetYourGuide",
                last_updated=datetime.now()
            )
            
            activities.append(activity)
        
        return activities
    
    def _get_mock_activity_details(self, activity_id: str) -> Activity:
        """Generate mock activity details"""
        import random
        
        seed = hash(activity_id) % 1000
        random.seed(seed)
        
        categories = ["Tours & Sightseeing", "Museums & Exhibitions", "Food & Drink", "Outdoor Activities"]
        category = random.choice(categories)
        
        base_price = random.uniform(30, 150)
        discount = random.choice([None, random.uniform(10, 25)])
        final_price = base_price * (1 - (discount or 0) / 100)
        
        return Activity(
            id=activity_id,
            title=f"Premium {category} Experience",
            description="This is a detailed description of an amazing activity that provides unique insights into local culture, history, and traditions. Our experienced guides will take you on a journey through the most interesting and significant locations, sharing stories and knowledge that you won't find in guidebooks. The experience is designed to be both educational and entertaining, suitable for all types of travelers.",
            short_description=f"Premium {category.lower()} experience with expert guides",
            category=category,
            subcategory=random.choice(["Premium Tours", "Exclusive Access", "Small Groups"]),
            duration=random.choice(["3 hours", "4 hours", "Half day", "Full day"]),
            price=round(final_price, 2),
            currency="USD",
            original_price=round(base_price, 2) if discount else None,
            discount_percentage=round(discount) if discount else None,
            rating=round(random.uniform(4.0, 5.0), 1),
            review_count=random.randint(100, 1500),
            location={
                "name": "City Center",
                "latitude": random.uniform(40.0, 41.0),
                "longitude": random.uniform(-74.0, -73.0),
                "address": "123 Tourist Street, City Center"
            },
            images=[
                f"https://example.com/{activity_id}_main.jpg",
                f"https://example.com/{activity_id}_gallery_1.jpg",
                f"https://example.com/{activity_id}_gallery_2.jpg",
                f"https://example.com/{activity_id}_gallery_3.jpg"
            ],
            highlights=[
                "Expert local guide",
                "Small group size (max 12 people)",
                "Skip-the-line access",
                "Professional photography",
                "Complimentary refreshments"
            ],
            included=[
                "Professional guide",
                "All entrance fees",
                "Transportation between sites",
                "Light refreshments",
                "Digital photo package",
                "Detailed itinerary"
            ],
            excluded=[
                "Lunch",
                "Personal expenses",
                "Hotel pickup/drop-off",
                "Tips (optional)"
            ],
            meeting_point="Main entrance of Central Tourist Information Center",
            cancellation_policy="Free cancellation up to 48 hours before the activity. 50% refund for cancellations within 24-48 hours.",
            languages=["English", "Spanish", "French"],
            group_size_max=12,
            age_restriction="12+",
            accessibility=["Wheelchair accessible", "Audio guide available"],
            availability={
                "next_available": (datetime.now() + timedelta(days=2)).isoformat(),
                "booking_window": "120 days",
                "seasonal": False,
                "daily_slots": ["09:00", "14:00"],
                "advance_booking": "24 hours"
            },
            booking_url=f"https://example.com/book/{activity_id}",
            provider="GetYourGuide",
            last_updated=datetime.now()
        )
    
    def _get_mock_activity_availability(self, activity_id: str, date_from: str, date_to: str = None, participants: int = 1) -> List[ActivityAvailability]:
        """Generate mock activity availability"""
        import random
        
        seed = hash(f"{activity_id}{date_from}") % 1000
        random.seed(seed)
        
        availabilities = []
        start_date = datetime.fromisoformat(date_from)
        end_date = datetime.fromisoformat(date_to) if date_to else start_date + timedelta(days=7)
        
        current_date = start_date
        while current_date <= end_date:
            # Skip some days randomly to simulate real availability
            if random.random() > 0.3:  # 70% chance of availability
                time_slots = []
                
                # Generate time slots
                for slot_time in ["09:00", "14:00", "16:00"]:
                    if random.random() > 0.4:  # 60% chance for each slot
                        time_slots.append({
                            "time": slot_time,
                            "available_spots": random.randint(5, 20),
                            "price": round(random.uniform(50, 120), 2)
                        })
                
                if time_slots:  # Only add if there are available slots
                    availability = ActivityAvailability(
                        activity_id=activity_id,
                        date=current_date,
                        time_slots=time_slots,
                        available_spots=sum(slot["available_spots"] for slot in time_slots),
                        price=min(slot["price"] for slot in time_slots),
                        currency="USD",
                        booking_deadline=current_date - timedelta(hours=24),
                        special_requirements=random.choice([
                            [],
                            ["Valid ID required"],
                            ["Comfortable walking shoes recommended"],
                            ["Weather dependent"]
                        ])
                    )
                    availabilities.append(availability)
            
            current_date += timedelta(days=1)
        
        return availabilities
    
    def _get_mock_categories(self) -> List[Dict[str, Any]]:
        """Generate mock categories"""
        return [
            {
                "id": "tours-sightseeing",
                "name": "Tours & Sightseeing",
                "description": "Explore the city with guided tours and sightseeing experiences",
                "subcategories": [
                    {"id": "city-tours", "name": "City Tours"},
                    {"id": "walking-tours", "name": "Walking Tours"},
                    {"id": "bus-tours", "name": "Bus Tours"},
                    {"id": "bike-tours", "name": "Bike Tours"}
                ]
            },
            {
                "id": "museums-exhibitions",
                "name": "Museums & Exhibitions",
                "description": "Discover art, history, and culture in world-class museums",
                "subcategories": [
                    {"id": "art-museums", "name": "Art Museums"},
                    {"id": "history-museums", "name": "History Museums"},
                    {"id": "science-museums", "name": "Science Museums"}
                ]
            },
            {
                "id": "food-drink",
                "name": "Food & Drink",
                "description": "Taste local flavors and culinary traditions",
                "subcategories": [
                    {"id": "food-tours", "name": "Food Tours"},
                    {"id": "wine-tasting", "name": "Wine Tasting"},
                    {"id": "cooking-classes", "name": "Cooking Classes"}
                ]
            },
            {
                "id": "outdoor-activities",
                "name": "Outdoor Activities",
                "description": "Adventure and nature experiences",
                "subcategories": [
                    {"id": "hiking", "name": "Hiking"},
                    {"id": "water-sports", "name": "Water Sports"},
                    {"id": "adventure-sports", "name": "Adventure Sports"}
                ]
            },
            {
                "id": "entertainment",
                "name": "Entertainment",
                "description": "Shows, concerts, and nightlife experiences",
                "subcategories": [
                    {"id": "shows", "name": "Shows"},
                    {"id": "concerts", "name": "Concerts"},
                    {"id": "nightlife", "name": "Nightlife"}
                ]
            }
        ]
    
    def _get_mock_popular_activities(self, location: str = None, lat: float = None, lon: float = None, limit: int = 10) -> List[Activity]:
        """Generate mock popular activities"""
        # Use the same mock generation but filter for higher ratings
        all_activities = self._get_mock_activities(location, lat, lon, None, limit * 2)
        
        # Filter for activities with rating >= 4.0 and sort by rating
        popular_activities = [a for a in all_activities if a.rating >= 4.0]
        popular_activities.sort(key=lambda x: (x.rating, x.review_count), reverse=True)
        
        return popular_activities[:limit]
    
    def _get_mock_keyword_search(self, keywords: str, location: str = None, lat: float = None, lon: float = None, limit: int = 20) -> List[Activity]:
        """Generate mock keyword search results"""
        import random
        
        # Generate activities and filter based on keywords
        all_activities = self._get_mock_activities(location, lat, lon, None, limit * 2)
        
        # Simple keyword matching in title and description
        keyword_list = keywords.lower().split()
        matching_activities = []
        
        for activity in all_activities:
            text_to_search = f"{activity.title} {activity.description} {activity.category}".lower()
            
            # Check if any keyword matches
            if any(keyword in text_to_search for keyword in keyword_list):
                matching_activities.append(activity)
        
        # If no matches, return some activities anyway (simulating fuzzy search)
        if not matching_activities:
            matching_activities = all_activities[:limit//2]
        
        return matching_activities[:limit]
    
    async def health_check(self) -> Dict[str, Any]:
        """Check service health"""
        try:
            if self.mock_mode:
                return {
                    "status": "healthy",
                    "mode": "mock",
                    "message": "Service running in mock mode"
                }
            
            # Note: GetYourGuide API requires partnership agreement
            # For now, always return healthy in mock mode
            return {
                "status": "healthy",
                "mode": "mock",
                "message": "Service running in mock mode (GetYourGuide API requires partnership)"
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "mode": "unknown",
                "error": str(e),
                "message": "Service health check failed"
            }