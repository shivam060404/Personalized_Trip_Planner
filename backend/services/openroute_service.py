import os
import json
import logging
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class RouteSegment:
    """Route segment data structure"""
    distance: float  # in meters
    duration: float  # in seconds
    steps: List[Dict[str, Any]]
    geometry: List[List[float]]  # coordinates
    instructions: List[str]
    waypoint_index: int
    ascent: Optional[float] = None
    descent: Optional[float] = None

@dataclass
class Route:
    """Complete route data structure"""
    total_distance: float  # in meters
    total_duration: float  # in seconds
    segments: List[RouteSegment]
    geometry: List[List[float]]  # full route coordinates
    bbox: List[float]  # bounding box [min_lon, min_lat, max_lon, max_lat]
    waypoints: List[Dict[str, Any]]
    summary: Dict[str, Any]
    warnings: List[str]
    profile: str  # driving-car, foot-walking, cycling-regular, etc.
    preference: str  # fastest, shortest, recommended
    units: str  # m, km, mi
    language: str
    created_at: datetime

@dataclass
class Isochrone:
    """Isochrone (reachability) data structure"""
    center: List[float]  # [longitude, latitude]
    range_value: float  # time in seconds or distance in meters
    range_type: str  # time or distance
    geometry: List[List[List[float]]]  # polygon coordinates
    area: float  # in square meters
    reachfactor: float
    total_pop: Optional[int] = None

@dataclass
class POI:
    """Point of Interest data structure"""
    id: str
    name: str
    category: str
    subcategory: str
    location: List[float]  # [longitude, latitude]
    distance: float  # from query point in meters
    address: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    opening_hours: Optional[Dict[str, Any]] = None
    rating: Optional[float] = None
    wheelchair: Optional[bool] = None

class OpenRouteService:
    """Service for OpenRouteService API integration"""
    
    def __init__(self):
        self.api_key = os.getenv("OPENROUTE_API_KEY")
        self.base_url = "https://api.openrouteservice.org"
        
        if not self.api_key:
            logger.warning("OpenRouteService API key not found. Service will use mock data.")
            self.mock_mode = True
        else:
            self.mock_mode = False
    
    async def get_directions(self, 
                           coordinates: List[List[float]],
                           profile: str = "driving-car",
                           preference: str = "recommended",
                           format_type: str = "json",
                           units: str = "m",
                           language: str = "en",
                           geometry: bool = True,
                           instructions: bool = True,
                           elevation: bool = False,
                           extra_info: List[str] = None,
                           avoid_features: List[str] = None,
                           avoid_borders: str = None,
                           avoid_countries: List[str] = None) -> Route:
        """Get directions between multiple points"""
        try:
            if self.mock_mode:
                return self._get_mock_directions(coordinates, profile, preference)
            
            headers = {
                "Authorization": self.api_key,
                "Content-Type": "application/json"
            }
            
            body = {
                "coordinates": coordinates,
                "format": format_type,
                "units": units,
                "language": language,
                "geometry": geometry,
                "instructions": instructions,
                "elevation": elevation,
                "preference": preference
            }
            
            if extra_info:
                body["extra_info"] = extra_info
            if avoid_features:
                body["options"] = {"avoid_features": avoid_features}
            if avoid_borders:
                body.setdefault("options", {})["avoid_borders"] = avoid_borders
            if avoid_countries:
                body.setdefault("options", {})["avoid_countries"] = avoid_countries
            
            url = f"{self.base_url}/v2/directions/{profile}"
            
            response = requests.post(url, headers=headers, json=body, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            return self._parse_directions_response(data, profile, preference, units, language)
            
        except Exception as e:
            logger.error(f"Failed to get directions: {str(e)}")
            return self._get_mock_directions(coordinates, profile, preference)
    
    async def get_isochrones(self, 
                           locations: List[List[float]],
                           range_values: List[float],
                           range_type: str = "time",
                           profile: str = "driving-car",
                           units: str = "m",
                           location_type: str = "start",
                           smoothing: float = None,
                           attributes: List[str] = None,
                           intersections: bool = False) -> List[Isochrone]:
        """Get isochrones (reachability areas)"""
        try:
            if self.mock_mode:
                return self._get_mock_isochrones(locations, range_values, range_type, profile)
            
            headers = {
                "Authorization": self.api_key,
                "Content-Type": "application/json"
            }
            
            body = {
                "locations": locations,
                "range": range_values,
                "range_type": range_type,
                "units": units,
                "location_type": location_type,
                "intersections": intersections
            }
            
            if smoothing is not None:
                body["smoothing"] = smoothing
            if attributes:
                body["attributes"] = attributes
            
            url = f"{self.base_url}/v2/isochrones/{profile}"
            
            response = requests.post(url, headers=headers, json=body, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            return self._parse_isochrones_response(data, range_type)
            
        except Exception as e:
            logger.error(f"Failed to get isochrones: {str(e)}")
            return self._get_mock_isochrones(locations, range_values, range_type, profile)
    
    async def get_matrix(self, 
                        locations: List[List[float]],
                        profile: str = "driving-car",
                        sources: List[int] = None,
                        destinations: List[int] = None,
                        metrics: List[str] = None,
                        resolve_locations: bool = False,
                        units: str = "m") -> Dict[str, Any]:
        """Get distance/duration matrix between locations"""
        try:
            if self.mock_mode:
                return self._get_mock_matrix(locations, profile, sources, destinations, metrics)
            
            headers = {
                "Authorization": self.api_key,
                "Content-Type": "application/json"
            }
            
            body = {
                "locations": locations,
                "resolve_locations": resolve_locations,
                "units": units
            }
            
            if sources is not None:
                body["sources"] = sources
            if destinations is not None:
                body["destinations"] = destinations
            if metrics:
                body["metrics"] = metrics
            
            url = f"{self.base_url}/v2/matrix/{profile}"
            
            response = requests.post(url, headers=headers, json=body, timeout=30)
            response.raise_for_status()
            
            return response.json()
            
        except Exception as e:
            logger.error(f"Failed to get matrix: {str(e)}")
            return self._get_mock_matrix(locations, profile, sources, destinations, metrics)
    
    async def search_pois(self, 
                         request_type: str,  # pois, stats, list
                         geometry: Dict[str, Any] = None,
                         bbox: List[float] = None,
                         geojson: Dict[str, Any] = None,
                         buffer: float = None,
                         filter_category_ids: List[int] = None,
                         filter_category_group_ids: List[int] = None,
                         filters_custom: Dict[str, Any] = None,
                         limit: int = 200,
                         sortby: str = "distance") -> List[POI]:
        """Search for Points of Interest"""
        try:
            if self.mock_mode:
                return self._get_mock_pois(request_type, geometry, bbox, limit)
            
            headers = {
                "Authorization": self.api_key,
                "Content-Type": "application/json"
            }
            
            body = {
                "request": request_type,
                "limit": limit,
                "sortby": sortby
            }
            
            if geometry:
                body["geometry"] = geometry
            if bbox:
                body["geometry"] = {"bbox": bbox}
            if geojson:
                body["geometry"] = {"geojson": geojson}
            if buffer:
                body["geometry"]["buffer"] = buffer
            
            filters = {}
            if filter_category_ids:
                filters["category_ids"] = filter_category_ids
            if filter_category_group_ids:
                filters["category_group_ids"] = filter_category_group_ids
            if filters_custom:
                filters.update(filters_custom)
            
            if filters:
                body["filters"] = filters
            
            url = f"{self.base_url}/pois"
            
            response = requests.post(url, headers=headers, json=body, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            return self._parse_pois_response(data)
            
        except Exception as e:
            logger.error(f"Failed to search POIs: {str(e)}")
            return self._get_mock_pois(request_type, geometry, bbox, limit)
    
    async def geocode(self, 
                     text: str,
                     focus_point: List[float] = None,
                     boundary_bbox: List[float] = None,
                     boundary_country: List[str] = None,
                     size: int = 10,
                     layers: List[str] = None) -> List[Dict[str, Any]]:
        """Geocode address or place name"""
        try:
            if self.mock_mode:
                return self._get_mock_geocode(text, size)
            
            params = {
                "api_key": self.api_key,
                "text": text,
                "size": size
            }
            
            if focus_point:
                params["focus.point.lon"] = focus_point[0]
                params["focus.point.lat"] = focus_point[1]
            if boundary_bbox:
                params["boundary.rect.min_lon"] = boundary_bbox[0]
                params["boundary.rect.min_lat"] = boundary_bbox[1]
                params["boundary.rect.max_lon"] = boundary_bbox[2]
                params["boundary.rect.max_lat"] = boundary_bbox[3]
            if boundary_country:
                params["boundary.country"] = ",".join(boundary_country)
            if layers:
                params["layers"] = ",".join(layers)
            
            url = f"{self.base_url}/geocode/search"
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            return data.get("features", [])
            
        except Exception as e:
            logger.error(f"Failed to geocode '{text}': {str(e)}")
            return self._get_mock_geocode(text, size)
    
    async def reverse_geocode(self, 
                            point: List[float],
                            boundary_country: List[str] = None,
                            size: int = 1,
                            layers: List[str] = None) -> List[Dict[str, Any]]:
        """Reverse geocode coordinates to address"""
        try:
            if self.mock_mode:
                return self._get_mock_reverse_geocode(point, size)
            
            params = {
                "api_key": self.api_key,
                "point.lon": point[0],
                "point.lat": point[1],
                "size": size
            }
            
            if boundary_country:
                params["boundary.country"] = ",".join(boundary_country)
            if layers:
                params["layers"] = ",".join(layers)
            
            url = f"{self.base_url}/geocode/reverse"
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            return data.get("features", [])
            
        except Exception as e:
            logger.error(f"Failed to reverse geocode {point}: {str(e)}")
            return self._get_mock_reverse_geocode(point, size)
    
    # Helper methods for parsing responses
    def _parse_directions_response(self, data: Dict[str, Any], profile: str, preference: str, units: str, language: str) -> Route:
        """Parse directions API response"""
        route_data = data["routes"][0]
        
        segments = []
        for segment_data in route_data["segments"]:
            segment = RouteSegment(
                distance=segment_data["distance"],
                duration=segment_data["duration"],
                steps=segment_data.get("steps", []),
                geometry=segment_data.get("geometry", []),
                instructions=[step.get("instruction", "") for step in segment_data.get("steps", [])],
                waypoint_index=segment_data.get("waypoint_index", 0),
                ascent=segment_data.get("ascent"),
                descent=segment_data.get("descent")
            )
            segments.append(segment)
        
        return Route(
            total_distance=route_data["summary"]["distance"],
            total_duration=route_data["summary"]["duration"],
            segments=segments,
            geometry=route_data.get("geometry", []),
            bbox=route_data.get("bbox", []),
            waypoints=route_data.get("waypoints", []),
            summary=route_data["summary"],
            warnings=route_data.get("warnings", []),
            profile=profile,
            preference=preference,
            units=units,
            language=language,
            created_at=datetime.now()
        )
    
    def _parse_isochrones_response(self, data: Dict[str, Any], range_type: str) -> List[Isochrone]:
        """Parse isochrones API response"""
        isochrones = []
        
        for feature in data["features"]:
            properties = feature["properties"]
            geometry = feature["geometry"]
            
            isochrone = Isochrone(
                center=properties.get("center", [0, 0]),
                range_value=properties.get("value", 0),
                range_type=range_type,
                geometry=geometry["coordinates"],
                area=properties.get("area", 0),
                reachfactor=properties.get("reachfactor", 0),
                total_pop=properties.get("total_pop")
            )
            isochrones.append(isochrone)
        
        return isochrones
    
    def _parse_pois_response(self, data: Dict[str, Any]) -> List[POI]:
        """Parse POIs API response"""
        pois = []
        
        for feature in data.get("features", []):
            properties = feature["properties"]
            geometry = feature["geometry"]
            
            poi = POI(
                id=str(properties.get("osm_id", "unknown")),
                name=properties.get("osm_tags", {}).get("name", "Unknown"),
                category=properties.get("category_ids", {}).get("category_name", "Unknown"),
                subcategory=properties.get("category_ids", {}).get("sub_category_name", "Unknown"),
                location=geometry["coordinates"],
                distance=properties.get("distance", 0),
                address=properties.get("osm_tags", {}).get("address"),
                phone=properties.get("osm_tags", {}).get("phone"),
                website=properties.get("osm_tags", {}).get("website"),
                opening_hours=properties.get("osm_tags", {}).get("opening_hours"),
                rating=properties.get("osm_tags", {}).get("rating"),
                wheelchair=properties.get("osm_tags", {}).get("wheelchair") == "yes"
            )
            pois.append(poi)
        
        return pois
    
    # Mock data methods for testing and fallback
    def _get_mock_directions(self, coordinates: List[List[float]], profile: str, preference: str) -> Route:
        """Generate mock directions data"""
        import random
        import math
        
        # Calculate approximate distance and duration
        total_distance = 0
        total_duration = 0
        
        segments = []
        for i in range(len(coordinates) - 1):
            start = coordinates[i]
            end = coordinates[i + 1]
            
            # Calculate distance using Haversine formula (approximate)
            lat1, lon1 = math.radians(start[1]), math.radians(start[0])
            lat2, lon2 = math.radians(end[1]), math.radians(end[0])
            
            dlat = lat2 - lat1
            dlon = lon2 - lon1
            a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
            c = 2 * math.asin(math.sqrt(a))
            distance = 6371000 * c  # Earth radius in meters
            
            # Estimate duration based on profile
            speed_kmh = {
                "driving-car": 50,
                "foot-walking": 5,
                "cycling-regular": 15,
                "wheelchair": 4
            }.get(profile, 50)
            
            duration = (distance / 1000) / speed_kmh * 3600  # seconds
            
            segment = RouteSegment(
                distance=distance,
                duration=duration,
                steps=[
                    {"instruction": f"Head towards destination {i+1}", "distance": distance/2, "duration": duration/2},
                    {"instruction": f"Arrive at destination {i+1}", "distance": distance/2, "duration": duration/2}
                ],
                geometry=[start, end],
                instructions=[f"Head towards destination {i+1}", f"Arrive at destination {i+1}"],
                waypoint_index=i
            )
            
            segments.append(segment)
            total_distance += distance
            total_duration += duration
        
        return Route(
            total_distance=total_distance,
            total_duration=total_duration,
            segments=segments,
            geometry=coordinates,
            bbox=[
                min(coord[0] for coord in coordinates),
                min(coord[1] for coord in coordinates),
                max(coord[0] for coord in coordinates),
                max(coord[1] for coord in coordinates)
            ],
            waypoints=[{"location": coord, "name": f"Waypoint {i}"} for i, coord in enumerate(coordinates)],
            summary={"distance": total_distance, "duration": total_duration},
            warnings=[],
            profile=profile,
            preference=preference,
            units="m",
            language="en",
            created_at=datetime.now()
        )
    
    def _get_mock_isochrones(self, locations: List[List[float]], range_values: List[float], range_type: str, profile: str) -> List[Isochrone]:
        """Generate mock isochrones data"""
        import random
        import math
        
        isochrones = []
        
        for i, location in enumerate(locations):
            for range_value in range_values:
                # Generate a rough polygon around the location
                center_lon, center_lat = location
                
                # Convert range to approximate radius in degrees
                if range_type == "time":
                    # Assume average speed based on profile
                    speed_ms = {
                        "driving-car": 13.9,  # 50 km/h
                        "foot-walking": 1.4,  # 5 km/h
                        "cycling-regular": 4.2,  # 15 km/h
                    }.get(profile, 13.9)
                    radius_m = range_value * speed_ms
                else:
                    radius_m = range_value
                
                # Convert meters to degrees (approximate)
                radius_deg = radius_m / 111000  # roughly 111km per degree
                
                # Generate polygon points
                polygon_points = []
                for angle in range(0, 360, 30):  # 12 points
                    angle_rad = math.radians(angle)
                    point_lat = center_lat + radius_deg * math.cos(angle_rad)
                    point_lon = center_lon + radius_deg * math.sin(angle_rad)
                    polygon_points.append([point_lon, point_lat])
                
                # Close the polygon
                polygon_points.append(polygon_points[0])
                
                isochrone = Isochrone(
                    center=location,
                    range_value=range_value,
                    range_type=range_type,
                    geometry=[polygon_points],
                    area=math.pi * (radius_m ** 2),  # approximate area
                    reachfactor=random.uniform(0.8, 1.0),
                    total_pop=random.randint(1000, 50000) if random.random() > 0.5 else None
                )
                
                isochrones.append(isochrone)
        
        return isochrones
    
    def _get_mock_matrix(self, locations: List[List[float]], profile: str, sources: List[int] = None, destinations: List[int] = None, metrics: List[str] = None) -> Dict[str, Any]:
        """Generate mock matrix data"""
        import random
        import math
        
        n_locations = len(locations)
        
        # Generate distance and duration matrices
        distances = []
        durations = []
        
        for i in range(n_locations):
            dist_row = []
            dur_row = []
            
            for j in range(n_locations):
                if i == j:
                    dist_row.append(0)
                    dur_row.append(0)
                else:
                    # Calculate approximate distance
                    lat1, lon1 = math.radians(locations[i][1]), math.radians(locations[i][0])
                    lat2, lon2 = math.radians(locations[j][1]), math.radians(locations[j][0])
                    
                    dlat = lat2 - lat1
                    dlon = lon2 - lon1
                    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
                    c = 2 * math.asin(math.sqrt(a))
                    distance = 6371000 * c  # Earth radius in meters
                    
                    # Estimate duration based on profile
                    speed_kmh = {
                        "driving-car": 50,
                        "foot-walking": 5,
                        "cycling-regular": 15,
                    }.get(profile, 50)
                    
                    duration = (distance / 1000) / speed_kmh * 3600  # seconds
                    
                    dist_row.append(distance)
                    dur_row.append(duration)
            
            distances.append(dist_row)
            durations.append(dur_row)
        
        result = {
            "distances": distances,
            "durations": durations,
            "sources": [{"location": loc} for loc in locations],
            "destinations": [{"location": loc} for loc in locations]
        }
        
        return result
    
    def _get_mock_pois(self, request_type: str, geometry: Dict[str, Any] = None, bbox: List[float] = None, limit: int = 200) -> List[POI]:
        """Generate mock POIs data"""
        import random
        
        # Determine search area
        if bbox:
            min_lon, min_lat, max_lon, max_lat = bbox
        elif geometry and "bbox" in geometry:
            min_lon, min_lat, max_lon, max_lat = geometry["bbox"]
        else:
            # Default area (roughly Manhattan)
            min_lon, min_lat, max_lon, max_lat = -74.02, 40.70, -73.93, 40.80
        
        categories = [
            "Restaurant", "Hotel", "Tourist Attraction", "Shopping", "Transportation",
            "Healthcare", "Education", "Entertainment", "Services", "Recreation"
        ]
        
        subcategories = {
            "Restaurant": ["Fast Food", "Fine Dining", "Cafe", "Bar"],
            "Hotel": ["Luxury", "Budget", "Boutique", "Business"],
            "Tourist Attraction": ["Museum", "Monument", "Park", "Gallery"],
            "Shopping": ["Mall", "Market", "Boutique", "Department Store"],
            "Transportation": ["Bus Stop", "Train Station", "Airport", "Taxi Stand"]
        }
        
        pois = []
        
        for i in range(min(limit, 50)):
            category = random.choice(categories)
            subcategory = random.choice(subcategories.get(category, ["General"]))
            
            # Generate random location within bounds
            lon = random.uniform(min_lon, max_lon)
            lat = random.uniform(min_lat, max_lat)
            
            poi = POI(
                id=f"mock_poi_{i+1}",
                name=f"{subcategory} {i+1}",
                category=category,
                subcategory=subcategory,
                location=[lon, lat],
                distance=random.uniform(100, 5000),
                address=f"{random.randint(100, 999)} Street {i+1}",
                phone=f"+1-555-{random.randint(1000, 9999)}",
                website=f"https://example{i+1}.com",
                opening_hours={"monday": "09:00-17:00", "tuesday": "09:00-17:00"},
                rating=round(random.uniform(3.0, 5.0), 1),
                wheelchair=random.choice([True, False, None])
            )
            
            pois.append(poi)
        
        return pois
    
    def _get_mock_geocode(self, text: str, size: int) -> List[Dict[str, Any]]:
        """Generate mock geocoding results"""
        import random
        
        results = []
        
        for i in range(min(size, 3)):
            # Generate coordinates based on text hash for consistency
            text_hash = hash(text) % 1000
            base_lat = 40.7128 + (text_hash % 100) / 1000
            base_lon = -74.0060 + (text_hash % 100) / 1000
            
            result = {
                "type": "Feature",
                "properties": {
                    "id": f"mock_geocode_{i+1}",
                    "gid": f"openstreetmap:venue:mock_{i+1}",
                    "layer": "venue",
                    "source": "openstreetmap",
                    "source_id": f"mock_{i+1}",
                    "name": f"{text} - Result {i+1}",
                    "confidence": round(random.uniform(0.7, 1.0), 2),
                    "match_type": "exact" if i == 0 else "fallback",
                    "accuracy": "point",
                    "country": "United States",
                    "country_gid": "whosonfirst:country:85633793",
                    "country_a": "USA",
                    "region": "New York",
                    "region_gid": "whosonfirst:region:85688543",
                    "region_a": "NY",
                    "locality": "New York",
                    "locality_gid": "whosonfirst:locality:85977539",
                    "label": f"{text} - Result {i+1}, New York, NY, USA"
                },
                "geometry": {
                    "type": "Point",
                    "coordinates": [base_lon + i * 0.001, base_lat + i * 0.001]
                },
                "bbox": [
                    base_lon + i * 0.001 - 0.001,
                    base_lat + i * 0.001 - 0.001,
                    base_lon + i * 0.001 + 0.001,
                    base_lat + i * 0.001 + 0.001
                ]
            }
            
            results.append(result)
        
        return results
    
    def _get_mock_reverse_geocode(self, point: List[float], size: int) -> List[Dict[str, Any]]:
        """Generate mock reverse geocoding results"""
        lon, lat = point
        
        results = []
        
        for i in range(min(size, 2)):
            result = {
                "type": "Feature",
                "properties": {
                    "id": f"mock_reverse_{i+1}",
                    "gid": f"openstreetmap:address:mock_{i+1}",
                    "layer": "address",
                    "source": "openstreetmap",
                    "source_id": f"mock_reverse_{i+1}",
                    "name": f"{random.randint(100, 999)} Street Name",
                    "housenumber": str(random.randint(100, 999)),
                    "street": "Street Name",
                    "confidence": round(random.uniform(0.8, 1.0), 2),
                    "accuracy": "point",
                    "country": "United States",
                    "country_gid": "whosonfirst:country:85633793",
                    "country_a": "USA",
                    "region": "New York",
                    "region_gid": "whosonfirst:region:85688543",
                    "region_a": "NY",
                    "locality": "New York",
                    "locality_gid": "whosonfirst:locality:85977539",
                    "label": f"{random.randint(100, 999)} Street Name, New York, NY, USA"
                },
                "geometry": {
                    "type": "Point",
                    "coordinates": [lon + i * 0.0001, lat + i * 0.0001]
                }
            }
            
            results.append(result)
        
        return results
    
    async def health_check(self) -> Dict[str, Any]:
        """Check service health"""
        try:
            if self.mock_mode:
                return {
                    "status": "healthy",
                    "mode": "mock",
                    "message": "Service running in mock mode"
                }
            
            # Test with a simple geocoding request
            headers = {"Authorization": self.api_key}
            params = {"api_key": self.api_key, "text": "New York", "size": 1}
            
            response = requests.get(
                f"{self.base_url}/geocode/search",
                params=params,
                timeout=10
            )
            
            if response.status_code == 200:
                return {
                    "status": "healthy",
                    "mode": "live",
                    "message": "Service operational"
                }
            else:
                return {
                    "status": "degraded",
                    "mode": "live",
                    "message": f"API returned status {response.status_code}"
                }
                
        except Exception as e:
            return {
                "status": "unhealthy",
                "mode": "unknown",
                "error": str(e),
                "message": "Service health check failed"
            }