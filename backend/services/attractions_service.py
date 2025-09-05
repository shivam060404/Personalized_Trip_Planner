from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
from loguru import logger

from .getyourguide_service import GetYourGuideService, Activity, ActivityAvailability
from utils.config import get_settings

@dataclass
class AttractionsService:
    """Unified attractions and activities service interface"""
    
    def __init__(self):
        self.settings = get_settings()
        self.getyourguide = GetYourGuideService()
    
    async def search_activities(self, location: str, category: Optional[str] = None, date: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """Search for activities and attractions in a location"""
        try:
            return await self.getyourguide.search_activities(location, category, date)
        except Exception as e:
            logger.error(f"Failed to search activities for {location}: {e}")
            return []
    
    async def get_activity_details(self, activity_id: str) -> Dict[str, Any]:
        """Get detailed information about a specific activity"""
        try:
            return await self.getyourguide.get_activity_details(activity_id)
        except Exception as e:
            logger.error(f"Failed to get activity details for {activity_id}: {e}")
            return {"error": str(e)}
    
    async def check_availability(self, activity_id: str, date: datetime, participants: int = 1) -> Dict[str, Any]:
        """Check availability for an activity on a specific date"""
        try:
            return await self.getyourguide.check_availability(activity_id, date, participants)
        except Exception as e:
            logger.error(f"Failed to check availability for {activity_id}: {e}")
            return {"available": False, "error": str(e)}
    
    async def get_popular_attractions(self, location: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get popular attractions for a location"""
        try:
            activities = await self.search_activities(location)
            # Sort by rating and popularity
            sorted_activities = sorted(
                activities,
                key=lambda x: (x.get('rating', 0), x.get('review_count', 0)),
                reverse=True
            )
            return sorted_activities[:limit]
        except Exception as e:
            logger.error(f"Failed to get popular attractions for {location}: {e}")
            return []
    
    async def get_activities_by_category(self, location: str, category: str) -> List[Dict[str, Any]]:
        """Get activities filtered by category"""
        try:
            return await self.search_activities(location, category)
        except Exception as e:
            logger.error(f"Failed to get {category} activities for {location}: {e}")
            return []
    
    async def get_family_friendly_activities(self, location: str) -> List[Dict[str, Any]]:
        """Get family-friendly activities"""
        try:
            activities = await self.search_activities(location)
            # Filter for family-friendly activities
            family_activities = [
                activity for activity in activities
                if activity.get('family_friendly', False) or 
                   'family' in activity.get('tags', []) or
                   activity.get('min_age', 18) <= 12
            ]
            return family_activities
        except Exception as e:
            logger.error(f"Failed to get family-friendly activities for {location}: {e}")
            return []
    
    async def get_outdoor_activities(self, location: str) -> List[Dict[str, Any]]:
        """Get outdoor activities"""
        try:
            return await self.get_activities_by_category(location, "outdoor")
        except Exception as e:
            logger.error(f"Failed to get outdoor activities for {location}: {e}")
            return []
    
    async def get_cultural_attractions(self, location: str) -> List[Dict[str, Any]]:
        """Get cultural attractions and museums"""
        try:
            return await self.get_activities_by_category(location, "cultural")
        except Exception as e:
            logger.error(f"Failed to get cultural attractions for {location}: {e}")
            return []