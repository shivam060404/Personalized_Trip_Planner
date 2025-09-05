from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from datetime import datetime
from loguru import logger
import uuid

from semantic_kernel import Kernel
from semantic_kernel.functions import KernelArguments
from langchain.memory import ConversationBufferMemory
from langchain.schema import BaseMessage, HumanMessage, AIMessage

from models.schemas import AgentState, AgentStatus
from database.connection import get_db_session
from database.models import Agent as AgentModel, AgentLog

class BaseAgent(ABC):
    """Base class for all AI agents in the trip planning system"""
    
    def __init__(self, name: str, agent_type: str, kernel: Kernel, description: str = ""):
        self.name = name
        self.agent_type = agent_type
        self.agent_id = str(uuid.uuid4())
        self.kernel = kernel
        self.description = description
        
        # Agent state
        self.status = AgentStatus.IDLE
        self.current_task = None
        self.last_activity = datetime.now()
        self.performance_metrics = {
            "tasks_completed": 0,
            "success_rate": 1.0,
            "average_processing_time": 0.0,
            "errors_count": 0
        }
        
        # Memory and context
        self.memory = ConversationBufferMemory(return_messages=True)
        self.context = {}
        self.capabilities = []
        
        # Configuration
        self.config = {
            "max_retries": 3,
            "timeout_seconds": 300,
            "enable_logging": True
        }
        
        logger.info(f"Initialized {self.agent_type} agent: {self.name}")
    
    async def initialize(self):
        """Initialize the agent - to be implemented by subclasses"""
        try:
            # Register agent in database
            await self._register_agent()
            
            # Load agent-specific configuration
            await self._load_configuration()
            
            # Initialize agent-specific resources
            await self._initialize_resources()
            
            self.status = AgentStatus.IDLE
            logger.info(f"Agent {self.name} initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize agent {self.name}: {str(e)}")
            self.status = AgentStatus.ERROR
            raise
    
    async def _register_agent(self):
        """Register agent in database"""
        try:
            async with get_db_session() as session:
                # Check if agent already exists
                existing_agent = await session.get(AgentModel, self.agent_id)
                
                if not existing_agent:
                    agent_record = AgentModel(
                        id=self.agent_id,
                        agent_type=self.agent_type,
                        name=self.name,
                        description=self.description,
                        config=self.config,
                        capabilities=self.capabilities,
                        status=self.status.value,
                        performance_metrics=self.performance_metrics
                    )
                    session.add(agent_record)
                    await session.commit()
                    logger.info(f"Agent {self.name} registered in database")
                
        except Exception as e:
            logger.error(f"Failed to register agent {self.name}: {str(e)}")
            raise
    
    async def _load_configuration(self):
        """Load agent configuration - to be overridden by subclasses"""
        pass
    
    async def _initialize_resources(self):
        """Initialize agent-specific resources - to be overridden by subclasses"""
        pass
    
    @abstractmethod
    async def process(self, input_data: Any, context: Dict = None) -> Dict[str, Any]:
        """Main processing method - must be implemented by subclasses"""
        pass
    
    @abstractmethod
    def get_system_message(self) -> str:
        """Get system message for the agent - must be implemented by subclasses"""
        pass
    
    async def execute_task(self, task_name: str, input_data: Any, context: Dict = None) -> Dict[str, Any]:
        """Execute a task with error handling and logging"""
        task_id = str(uuid.uuid4())
        start_time = datetime.now()
        
        try:
            self.status = AgentStatus.WORKING
            self.current_task = task_name
            self.last_activity = start_time
            
            # Log task start
            await self._log_action(
                action=f"task_started_{task_name}",
                details={
                    "task_id": task_id,
                    "input_data_type": type(input_data).__name__,
                    "context_keys": list(context.keys()) if context else []
                }
            )
            
            # Execute the main processing
            result = await self.process(input_data, context)
            
            # Calculate processing time
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Update performance metrics
            self._update_performance_metrics(processing_time, success=True)
            
            # Log task completion
            await self._log_action(
                action=f"task_completed_{task_name}",
                details={
                    "task_id": task_id,
                    "processing_time": processing_time,
                    "result_keys": list(result.keys()) if isinstance(result, dict) else []
                }
            )
            
            self.status = AgentStatus.IDLE
            self.current_task = None
            
            return result
            
        except Exception as e:
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Update performance metrics
            self._update_performance_metrics(processing_time, success=False)
            
            # Log error
            await self._log_action(
                action=f"task_failed_{task_name}",
                details={
                    "task_id": task_id,
                    "processing_time": processing_time,
                    "error": str(e)
                },
                success=False,
                error_message=str(e)
            )
            
            self.status = AgentStatus.ERROR
            logger.error(f"Task {task_name} failed for agent {self.name}: {str(e)}")
            raise
    
    def _update_performance_metrics(self, processing_time: float, success: bool):
        """Update agent performance metrics"""
        self.performance_metrics["tasks_completed"] += 1
        
        if success:
            # Update average processing time
            current_avg = self.performance_metrics["average_processing_time"]
            task_count = self.performance_metrics["tasks_completed"]
            new_avg = ((current_avg * (task_count - 1)) + processing_time) / task_count
            self.performance_metrics["average_processing_time"] = new_avg
        else:
            self.performance_metrics["errors_count"] += 1
        
        # Update success rate
        total_tasks = self.performance_metrics["tasks_completed"]
        errors = self.performance_metrics["errors_count"]
        self.performance_metrics["success_rate"] = (total_tasks - errors) / total_tasks
    
    async def _log_action(self, action: str, details: Dict = None, success: bool = True, 
                         error_message: str = None, user_id: str = None, trip_id: str = None):
        """Log agent action to database"""
        if not self.config.get("enable_logging", True):
            return
        
        try:
            async with get_db_session() as session:
                log_entry = AgentLog(
                    agent_id=self.agent_id,
                    action=action,
                    message=f"Agent {self.name} executed {action}",
                    input_data=details,
                    success=success,
                    error_message=error_message,
                    user_id=user_id,
                    trip_id=trip_id,
                    execution_time_ms=int((datetime.now() - self.last_activity).total_seconds() * 1000)
                )
                session.add(log_entry)
                await session.commit()
                
        except Exception as e:
            logger.error(f"Failed to log action for agent {self.name}: {str(e)}")
    
    async def log_action(self, action: str, details: Dict = None, success: bool = True, 
                        error_message: str = None, user_id: str = None, trip_id: str = None):
        """Public method to log actions"""
        await self._log_action(action, details, success, error_message, user_id, trip_id)
    
    async def get_status(self) -> AgentState:
        """Get current agent status"""
        return AgentState(
            agent_id=self.agent_id,
            agent_type=self.agent_type,
            status=self.status,
            current_task=self.current_task,
            last_activity=self.last_activity,
            performance_metrics=self.performance_metrics
        )
    
    async def update_context(self, new_context: Dict):
        """Update agent context"""
        self.context.update(new_context)
        self.last_activity = datetime.now()
    
    def add_to_memory(self, message: str, is_human: bool = True):
        """Add message to agent memory"""
        if is_human:
            self.memory.chat_memory.add_user_message(message)
        else:
            self.memory.chat_memory.add_ai_message(message)
    
    def get_memory_messages(self) -> List[BaseMessage]:
        """Get messages from memory"""
        return self.memory.chat_memory.messages
    
    def clear_memory(self):
        """Clear agent memory"""
        self.memory.clear()
    
    async def handle_error(self, error: Exception, context: Dict = None) -> Dict[str, Any]:
        """Handle errors with retry logic"""
        error_context = {
            "error_type": type(error).__name__,
            "error_message": str(error),
            "agent_name": self.name,
            "context": context or {}
        }
        
        await self._log_action(
            action="error_handled",
            details=error_context,
            success=False,
            error_message=str(error)
        )
        
        return {
            "status": "error",
            "error": error_context,
            "recovery_suggestions": self._get_recovery_suggestions(error)
        }
    
    def _get_recovery_suggestions(self, error: Exception) -> List[str]:
        """Get recovery suggestions based on error type"""
        suggestions = []
        
        if "timeout" in str(error).lower():
            suggestions.append("Increase timeout duration")
            suggestions.append("Retry with smaller data chunks")
        
        if "api" in str(error).lower():
            suggestions.append("Check API credentials")
            suggestions.append("Verify API endpoint availability")
            suggestions.append("Check rate limits")
        
        if "database" in str(error).lower():
            suggestions.append("Check database connection")
            suggestions.append("Verify database permissions")
        
        if not suggestions:
            suggestions.append("Review agent configuration")
            suggestions.append("Check system resources")
            suggestions.append("Contact system administrator")
        
        return suggestions
    
    async def cleanup(self):
        """Cleanup agent resources"""
        try:
            # Clear memory
            self.clear_memory()
            
            # Update status
            self.status = AgentStatus.IDLE
            self.current_task = None
            
            # Log cleanup
            await self._log_action("agent_cleanup", {"agent_name": self.name})
            
            logger.info(f"Agent {self.name} cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during agent cleanup: {str(e)}")
    
    def __str__(self):
        return f"{self.agent_type}Agent({self.name})"
    
    def __repr__(self):
        return f"{self.agent_type}Agent(name='{self.name}', status='{self.status}', id='{self.agent_id}')"