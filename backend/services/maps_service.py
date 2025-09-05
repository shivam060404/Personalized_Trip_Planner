from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from loguru import logger

from .openroute_service import OpenRouteService, Route, RouteSegment, Isochrone, POI
from utils.config import get_settings

@dataclass
class MapsService:
    """Unified maps and routing service interface"""
    
    def __init__(self):
        self.settings = get_settings()
        self.openroute = OpenRouteService()
    
    async def get_route(self, origin: str, destination: str, mode: str = "driving") -> Dict[str, Any]:
        """Get route between two locations"""
        try:
            return await self.openroute.get_route(origin, destination, mode)
        except Exception as e:
            logger.error(f"Failed to get route from {origin} to {destination}: {e}")
            return {"error": str(e)}
    
    async def get_distance_matrix(self, origins: List[str], destinations: List[str]) -> Dict[str, Any]:
        """Get distance matrix between multiple origins and destinations"""
        try:
            return await self.openroute.get_distance_matrix(origins, destinations)
        except Exception as e:
            logger.error(f"Failed to get distance matrix: {e}")
            return {"error": str(e)}
    
    async def geocode_address(self, address: str) -> Dict[str, Any]:
        """Convert address to coordinates"""
        try:
            return await self.openroute.geocode(address)
        except Exception as e:
            logger.error(f"Failed to geocode address {address}: {e}")
            return {"error": str(e)}
    
    async def reverse_geocode(self, lat: float, lon: float) -> Dict[str, Any]:
        """Convert coordinates to address"""
        try:
            return await self.openroute.reverse_geocode(lat, lon)
        except Exception as e:
            logger.error(f"Failed to reverse geocode {lat}, {lon}: {e}")
            return {"error": str(e)}
    
    async def find_nearby_pois(self, location: str, category: str, radius: int = 1000) -> List[Dict[str, Any]]:
        """Find points of interest near a location"""
        try:
            return await self.openroute.find_pois(location, category, radius)
        except Exception as e:
            logger.error(f"Failed to find POIs near {location}: {e}")
            return []
    
    async def get_isochrone(self, location: str, time_limit: int, mode: str = "driving") -> Dict[str, Any]:
        """Get isochrone (reachable area within time limit)"""
        try:
            return await self.openroute.get_isochrone(location, time_limit, mode)
        except Exception as e:
            logger.error(f"Failed to get isochrone for {location}: {e}")
            return {"error": str(e)}
    
    async def optimize_route(self, waypoints: List[str], start_location: Optional[str] = None) -> Dict[str, Any]:
        """Optimize route through multiple waypoints"""
        try:
            if start_location:
                waypoints = [start_location] + waypoints
            
            # Simple optimization - calculate distances between all points
            optimized_order = await self._optimize_waypoint_order(waypoints)
            
            # Get the optimized route
            route_segments = []
            total_distance = 0
            total_duration = 0
            
            for i in range(len(optimized_order) - 1):
                origin = optimized_order[i]
                destination = optimized_order[i + 1]
                
                segment_route = await self.get_route(origin, destination)
                if "error" not in segment_route:
                    route_segments.append(segment_route)
                    total_distance += segment_route.get("distance", 0)
                    total_duration += segment_route.get("duration", 0)
            
            return {
                "optimized_waypoints": optimized_order,
                "route_segments": route_segments,
                "total_distance": total_distance,
                "total_duration": total_duration,
                "optimization_savings": await self._calculate_optimization_savings(waypoints, optimized_order)
            }
        except Exception as e:
            logger.error(f"Failed to optimize route: {e}")
            return {"error": str(e)}
    
    async def _optimize_waypoint_order(self, waypoints: List[str]) -> List[str]:
        """Simple greedy optimization of waypoint order"""
        if len(waypoints) <= 2:
            return waypoints
        
        # Start with the first waypoint
        optimized = [waypoints[0]]
        remaining = waypoints[1:]
        
        while remaining:
            current = optimized[-1]
            
            # Find the nearest remaining waypoint
            nearest_distance = float('inf')
            nearest_waypoint = None
            
            for waypoint in remaining:
                route = await self.get_route(current, waypoint)
                if "error" not in route:
                    distance = route.get("distance", float('inf'))
                    if distance < nearest_distance:
                        nearest_distance = distance
                        nearest_waypoint = waypoint
            
            if nearest_waypoint:
                optimized.append(nearest_waypoint)
                remaining.remove(nearest_waypoint)
            else:
                # If no route found, just add the first remaining waypoint
                optimized.append(remaining.pop(0))
        
        return optimized
    
    async def _calculate_optimization_savings(self, original: List[str], optimized: List[str]) -> Dict[str, Any]:
        """Calculate savings from route optimization"""
        try:
            # Calculate original route distance
            original_distance = 0
            for i in range(len(original) - 1):
                route = await self.get_route(original[i], original[i + 1])
                if "error" not in route:
                    original_distance += route.get("distance", 0)
            
            # Calculate optimized route distance
            optimized_distance = 0
            for i in range(len(optimized) - 1):
                route = await self.get_route(optimized[i], optimized[i + 1])
                if "error" not in route:
                    optimized_distance += route.get("distance", 0)
            
            savings_distance = original_distance - optimized_distance
            savings_percentage = (savings_distance / original_distance * 100) if original_distance > 0 else 0
            
            return {
                "original_distance": original_distance,
                "optimized_distance": optimized_distance,
                "savings_distance": savings_distance,
                "savings_percentage": savings_percentage
            }
        except Exception as e:
            logger.error(f"Failed to calculate optimization savings: {e}")
            return {"error": str(e)}
    
    async def get_travel_time(self, origin: str, destination: str, mode: str = "driving", departure_time: Optional[datetime] = None) -> Dict[str, Any]:
        """Get travel time between two locations"""
        try:
            route = await self.get_route(origin, destination, mode)
            if "error" in route:
                return route
            
            base_duration = route.get("duration", 0)
            
            # Apply traffic adjustments if departure time is provided
            if departure_time:
                traffic_factor = self._get_traffic_factor(departure_time)
                adjusted_duration = base_duration * traffic_factor
            else:
                adjusted_duration = base_duration
            
            return {
                "origin": origin,
                "destination": destination,
                "mode": mode,
                "base_duration": base_duration,
                "adjusted_duration": adjusted_duration,
                "distance": route.get("distance", 0),
                "departure_time": departure_time.isoformat() if departure_time else None
            }
        except Exception as e:
            logger.error(f"Failed to get travel time: {e}")
            return {"error": str(e)}
    
    def _get_traffic_factor(self, departure_time: datetime) -> float:
        """Get traffic factor based on departure time"""
        hour = departure_time.hour
        day_of_week = departure_time.weekday()  # 0 = Monday, 6 = Sunday
        
        # Weekend traffic is generally lighter
        if day_of_week >= 5:  # Saturday or Sunday
            return 0.8
        
        # Weekday rush hours
        if 7 <= hour <= 9 or 17 <= hour <= 19:
            return 1.5  # 50% longer during rush hour
        elif 10 <= hour <= 16:
            return 1.0  # Normal traffic during midday
        else:
            return 0.9  # Light traffic during off-peak hours