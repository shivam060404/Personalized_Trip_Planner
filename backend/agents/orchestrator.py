import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime
from loguru import logger
import json

from autogen import ConversableAgent, GroupChat, GroupChatManager
from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.open_ai import OpenAIChatCompletion
from langchain.memory import ConversationBufferMemory
from langchain.schema import BaseMessage

from .personalization_agent import PersonalizationAgent
from .planner_agent import PlannerAgent
from .feasibility_agent import FeasibilityAgent
from .booking_agent import BookingAgent
from .monitor_agent import MonitorAgent
from .audit_agent import AuditAgent
from models.schemas import TripRequest, TripResponse, AgentState, AgentStatus
from database.connection import get_db_session
from utils.config import get_settings

class AgentOrchestrator:
    """Orchestrates multiple AI agents for trip planning"""
    
    def __init__(self):
        self.settings = get_settings()
        self.kernel = None
        self.agents: Dict[str, Any] = {}
        self.group_chat = None
        self.group_chat_manager = None
        self.memory = ConversationBufferMemory(return_messages=True)
        self.session_id = None
        self.active_sessions: Dict[str, Dict] = {}
        
    async def initialize(self):
        """Initialize all agents and the orchestration system"""
        try:
            logger.info("Initializing Agent Orchestrator...")
            
            # Initialize Semantic Kernel
            self.kernel = Kernel()
            
            # Add OpenAI service to kernel
            self.kernel.add_service(
                OpenAIChatCompletion(
                    ai_model_id="gpt-4-turbo-preview",
                    api_key=self.settings.openai_api_key
                )
            )
            
            # Initialize specialized agents
            await self._initialize_agents()
            
            # Setup group chat for agent collaboration
            await self._setup_group_chat()
            
            logger.info("Agent Orchestrator initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Agent Orchestrator: {str(e)}")
            raise
    
    async def _initialize_agents(self):
        """Initialize all specialized agents"""
        try:
            # Personalization Agent
            self.agents['personalization'] = PersonalizationAgent(
                name="PersonalizationAgent",
                kernel=self.kernel
            )
            await self.agents['personalization'].initialize()
            
            # Planner Agent
            self.agents['planner'] = PlannerAgent(
                name="PlannerAgent",
                kernel=self.kernel
            )
            await self.agents['planner'].initialize()
            
            # Feasibility & Pricing Agent
            self.agents['feasibility'] = FeasibilityAgent(
                name="FeasibilityAgent",
                kernel=self.kernel
            )
            await self.agents['feasibility'].initialize()
            
            # Booking Agent (HITL)
            self.agents['booking'] = BookingAgent(
                name="BookingAgent",
                kernel=self.kernel
            )
            await self.agents['booking'].initialize()
            
            # Monitor & Recovery Agent
            self.agents['monitor'] = MonitorAgent(
                name="MonitorAgent",
                kernel=self.kernel
            )
            await self.agents['monitor'].initialize()
            
            # Audit & Logging Agent
            self.agents['audit'] = AuditAgent(
                name="AuditAgent",
                kernel=self.kernel
            )
            await self.agents['audit'].initialize()
            
            logger.info(f"Initialized {len(self.agents)} specialized agents")
            
        except Exception as e:
            logger.error(f"Failed to initialize agents: {str(e)}")
            raise
    
    async def _setup_group_chat(self):
        """Setup AutoGen group chat for agent collaboration"""
        try:
            # Create AutoGen agents for group chat
            autogen_agents = []
            
            for agent_name, agent in self.agents.items():
                autogen_agent = ConversableAgent(
                    name=agent_name,
                    system_message=agent.get_system_message(),
                    llm_config={
                        "config_list": [{
                            "model": "gpt-4-turbo-preview",
                            "api_key": self.settings.openai_api_key
                        }]
                    },
                    human_input_mode="NEVER",
                    max_consecutive_auto_reply=3
                )
                autogen_agents.append(autogen_agent)
            
            # Create group chat
            self.group_chat = GroupChat(
                agents=autogen_agents,
                messages=[],
                max_round=20,
                speaker_selection_method="round_robin"
            )
            
            # Create group chat manager
            self.group_chat_manager = GroupChatManager(
                groupchat=self.group_chat,
                llm_config={
                    "config_list": [{
                        "model": "gpt-4-turbo-preview",
                        "api_key": self.settings.openai_api_key
                    }]
                }
            )
            
            logger.info("Group chat setup completed")
            
        except Exception as e:
            logger.error(f"Failed to setup group chat: {str(e)}")
            raise
    
    async def plan_trip(self, trip_request: TripRequest, user_context: Dict) -> TripResponse:
        """Main orchestration method for trip planning"""
        session_id = f"trip_{trip_request.user_id}_{datetime.now().isoformat()}"
        self.session_id = session_id
        
        try:
            logger.info(f"Starting trip planning session: {session_id}")
            start_time = datetime.now()
            
            # Initialize session context
            session_context = {
                "session_id": session_id,
                "trip_request": trip_request,
                "user_context": user_context,
                "start_time": start_time,
                "agent_outputs": {},
                "warnings": [],
                "next_steps": []
            }
            
            self.active_sessions[session_id] = session_context
            
            # Log trip planning start
            await self.agents['audit'].log_action(
                action="trip_planning_started",
                details={
                    "session_id": session_id,
                    "user_id": trip_request.user_id,
                    "destinations": [d.dict() for d in trip_request.destinations],
                    "budget": trip_request.budget
                }
            )
            
            # Step 1: Personalization Agent - Build user profile and preferences
            logger.info("Step 1: Running Personalization Agent")
            personalization_result = await self.agents['personalization'].process(
                trip_request, user_context
            )
            session_context["agent_outputs"]["personalization"] = personalization_result
            
            # Step 2: Planner Agent - Generate initial itineraries
            logger.info("Step 2: Running Planner Agent")
            planner_result = await self.agents['planner'].process(
                trip_request, personalization_result
            )
            session_context["agent_outputs"]["planner"] = planner_result
            
            # Step 3: Feasibility Agent - Validate and price itineraries
            logger.info("Step 3: Running Feasibility Agent")
            feasibility_result = await self.agents['feasibility'].process(
                planner_result, trip_request
            )
            session_context["agent_outputs"]["feasibility"] = feasibility_result
            
            # Step 4: Group collaboration for refinement
            logger.info("Step 4: Agent collaboration for refinement")
            collaboration_result = await self._run_agent_collaboration(
                session_context
            )
            
            # Step 5: Prepare final response
            processing_time = (datetime.now() - start_time).total_seconds()
            
            response = TripResponse(
                request_id=session_id,
                status="completed",
                proposed_itineraries=feasibility_result.get("validated_itineraries", []),
                agent_reasoning={
                    agent_name: output.get("reasoning", "")
                    for agent_name, output in session_context["agent_outputs"].items()
                },
                processing_time=processing_time,
                warnings=session_context["warnings"],
                next_steps=session_context["next_steps"]
            )
            
            # Log completion
            await self.agents['audit'].log_action(
                action="trip_planning_completed",
                details={
                    "session_id": session_id,
                    "processing_time": processing_time,
                    "itineraries_count": len(response.proposed_itineraries),
                    "total_cost_range": self._get_cost_range(response.proposed_itineraries)
                }
            )
            
            logger.info(f"Trip planning completed for session: {session_id}")
            return response
            
        except Exception as e:
            logger.error(f"Trip planning failed for session {session_id}: {str(e)}")
            
            # Log error
            await self.agents['audit'].log_action(
                action="trip_planning_failed",
                details={
                    "session_id": session_id,
                    "error": str(e),
                    "user_id": trip_request.user_id
                },
                success=False,
                error_message=str(e)
            )
            
            raise
        
        finally:
            # Cleanup session
            if session_id in self.active_sessions:
                del self.active_sessions[session_id]
    
    async def _run_agent_collaboration(self, session_context: Dict) -> Dict:
        """Run collaborative refinement between agents"""
        try:
            # Prepare collaboration prompt
            collaboration_prompt = self._build_collaboration_prompt(session_context)
            
            # Start group chat
            chat_result = await self.group_chat_manager.a_initiate_chat(
                message=collaboration_prompt,
                max_turns=10
            )
            
            # Extract insights from collaboration
            collaboration_insights = self._extract_collaboration_insights(chat_result)
            
            return collaboration_insights
            
        except Exception as e:
            logger.error(f"Agent collaboration failed: {str(e)}")
            return {"status": "failed", "error": str(e)}
    
    def _build_collaboration_prompt(self, session_context: Dict) -> str:
        """Build prompt for agent collaboration"""
        trip_request = session_context["trip_request"]
        agent_outputs = session_context["agent_outputs"]
        
        prompt = f"""
        TRIP PLANNING COLLABORATION SESSION
        
        Trip Request Summary:
        - Destinations: {[d.city + ', ' + d.country for d in trip_request.destinations]}
        - Dates: {trip_request.start_date} to {trip_request.end_date}
        - Budget: ${trip_request.budget:,}
        - Travelers: {trip_request.travelers}
        - Type: {trip_request.trip_type}
        
        Current Agent Outputs:
        {json.dumps(agent_outputs, indent=2, default=str)}
        
        Please collaborate to:
        1. Identify any gaps or issues in the proposed itineraries
        2. Suggest improvements for better user experience
        3. Optimize costs while maintaining quality
        4. Ensure feasibility and realistic timing
        5. Add contingency plans for potential disruptions
        
        Each agent should contribute their expertise to refine the final recommendations.
        """
        
        return prompt
    
    def _extract_collaboration_insights(self, chat_result) -> Dict:
        """Extract insights from agent collaboration"""
        # This would parse the chat result and extract actionable insights
        # For now, return a placeholder structure
        return {
            "status": "completed",
            "refinements": [],
            "consensus_score": 0.8,
            "recommendations": []
        }
    
    def _get_cost_range(self, itineraries: List) -> Dict:
        """Get cost range from itineraries"""
        if not itineraries:
            return {"min": 0, "max": 0}
        
        costs = [itinerary.get("total_cost", 0) for itinerary in itineraries]
        return {
            "min": min(costs),
            "max": max(costs),
            "average": sum(costs) / len(costs)
        }
    
    async def get_agent_status(self, agent_name: str = None) -> Dict[str, AgentState]:
        """Get status of agents"""
        if agent_name:
            if agent_name in self.agents:
                return {agent_name: await self.agents[agent_name].get_status()}
            else:
                raise ValueError(f"Agent {agent_name} not found")
        
        # Return status of all agents
        status = {}
        for name, agent in self.agents.items():
            status[name] = await agent.get_status()
        
        return status
    
    async def handle_disruption(self, disruption_data: Dict) -> Dict:
        """Handle travel disruptions"""
        try:
            logger.info(f"Handling disruption: {disruption_data.get('type', 'unknown')}")
            
            # Use Monitor Agent to assess disruption
            disruption_assessment = await self.agents['monitor'].handle_disruption(
                disruption_data
            )
            
            # If rebooking is needed, involve other agents
            if disruption_assessment.get("requires_rebooking", False):
                # Get affected bookings
                affected_bookings = disruption_assessment.get("affected_bookings", [])
                
                # Use Planner Agent to find alternatives
                alternatives = await self.agents['planner'].find_alternatives(
                    affected_bookings, disruption_data
                )
                
                # Validate alternatives with Feasibility Agent
                validated_alternatives = await self.agents['feasibility'].validate_alternatives(
                    alternatives
                )
                
                return {
                    "status": "alternatives_found",
                    "disruption_assessment": disruption_assessment,
                    "alternatives": validated_alternatives,
                    "requires_user_approval": True
                }
            
            return {
                "status": "handled",
                "disruption_assessment": disruption_assessment,
                "requires_user_approval": False
            }
            
        except Exception as e:
            logger.error(f"Failed to handle disruption: {str(e)}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def process_booking_request(self, booking_request: Dict) -> Dict:
        """Process booking request with HITL"""
        try:
            logger.info(f"Processing booking request: {booking_request.get('itinerary_id')}")
            
            # Use Booking Agent to process request
            booking_result = await self.agents['booking'].process_booking(
                booking_request
            )
            
            return booking_result
            
        except Exception as e:
            logger.error(f"Failed to process booking: {str(e)}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def cleanup(self):
        """Cleanup resources"""
        try:
            logger.info("Cleaning up Agent Orchestrator...")
            
            # Cleanup individual agents
            for agent in self.agents.values():
                if hasattr(agent, 'cleanup'):
                    await agent.cleanup()
            
            # Clear active sessions
            self.active_sessions.clear()
            
            logger.info("Agent Orchestrator cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during cleanup: {str(e)}")