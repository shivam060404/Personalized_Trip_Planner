from typing import Dict, Any, List, Optional
import json
import numpy as np
from datetime import datetime
from loguru import logger

from semantic_kernel import Kernel
from semantic_kernel.functions import kernel_function
from langchain.embeddings import OpenAIEmbeddings
from langchain.vectorstores import Chroma
from sqlalchemy import select

from .base_agent import BaseAgent
from models.schemas import TripRequest, UserPreferences
from database.connection import get_db_session
from database.models import User, UserPreference
from utils.config import get_settings

class PersonalizationAgent(BaseAgent):
    """Agent responsible for user profiling and personalization"""
    
    def __init__(self, name: str, kernel: Kernel):
        super().__init__(
            name=name,
            agent_type="personalization",
            kernel=kernel,
            description="Builds user profiles and personalizes trip recommendations based on preferences and history"
        )
        
        self.settings = get_settings()
        self.embeddings = None
        self.vector_store = None
        self.capabilities = [
            "user_profiling",
            "preference_analysis",
            "similarity_matching",
            "recommendation_personalization",
            "behavioral_analysis"
        ]
    
    async def _initialize_resources(self):
        """Initialize embeddings and vector store"""
        try:
            # Initialize OpenAI embeddings
            self.embeddings = OpenAIEmbeddings(
                openai_api_key=self.settings.openai_api_key,
                model="text-embedding-3-small"
            )
            
            # Initialize Chroma vector store
            self.vector_store = Chroma(
                collection_name="user_preferences",
                embedding_function=self.embeddings,
                persist_directory=self.settings.chroma_persist_directory
            )
            
            # Register kernel functions
            self._register_kernel_functions()
            
            logger.info("Personalization Agent resources initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize Personalization Agent resources: {str(e)}")
            raise
    
    def _register_kernel_functions(self):
        """Register kernel functions for this agent"""
        
        @kernel_function(
            description="Analyze user preferences and generate personalized recommendations",
            name="analyze_preferences"
        )
        def analyze_preferences(user_data: str, trip_context: str) -> str:
            """Analyze user preferences for trip personalization"""
            return self._analyze_user_preferences(user_data, trip_context)
        
        @kernel_function(
            description="Find similar users based on preferences",
            name="find_similar_users"
        )
        def find_similar_users(user_profile: str, limit: int = 5) -> str:
            """Find users with similar preferences"""
            return self._find_similar_users(user_profile, limit)
        
        # Add functions to kernel
        self.kernel.add_function(
            plugin_name="personalization",
            function=analyze_preferences
        )
        self.kernel.add_function(
            plugin_name="personalization",
            function=find_similar_users
        )
    
    async def process(self, trip_request: TripRequest, user_context: Dict = None) -> Dict[str, Any]:
        """Main processing method for personalization"""
        try:
            logger.info(f"Processing personalization for user: {trip_request.user_id}")
            
            # Step 1: Load or create user profile
            user_profile = await self._load_user_profile(trip_request.user_id)
            
            # Step 2: Analyze current trip preferences
            trip_preferences = await self._analyze_trip_preferences(trip_request)
            
            # Step 3: Update user profile with new preferences
            updated_profile = await self._update_user_profile(
                user_profile, trip_preferences, trip_request
            )
            
            # Step 4: Find similar users for collaborative filtering
            similar_users = await self._find_similar_users_async(updated_profile)
            
            # Step 5: Generate personalized recommendations
            recommendations = await self._generate_recommendations(
                updated_profile, trip_request, similar_users
            )
            
            # Step 6: Store updated profile and embeddings
            await self._store_user_profile(updated_profile)
            
            result = {
                "user_profile": updated_profile,
                "trip_preferences": trip_preferences,
                "similar_users": similar_users,
                "recommendations": recommendations,
                "personalization_score": self._calculate_personalization_score(updated_profile),
                "reasoning": self._generate_reasoning(updated_profile, recommendations)
            }
            
            logger.info(f"Personalization completed for user: {trip_request.user_id}")
            return result
            
        except Exception as e:
            logger.error(f"Personalization processing failed: {str(e)}")
            return await self.handle_error(e, {"user_id": trip_request.user_id})
    
    async def _load_user_profile(self, user_id: str) -> Dict[str, Any]:
        """Load user profile from database"""
        try:
            async with get_db_session() as session:
                # Load user and preferences
                user_query = select(User).where(User.id == user_id)
                user_result = await session.execute(user_query)
                user = user_result.scalar_one_or_none()
                
                if not user:
                    # Create new user profile
                    return self._create_default_profile(user_id)
                
                # Load preferences
                pref_query = select(UserPreference).where(UserPreference.user_id == user_id)
                pref_result = await session.execute(pref_query)
                preferences = pref_result.scalar_one_or_none()
                
                if not preferences:
                    return self._create_default_profile(user_id, user)
                
                return {
                    "user_id": user_id,
                    "name": user.name,
                    "email": user.email,
                    "preferences": {
                        "budget_range": (preferences.min_budget, preferences.max_budget),
                        "accommodation_types": preferences.preferred_accommodation_types or [],
                        "transportation": preferences.preferred_transportation or [],
                        "travel_pace": preferences.travel_pace,
                        "dietary_restrictions": preferences.dietary_restrictions or [],
                        "accessibility_needs": preferences.accessibility_needs or [],
                        "activity_preferences": preferences.activity_preferences or [],
                        "group_size_preference": preferences.group_size_preference
                    },
                    "trip_history": await self._load_trip_history(user_id),
                    "preference_embedding": preferences.preference_embedding,
                    "last_updated": preferences.updated_at
                }
                
        except Exception as e:
            logger.error(f"Failed to load user profile: {str(e)}")
            return self._create_default_profile(user_id)
    
    def _create_default_profile(self, user_id: str, user: User = None) -> Dict[str, Any]:
        """Create default user profile"""
        return {
            "user_id": user_id,
            "name": user.name if user else "Unknown User",
            "email": user.email if user else "",
            "preferences": {
                "budget_range": (1000, 5000),
                "accommodation_types": ["hotel"],
                "transportation": ["flight"],
                "travel_pace": "moderate",
                "dietary_restrictions": [],
                "accessibility_needs": [],
                "activity_preferences": [],
                "group_size_preference": 1
            },
            "trip_history": [],
            "preference_embedding": None,
            "last_updated": datetime.now(),
            "is_new_user": True
        }
    
    async def _load_trip_history(self, user_id: str) -> List[Dict]:
        """Load user's trip history"""
        try:
            async with get_db_session() as session:
                from database.models import Trip
                
                query = select(Trip).where(
                    Trip.user_id == user_id,
                    Trip.status.in_(["completed", "confirmed"])
                ).order_by(Trip.created_at.desc()).limit(10)
                
                result = await session.execute(query)
                trips = result.scalars().all()
                
                return [
                    {
                        "trip_id": str(trip.id),
                        "destinations": trip.destinations,
                        "trip_type": trip.trip_type,
                        "budget": trip.budget,
                        "travelers": trip.travelers,
                        "start_date": trip.start_date,
                        "end_date": trip.end_date
                    }
                    for trip in trips
                ]
                
        except Exception as e:
            logger.error(f"Failed to load trip history: {str(e)}")
            return []
    
    async def _analyze_trip_preferences(self, trip_request: TripRequest) -> Dict[str, Any]:
        """Analyze preferences from current trip request"""
        try:
            # Extract preferences from trip request
            preferences = {
                "destinations": [d.dict() for d in trip_request.destinations],
                "trip_type": trip_request.trip_type,
                "budget": trip_request.budget,
                "travelers": trip_request.travelers,
                "duration": (trip_request.end_date - trip_request.start_date).days,
                "season": self._get_season(trip_request.start_date),
                "special_requirements": trip_request.special_requirements
            }
            
            # Add explicit preferences if provided
            if trip_request.preferences:
                preferences.update({
                    "budget_range": trip_request.preferences.budget_range,
                    "accommodation_types": trip_request.preferences.preferred_accommodation,
                    "transportation": trip_request.preferences.preferred_transportation,
                    "dietary_restrictions": trip_request.preferences.dietary_restrictions,
                    "accessibility_needs": trip_request.preferences.accessibility_needs,
                    "activity_preferences": trip_request.preferences.activity_preferences,
                    "travel_pace": trip_request.preferences.travel_pace
                })
            
            return preferences
            
        except Exception as e:
            logger.error(f"Failed to analyze trip preferences: {str(e)}")
            return {}
    
    def _get_season(self, date) -> str:
        """Determine season from date"""
        month = date.month
        if month in [12, 1, 2]:
            return "winter"
        elif month in [3, 4, 5]:
            return "spring"
        elif month in [6, 7, 8]:
            return "summer"
        else:
            return "autumn"
    
    async def _update_user_profile(self, user_profile: Dict, trip_preferences: Dict, 
                                  trip_request: TripRequest) -> Dict[str, Any]:
        """Update user profile with new preferences"""
        try:
            # Merge new preferences with existing ones
            updated_preferences = user_profile["preferences"].copy()
            
            # Update budget range if new budget is outside current range
            current_min, current_max = updated_preferences["budget_range"]
            new_budget = trip_preferences.get("budget", 0)
            
            if new_budget > 0:
                updated_preferences["budget_range"] = (
                    min(current_min, new_budget),
                    max(current_max, new_budget)
                )
            
            # Update accommodation and transportation preferences
            if trip_preferences.get("accommodation_types"):
                updated_preferences["accommodation_types"] = list(set(
                    updated_preferences["accommodation_types"] + 
                    trip_preferences["accommodation_types"]
                ))
            
            if trip_preferences.get("transportation"):
                updated_preferences["transportation"] = list(set(
                    updated_preferences["transportation"] + 
                    trip_preferences["transportation"]
                ))
            
            # Update activity preferences based on trip type
            trip_type = trip_preferences.get("trip_type")
            if trip_type:
                activity_mapping = {
                    "leisure": ["sightseeing", "relaxation", "cultural"],
                    "adventure": ["outdoor", "sports", "hiking"],
                    "business": ["meetings", "networking", "urban"],
                    "romantic": ["dining", "scenic", "intimate"],
                    "family": ["family-friendly", "educational", "entertainment"]
                }
                
                if trip_type in activity_mapping:
                    new_activities = activity_mapping[trip_type]
                    updated_preferences["activity_preferences"] = list(set(
                        updated_preferences["activity_preferences"] + new_activities
                    ))
            
            # Update the profile
            user_profile["preferences"] = updated_preferences
            user_profile["last_updated"] = datetime.now()
            
            # Generate new embedding for updated preferences
            preference_text = self._preferences_to_text(updated_preferences)
            embedding = await self._generate_embedding(preference_text)
            user_profile["preference_embedding"] = embedding
            
            return user_profile
            
        except Exception as e:
            logger.error(f"Failed to update user profile: {str(e)}")
            return user_profile
    
    def _preferences_to_text(self, preferences: Dict) -> str:
        """Convert preferences to text for embedding"""
        text_parts = []
        
        # Budget
        budget_min, budget_max = preferences.get("budget_range", (0, 0))
        text_parts.append(f"Budget range: ${budget_min} to ${budget_max}")
        
        # Accommodation
        accommodations = preferences.get("accommodation_types", [])
        if accommodations:
            text_parts.append(f"Preferred accommodations: {', '.join(accommodations)}")
        
        # Transportation
        transportation = preferences.get("transportation", [])
        if transportation:
            text_parts.append(f"Preferred transportation: {', '.join(transportation)}")
        
        # Travel pace
        pace = preferences.get("travel_pace", "moderate")
        text_parts.append(f"Travel pace: {pace}")
        
        # Activities
        activities = preferences.get("activity_preferences", [])
        if activities:
            text_parts.append(f"Preferred activities: {', '.join(activities)}")
        
        # Dietary restrictions
        dietary = preferences.get("dietary_restrictions", [])
        if dietary:
            text_parts.append(f"Dietary restrictions: {', '.join(dietary)}")
        
        # Accessibility needs
        accessibility = preferences.get("accessibility_needs", [])
        if accessibility:
            text_parts.append(f"Accessibility needs: {', '.join(accessibility)}")
        
        return ". ".join(text_parts)
    
    async def _generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text"""
        try:
            embedding = await self.embeddings.aembed_query(text)
            return embedding
        except Exception as e:
            logger.error(f"Failed to generate embedding: {str(e)}")
            return []
    
    async def _find_similar_users_async(self, user_profile: Dict, limit: int = 5) -> List[Dict]:
        """Find similar users using vector similarity"""
        try:
            if not user_profile.get("preference_embedding"):
                return []
            
            # Search for similar preference embeddings
            similar_docs = self.vector_store.similarity_search_by_vector(
                user_profile["preference_embedding"],
                k=limit
            )
            
            similar_users = []
            for doc in similar_docs:
                if doc.metadata.get("user_id") != user_profile["user_id"]:
                    similar_users.append({
                        "user_id": doc.metadata.get("user_id"),
                        "similarity_score": doc.metadata.get("similarity_score", 0.0),
                        "preferences_summary": doc.page_content
                    })
            
            return similar_users
            
        except Exception as e:
            logger.error(f"Failed to find similar users: {str(e)}")
            return []
    
    def _find_similar_users(self, user_profile: str, limit: int = 5) -> str:
        """Kernel function to find similar users"""
        # This is a simplified version for the kernel function
        return json.dumps({"similar_users": [], "method": "collaborative_filtering"})
    
    def _analyze_user_preferences(self, user_data: str, trip_context: str) -> str:
        """Kernel function to analyze preferences"""
        # This would use the kernel's LLM to analyze preferences
        return json.dumps({
            "preference_analysis": "User shows preference for mid-range accommodations and cultural activities",
            "recommendations": ["Include cultural sites", "Book 3-4 star hotels", "Plan moderate pace"]
        })
    
    async def _generate_recommendations(self, user_profile: Dict, trip_request: TripRequest, 
                                      similar_users: List[Dict]) -> Dict[str, Any]:
        """Generate personalized recommendations"""
        try:
            recommendations = {
                "accommodation_suggestions": [],
                "activity_suggestions": [],
                "dining_suggestions": [],
                "transportation_suggestions": [],
                "budget_optimization": {},
                "personalization_factors": []
            }
            
            preferences = user_profile["preferences"]
            
            # Accommodation recommendations
            preferred_accommodations = preferences.get("accommodation_types", [])
            if preferred_accommodations:
                recommendations["accommodation_suggestions"] = [
                    f"Look for {acc_type} accommodations" for acc_type in preferred_accommodations
                ]
                recommendations["personalization_factors"].append("accommodation_preference")
            
            # Activity recommendations based on trip type and preferences
            activity_prefs = preferences.get("activity_preferences", [])
            if activity_prefs:
                recommendations["activity_suggestions"] = [
                    f"Include {activity} activities" for activity in activity_prefs[:3]
                ]
                recommendations["personalization_factors"].append("activity_preference")
            
            # Budget optimization
            budget_min, budget_max = preferences.get("budget_range", (0, 0))
            trip_budget = trip_request.budget
            
            if budget_min <= trip_budget <= budget_max:
                recommendations["budget_optimization"] = {
                    "status": "within_range",
                    "suggestion": "Budget aligns with user preferences"
                }
            elif trip_budget < budget_min:
                recommendations["budget_optimization"] = {
                    "status": "below_range",
                    "suggestion": f"Consider increasing budget to ${budget_min} for better options"
                }
            else:
                recommendations["budget_optimization"] = {
                    "status": "above_range",
                    "suggestion": "Opportunity for premium experiences within budget"
                }
            
            # Collaborative filtering from similar users
            if similar_users:
                recommendations["collaborative_suggestions"] = [
                    "Users with similar preferences enjoyed cultural tours",
                    "Similar travelers recommended local food experiences"
                ]
                recommendations["personalization_factors"].append("collaborative_filtering")
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Failed to generate recommendations: {str(e)}")
            return {}
    
    def _calculate_personalization_score(self, user_profile: Dict) -> float:
        """Calculate personalization score based on profile completeness"""
        try:
            score = 0.0
            max_score = 10.0
            
            preferences = user_profile.get("preferences", {})
            
            # Budget range defined (+1)
            if preferences.get("budget_range", (0, 0))[1] > 0:
                score += 1.0
            
            # Accommodation preferences (+1)
            if preferences.get("accommodation_types"):
                score += 1.0
            
            # Transportation preferences (+1)
            if preferences.get("transportation"):
                score += 1.0
            
            # Activity preferences (+2)
            activities = preferences.get("activity_preferences", [])
            score += min(len(activities) * 0.5, 2.0)
            
            # Trip history (+2)
            history = user_profile.get("trip_history", [])
            score += min(len(history) * 0.4, 2.0)
            
            # Dietary/accessibility info (+1)
            if preferences.get("dietary_restrictions") or preferences.get("accessibility_needs"):
                score += 1.0
            
            # Travel pace preference (+1)
            if preferences.get("travel_pace") != "moderate":
                score += 1.0
            
            # Embedding exists (+1)
            if user_profile.get("preference_embedding"):
                score += 1.0
            
            return min(score / max_score, 1.0)
            
        except Exception as e:
            logger.error(f"Failed to calculate personalization score: {str(e)}")
            return 0.0
    
    def _generate_reasoning(self, user_profile: Dict, recommendations: Dict) -> str:
        """Generate reasoning for personalization decisions"""
        try:
            reasoning_parts = []
            
            # Profile analysis
            is_new_user = user_profile.get("is_new_user", False)
            if is_new_user:
                reasoning_parts.append("New user profile created with default preferences.")
            else:
                reasoning_parts.append("Existing user profile updated with current trip preferences.")
            
            # Personalization factors
            factors = recommendations.get("personalization_factors", [])
            if factors:
                reasoning_parts.append(f"Personalization based on: {', '.join(factors)}.")
            
            # Budget analysis
            budget_opt = recommendations.get("budget_optimization", {})
            if budget_opt.get("status"):
                reasoning_parts.append(f"Budget analysis: {budget_opt['suggestion']}.")
            
            # Similarity analysis
            if "collaborative_filtering" in factors:
                reasoning_parts.append("Recommendations enhanced using similar user preferences.")
            
            return " ".join(reasoning_parts)
            
        except Exception as e:
            logger.error(f"Failed to generate reasoning: {str(e)}")
            return "Personalization completed with basic profile analysis."
    
    async def _store_user_profile(self, user_profile: Dict):
        """Store updated user profile and embeddings"""
        try:
            async with get_db_session() as session:
                user_id = user_profile["user_id"]
                preferences = user_profile["preferences"]
                
                # Update or create user preferences
                pref_query = select(UserPreference).where(UserPreference.user_id == user_id)
                pref_result = await session.execute(pref_query)
                user_pref = pref_result.scalar_one_or_none()
                
                if user_pref:
                    # Update existing preferences
                    user_pref.min_budget = preferences["budget_range"][0]
                    user_pref.max_budget = preferences["budget_range"][1]
                    user_pref.preferred_accommodation_types = preferences["accommodation_types"]
                    user_pref.preferred_transportation = preferences["transportation"]
                    user_pref.travel_pace = preferences["travel_pace"]
                    user_pref.dietary_restrictions = preferences["dietary_restrictions"]
                    user_pref.accessibility_needs = preferences["accessibility_needs"]
                    user_pref.activity_preferences = preferences["activity_preferences"]
                    user_pref.group_size_preference = preferences["group_size_preference"]
                    user_pref.preference_embedding = user_profile["preference_embedding"]
                    user_pref.updated_at = datetime.now()
                else:
                    # Create new preferences
                    user_pref = UserPreference(
                        user_id=user_id,
                        min_budget=preferences["budget_range"][0],
                        max_budget=preferences["budget_range"][1],
                        preferred_accommodation_types=preferences["accommodation_types"],
                        preferred_transportation=preferences["transportation"],
                        travel_pace=preferences["travel_pace"],
                        dietary_restrictions=preferences["dietary_restrictions"],
                        accessibility_needs=preferences["accessibility_needs"],
                        activity_preferences=preferences["activity_preferences"],
                        group_size_preference=preferences["group_size_preference"],
                        preference_embedding=user_profile["preference_embedding"]
                    )
                    session.add(user_pref)
                
                await session.commit()
                
                # Store in vector database for similarity search
                if user_profile["preference_embedding"]:
                    preference_text = self._preferences_to_text(preferences)
                    self.vector_store.add_texts(
                        texts=[preference_text],
                        metadatas=[{
                            "user_id": user_id,
                            "updated_at": user_profile["last_updated"].isoformat()
                        }],
                        ids=[f"user_{user_id}"]
                    )
                
                logger.info(f"User profile stored for user: {user_id}")
                
        except Exception as e:
            logger.error(f"Failed to store user profile: {str(e)}")
            raise
    
    def get_system_message(self) -> str:
        """Get system message for this agent"""
        return """
        You are a Personalization Agent specialized in building user profiles and personalizing travel recommendations.
        
        Your responsibilities:
        1. Analyze user preferences from trip requests and history
        2. Build and maintain comprehensive user profiles
        3. Generate embeddings for similarity matching
        4. Find similar users for collaborative filtering
        5. Provide personalized recommendations based on user data
        
        You have access to:
        - User preference database with vector embeddings
        - Trip history and behavioral data
        - Collaborative filtering capabilities
        - Preference analysis tools
        
        Always prioritize user privacy and provide transparent reasoning for your recommendations.
        Focus on creating meaningful personalizations that enhance the travel planning experience.
        """