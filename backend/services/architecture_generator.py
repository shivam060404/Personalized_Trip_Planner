from typing import Dict, List, Any, Optional
from datetime import datetime
import json
import os
from dataclasses import dataclass, asdict
from pathlib import Path

@dataclass
class Component:
    name: str
    type: str  # service, database, api, frontend, mobile, external
    description: str
    technologies: List[str]
    dependencies: List[str]
    endpoints: List[str] = None
    data_flow: List[str] = None
    security_features: List[str] = None

@dataclass
class SystemArchitecture:
    name: str
    version: str
    description: str
    components: List[Component]
    data_flows: List[Dict[str, Any]]
    security_layers: List[Dict[str, Any]]
    deployment_architecture: Dict[str, Any]
    api_specifications: Dict[str, Any]
    database_schema: Dict[str, Any]
    ai_agent_architecture: Dict[str, Any]
    workflow_definitions: Dict[str, Any]
    generated_at: datetime

class ArchitectureGenerator:
    """
    Service for generating comprehensive system architecture documentation.
    """
    
    def __init__(self):
        self.project_root = Path("c:/Trip_Planner_Agent")
        self.architecture = self._generate_architecture()
    
    def _generate_architecture(self) -> SystemArchitecture:
        """
        Generate complete system architecture documentation.
        """
        components = self._define_components()
        data_flows = self._define_data_flows()
        security_layers = self._define_security_layers()
        deployment_architecture = self._define_deployment_architecture()
        api_specifications = self._define_api_specifications()
        database_schema = self._define_database_schema()
        ai_agent_architecture = self._define_ai_agent_architecture()
        workflow_definitions = self._define_workflow_definitions()
        
        return SystemArchitecture(
            name="Trip Planner Agent System",
            version="1.0.0",
            description="AI-powered corporate trip planning system with multi-agent architecture, budget enforcement, and approval workflows",
            components=components,
            data_flows=data_flows,
            security_layers=security_layers,
            deployment_architecture=deployment_architecture,
            api_specifications=api_specifications,
            database_schema=database_schema,
            ai_agent_architecture=ai_agent_architecture,
            workflow_definitions=workflow_definitions,
            generated_at=datetime.utcnow()
        )
    
    def _define_components(self) -> List[Component]:
        """
        Define all system components.
        """
        return [
            # Backend Services
            Component(
                name="FastAPI Backend",
                type="service",
                description="Main backend API service handling all business logic",
                technologies=["FastAPI", "Python 3.11", "Pydantic", "SQLAlchemy", "Alembic"],
                dependencies=["PostgreSQL", "Chroma DB", "Redis"],
                endpoints=[
                    "/api/auth/*", "/api/trips/*", "/api/bookings/*", "/api/ai/*", 
                    "/api/approvals/*", "/api/notifications/*", "/api/demo/*"
                ],
                security_features=["JWT Authentication", "Role-based Access Control", "API Rate Limiting"]
            ),
            
            Component(
                name="AI Agent Service",
                type="service",
                description="Multi-agent AI system for trip planning and optimization",
                technologies=["AutoGen", "Semantic Kernel", "LangChain", "OpenAI GPT-4", "Azure OpenAI"],
                dependencies=["Vector Database", "External APIs"],
                data_flow=["User Preferences", "Trip Requirements", "External Data", "Optimized Itinerary"],
                security_features=["API Key Management", "Request Sanitization", "Response Filtering"]
            ),
            
            Component(
                name="Budget Enforcement Service",
                type="service",
                description="Comprehensive budget control and approval workflow management",
                technologies=["Python", "SQLAlchemy", "Celery"],
                dependencies=["PostgreSQL", "HITL Service", "Guardrails Service"],
                data_flow=["Budget Limits", "Spending History", "Approval Requests", "Enforcement Actions"]
            ),
            
            Component(
                name="Guardrails Service",
                type="service",
                description="Safety controls and risk assessment for bookings",
                technologies=["Python", "Rule Engine", "Risk Scoring"],
                dependencies=["Safety Controls", "Notification Service"],
                security_features=["Risk Assessment", "Violation Detection", "Automated Blocking"]
            ),
            
            Component(
                name="HITL Service",
                type="service",
                description="Human-in-the-Loop workflow management",
                technologies=["Python", "Workflow Engine", "State Machine"],
                dependencies=["PostgreSQL", "Notification Service"],
                data_flow=["Workflow Templates", "Approval Requests", "Human Decisions", "Workflow State"]
            ),
            
            Component(
                name="Safety Controls Service",
                type="service",
                description="Compliance and safety rule enforcement",
                technologies=["Python", "Rule Engine", "Compliance Framework"],
                dependencies=["PostgreSQL", "External Compliance APIs"],
                security_features=["Compliance Checking", "Audit Logging", "Violation Tracking"]
            ),
            
            Component(
                name="Notification Service",
                type="service",
                description="Multi-channel notification delivery system",
                technologies=["Python", "Firebase", "SendGrid", "WebSocket"],
                dependencies=["Firebase Cloud Messaging", "Email Service"],
                data_flow=["Notification Events", "User Preferences", "Delivery Channels", "Delivery Status"]
            ),
            
            # Databases
            Component(
                name="PostgreSQL Database",
                type="database",
                description="Primary relational database for application data",
                technologies=["PostgreSQL 15", "pgvector extension"],
                dependencies=[],
                security_features=["Encryption at Rest", "Connection Encryption", "Access Control"]
            ),
            
            Component(
                name="Chroma Vector Database",
                type="database",
                description="Vector database for AI embeddings and semantic search",
                technologies=["ChromaDB", "Vector Embeddings", "Similarity Search"],
                dependencies=["AI Agent Service"],
                data_flow=["Document Embeddings", "Query Vectors", "Similarity Results"]
            ),
            
            Component(
                name="Redis Cache",
                type="database",
                description="In-memory cache for session management and performance",
                technologies=["Redis 7", "Redis Cluster"],
                dependencies=[],
                security_features=["Authentication", "Encryption in Transit"]
            ),
            
            # Frontend Applications
            Component(
                name="Next.js Web Application",
                type="frontend",
                description="Web-based admin console and trip planning interface",
                technologies=["Next.js 14", "React 18", "TypeScript", "Tailwind CSS", "Shadcn/ui"],
                dependencies=["FastAPI Backend"],
                endpoints=["/", "/trips", "/bookings", "/admin", "/demo"],
                security_features=["HTTPS", "CSRF Protection", "XSS Prevention"]
            ),
            
            Component(
                name="React Native Mobile App",
                type="mobile",
                description="Mobile application for trip management and approvals",
                technologies=["React Native", "TypeScript", "React Native Paper", "Redux Toolkit"],
                dependencies=["FastAPI Backend", "Firebase"],
                security_features=["Biometric Authentication", "Certificate Pinning", "Secure Storage"]
            ),
            
            # External Services
            Component(
                name="Amadeus Travel API",
                type="external",
                description="Flight and hotel booking data provider",
                technologies=["REST API", "OAuth 2.0"],
                dependencies=[],
                endpoints=["/v2/shopping/flight-offers", "/v3/shopping/hotel-offers"],
                security_features=["API Key Authentication", "Rate Limiting"]
            ),
            
            Component(
                name="AviationStack API",
                type="external",
                description="Real-time flight tracking and airport information",
                technologies=["REST API", "JSON"],
                dependencies=[],
                security_features=["API Key Authentication"]
            ),
            
            Component(
                name="OpenWeather API",
                type="external",
                description="Weather data for destination planning",
                technologies=["REST API", "JSON"],
                dependencies=[],
                security_features=["API Key Authentication"]
            ),
            
            Component(
                name="OpenRouteService API",
                type="external",
                description="Routing and geocoding services",
                technologies=["REST API", "GeoJSON"],
                dependencies=[],
                security_features=["API Key Authentication"]
            ),
            
            Component(
                name="Stripe Payment API",
                type="external",
                description="Payment processing for bookings",
                technologies=["REST API", "Webhooks", "PCI DSS"],
                dependencies=[],
                security_features=["PCI Compliance", "Webhook Signatures", "Encryption"]
            ),
            
            Component(
                name="Firebase Cloud Messaging",
                type="external",
                description="Push notification delivery service",
                technologies=["Firebase", "FCM", "APNs"],
                dependencies=[],
                security_features=["Token-based Authentication", "Message Encryption"]
            )
        ]
    
    def _define_data_flows(self) -> List[Dict[str, Any]]:
        """
        Define system data flows.
        """
        return [
            {
                "name": "Trip Planning Flow",
                "description": "End-to-end trip planning from request to booking",
                "steps": [
                    "User submits trip request via web/mobile app",
                    "AI Agent Service processes requirements and preferences",
                    "External APIs queried for flights, hotels, weather data",
                    "AI generates optimized itinerary with multiple options",
                    "Budget Enforcement Service validates against user limits",
                    "Guardrails Service performs risk assessment",
                    "HITL Service initiates approval workflow if needed",
                    "Approved bookings processed through Stripe",
                    "Confirmation sent via Notification Service",
                    "Trip data stored in PostgreSQL"
                ],
                "data_types": ["User Preferences", "Trip Requirements", "External API Data", "AI Recommendations", "Approval Decisions", "Booking Confirmations"]
            },
            
            {
                "name": "Budget Enforcement Flow",
                "description": "Real-time budget monitoring and enforcement",
                "steps": [
                    "Booking request received",
                    "Current spending retrieved from database",
                    "Budget limits checked against user role and department",
                    "Risk level calculated based on amount and destination",
                    "Safety controls evaluate compliance rules",
                    "Approval workflow triggered if thresholds exceeded",
                    "Notification sent to approvers",
                    "Decision recorded and user notified"
                ],
                "data_types": ["Budget Limits", "Spending History", "Risk Scores", "Approval Requests", "Compliance Status"]
            },
            
            {
                "name": "AI Agent Coordination Flow",
                "description": "Multi-agent collaboration for trip optimization",
                "steps": [
                    "Trip Planner Agent receives user requirements",
                    "Research Agent gathers destination information",
                    "Budget Agent analyzes cost constraints",
                    "Booking Agent searches for best options",
                    "Optimization Agent creates efficient itinerary",
                    "Compliance Agent validates against policies",
                    "Coordinator Agent synthesizes final recommendations"
                ],
                "data_types": ["Agent Messages", "Research Data", "Booking Options", "Optimization Constraints", "Policy Rules"]
            },
            
            {
                "name": "Notification Flow",
                "description": "Multi-channel notification delivery",
                "steps": [
                    "Event triggers notification requirement",
                    "User notification preferences retrieved",
                    "Message content generated based on event type",
                    "Delivery channels selected (push, email, in-app)",
                    "Messages sent via appropriate services",
                    "Delivery status tracked and logged",
                    "Failed deliveries retried with backoff"
                ],
                "data_types": ["Event Data", "User Preferences", "Message Content", "Delivery Status", "Retry Policies"]
            }
        ]
    
    def _define_security_layers(self) -> List[Dict[str, Any]]:
        """
        Define security architecture layers.
        """
        return [
            {
                "layer": "Network Security",
                "components": ["HTTPS/TLS 1.3", "API Gateway", "Rate Limiting", "DDoS Protection"],
                "description": "Secure communication and traffic management"
            },
            {
                "layer": "Authentication & Authorization",
                "components": ["JWT Tokens", "OAuth 2.0", "Role-based Access Control", "Multi-factor Authentication"],
                "description": "User identity verification and access control"
            },
            {
                "layer": "Application Security",
                "components": ["Input Validation", "SQL Injection Prevention", "XSS Protection", "CSRF Tokens"],
                "description": "Application-level security controls"
            },
            {
                "layer": "Data Security",
                "components": ["Encryption at Rest", "Encryption in Transit", "Database Access Control", "Data Masking"],
                "description": "Data protection and privacy controls"
            },
            {
                "layer": "API Security",
                "components": ["API Key Management", "Request Signing", "Webhook Verification", "Scope Limitation"],
                "description": "External API integration security"
            },
            {
                "layer": "Compliance & Audit",
                "components": ["Audit Logging", "Compliance Monitoring", "Data Retention Policies", "Privacy Controls"],
                "description": "Regulatory compliance and audit trail"
            }
        ]
    
    def _define_deployment_architecture(self) -> Dict[str, Any]:
        """
        Define deployment architecture.
        """
        return {
            "environment_types": ["Development", "Staging", "Production"],
            "containerization": {
                "technology": "Docker",
                "orchestration": "Docker Compose / Kubernetes",
                "images": [
                    "trip-planner-backend",
                    "trip-planner-frontend",
                    "postgresql",
                    "redis",
                    "chromadb"
                ]
            },
            "cloud_architecture": {
                "provider": "AWS / Azure / GCP",
                "services": {
                    "compute": "ECS / AKS / GKE",
                    "database": "RDS PostgreSQL",
                    "cache": "ElastiCache Redis",
                    "storage": "S3 / Blob Storage",
                    "cdn": "CloudFront / Azure CDN",
                    "monitoring": "CloudWatch / Application Insights"
                }
            },
            "scaling_strategy": {
                "horizontal_scaling": "Auto-scaling groups for backend services",
                "vertical_scaling": "Database and cache instance sizing",
                "load_balancing": "Application Load Balancer with health checks",
                "caching_strategy": "Multi-layer caching (Redis, CDN, Application)"
            },
            "backup_strategy": {
                "database_backups": "Daily automated backups with point-in-time recovery",
                "file_backups": "S3 cross-region replication",
                "disaster_recovery": "Multi-AZ deployment with automated failover"
            }
        }
    
    def _define_api_specifications(self) -> Dict[str, Any]:
        """
        Define API specifications.
        """
        return {
            "api_version": "v1",
            "base_url": "https://api.tripplanner.company.com/v1",
            "authentication": "Bearer JWT tokens",
            "content_type": "application/json",
            "rate_limiting": "1000 requests per hour per user",
            "endpoints": {
                "authentication": {
                    "POST /auth/login": "User authentication",
                    "POST /auth/refresh": "Token refresh",
                    "POST /auth/logout": "User logout"
                },
                "trips": {
                    "GET /trips": "List user trips",
                    "POST /trips": "Create new trip",
                    "GET /trips/{id}": "Get trip details",
                    "PUT /trips/{id}": "Update trip",
                    "DELETE /trips/{id}": "Cancel trip"
                },
                "bookings": {
                    "GET /bookings": "List bookings",
                    "POST /bookings": "Create booking",
                    "GET /bookings/{id}": "Get booking details",
                    "PUT /bookings/{id}/status": "Update booking status"
                },
                "ai": {
                    "POST /ai/plan-trip": "AI trip planning",
                    "POST /ai/optimize-itinerary": "Itinerary optimization",
                    "GET /ai/recommendations": "Get AI recommendations"
                },
                "approvals": {
                    "GET /approvals": "List pending approvals",
                    "POST /approvals/{id}/approve": "Approve request",
                    "POST /approvals/{id}/reject": "Reject request"
                },
                "notifications": {
                    "GET /notifications": "List notifications",
                    "PUT /notifications/{id}/read": "Mark as read",
                    "POST /notifications/preferences": "Update preferences"
                }
            },
            "error_handling": {
                "400": "Bad Request - Invalid input",
                "401": "Unauthorized - Authentication required",
                "403": "Forbidden - Insufficient permissions",
                "404": "Not Found - Resource not found",
                "429": "Too Many Requests - Rate limit exceeded",
                "500": "Internal Server Error - System error"
            }
        }
    
    def _define_database_schema(self) -> Dict[str, Any]:
        """
        Define database schema.
        """
        return {
            "database_type": "PostgreSQL 15",
            "extensions": ["pgvector", "uuid-ossp", "pg_trgm"],
            "tables": {
                "users": {
                    "description": "User accounts and profiles",
                    "columns": ["id (UUID)", "email", "name", "role", "department", "budget_limits (JSONB)", "preferences (JSONB)", "created_at", "updated_at"]
                },
                "trips": {
                    "description": "Trip records and itineraries",
                    "columns": ["id (UUID)", "user_id", "title", "destination", "start_date", "end_date", "budget", "status", "itinerary (JSONB)", "created_at", "updated_at"]
                },
                "bookings": {
                    "description": "Individual booking records",
                    "columns": ["id (UUID)", "trip_id", "user_id", "type", "vendor", "amount", "status", "details (JSONB)", "confirmation_number", "created_at", "updated_at"]
                },
                "approval_requests": {
                    "description": "Budget approval requests",
                    "columns": ["id (UUID)", "user_id", "approver_id", "amount", "reason", "status", "details (JSONB)", "approved_at", "created_at"]
                },
                "workflows": {
                    "description": "HITL workflow instances",
                    "columns": ["id (UUID)", "workflow_type", "user_id", "current_step", "status", "data (JSONB)", "created_at", "updated_at"]
                },
                "notifications": {
                    "description": "User notifications",
                    "columns": ["id (UUID)", "user_id", "type", "title", "message", "data (JSONB)", "read_at", "created_at"]
                },
                "audit_logs": {
                    "description": "System audit trail",
                    "columns": ["id (UUID)", "user_id", "action", "resource_type", "resource_id", "details (JSONB)", "ip_address", "user_agent", "created_at"]
                }
            },
            "indexes": {
                "performance_indexes": ["users_email_idx", "trips_user_id_idx", "bookings_trip_id_idx", "notifications_user_id_idx"],
                "search_indexes": ["trips_destination_gin_idx", "bookings_vendor_gin_idx"],
                "vector_indexes": ["embeddings_vector_idx"]
            },
            "constraints": {
                "foreign_keys": ["trips.user_id -> users.id", "bookings.trip_id -> trips.id", "approval_requests.user_id -> users.id"],
                "check_constraints": ["budget > 0", "start_date < end_date", "amount > 0"]
            }
        }
    
    def _define_ai_agent_architecture(self) -> Dict[str, Any]:
        """
        Define AI agent architecture.
        """
        return {
            "framework": "AutoGen + Semantic Kernel + LangChain",
            "llm_provider": "OpenAI GPT-4 / Azure OpenAI",
            "agents": {
                "trip_planner_agent": {
                    "role": "Main coordinator for trip planning",
                    "capabilities": ["Requirement analysis", "Itinerary coordination", "User communication"],
                    "tools": ["Calendar integration", "User preference analysis", "Communication templates"]
                },
                "research_agent": {
                    "role": "Destination and travel research",
                    "capabilities": ["Destination research", "Weather analysis", "Local information gathering"],
                    "tools": ["Web search", "Weather APIs", "Travel guides", "Local event databases"]
                },
                "budget_agent": {
                    "role": "Budget analysis and optimization",
                    "capabilities": ["Cost analysis", "Budget optimization", "Price comparison"],
                    "tools": ["Price comparison engines", "Historical pricing data", "Budget calculators"]
                },
                "booking_agent": {
                    "role": "Flight and accommodation booking",
                    "capabilities": ["Flight search", "Hotel search", "Booking optimization"],
                    "tools": ["Amadeus API", "Hotel booking APIs", "Flight comparison tools"]
                },
                "optimization_agent": {
                    "role": "Itinerary optimization and scheduling",
                    "capabilities": ["Route optimization", "Schedule optimization", "Conflict resolution"],
                    "tools": ["Routing algorithms", "Schedule optimizers", "Constraint solvers"]
                },
                "compliance_agent": {
                    "role": "Policy and compliance checking",
                    "capabilities": ["Policy validation", "Compliance checking", "Risk assessment"],
                    "tools": ["Policy databases", "Compliance rules", "Risk assessment models"]
                }
            },
            "communication_patterns": {
                "orchestration": "Trip Planner Agent coordinates all other agents",
                "collaboration": "Agents share information through shared context",
                "conflict_resolution": "Trip Planner Agent mediates conflicts between agents",
                "feedback_loops": "Continuous refinement based on user feedback"
            },
            "memory_management": {
                "short_term_memory": "Conversation context and current session data",
                "long_term_memory": "User preferences and historical trip data",
                "shared_memory": "Agent collaboration workspace",
                "vector_storage": "ChromaDB for semantic search and retrieval"
            },
            "learning_capabilities": {
                "user_preference_learning": "Adapt to user preferences over time",
                "performance_optimization": "Improve recommendations based on feedback",
                "pattern_recognition": "Identify travel patterns and preferences",
                "continuous_improvement": "Regular model updates and fine-tuning"
            }
        }
    
    def _define_workflow_definitions(self) -> Dict[str, Any]:
        """
        Define workflow definitions.
        """
        return {
            "trip_planning_workflow": {
                "name": "Trip Planning Workflow",
                "description": "Complete trip planning from request to booking",
                "steps": [
                    {
                        "step": "requirement_gathering",
                        "description": "Collect user requirements and preferences",
                        "inputs": ["destination", "dates", "budget", "purpose", "preferences"],
                        "outputs": ["structured_requirements"]
                    },
                    {
                        "step": "ai_planning",
                        "description": "AI agents generate trip recommendations",
                        "inputs": ["structured_requirements"],
                        "outputs": ["trip_options", "itinerary_recommendations"]
                    },
                    {
                        "step": "budget_validation",
                        "description": "Validate against budget limits and policies",
                        "inputs": ["trip_options", "user_budget_limits"],
                        "outputs": ["budget_validation_result"]
                    },
                    {
                        "step": "approval_process",
                        "description": "Handle approval workflow if required",
                        "inputs": ["budget_validation_result"],
                        "outputs": ["approval_decision"]
                    },
                    {
                        "step": "booking_execution",
                        "description": "Execute approved bookings",
                        "inputs": ["approval_decision", "selected_options"],
                        "outputs": ["booking_confirmations"]
                    },
                    {
                        "step": "confirmation_notification",
                        "description": "Send confirmation and trip details",
                        "inputs": ["booking_confirmations"],
                        "outputs": ["notification_sent"]
                    }
                ]
            },
            "approval_workflow": {
                "name": "Budget Approval Workflow",
                "description": "Human-in-the-loop approval process",
                "steps": [
                    {
                        "step": "approval_request_creation",
                        "description": "Create approval request with details",
                        "inputs": ["booking_details", "budget_violation"],
                        "outputs": ["approval_request"]
                    },
                    {
                        "step": "approver_assignment",
                        "description": "Assign to appropriate approver based on rules",
                        "inputs": ["approval_request", "approval_rules"],
                        "outputs": ["assigned_approver"]
                    },
                    {
                        "step": "notification_to_approver",
                        "description": "Notify approver of pending request",
                        "inputs": ["assigned_approver", "approval_request"],
                        "outputs": ["notification_sent"]
                    },
                    {
                        "step": "approval_decision",
                        "description": "Approver makes decision",
                        "inputs": ["approval_request"],
                        "outputs": ["approval_decision", "comments"]
                    },
                    {
                        "step": "decision_notification",
                        "description": "Notify requester of decision",
                        "inputs": ["approval_decision"],
                        "outputs": ["notification_sent"]
                    },
                    {
                        "step": "escalation_handling",
                        "description": "Handle escalation if needed",
                        "inputs": ["approval_decision", "escalation_rules"],
                        "outputs": ["escalation_action"]
                    }
                ]
            },
            "safety_control_workflow": {
                "name": "Safety Control Workflow",
                "description": "Automated safety and compliance checking",
                "steps": [
                    {
                        "step": "risk_assessment",
                        "description": "Assess booking risk level",
                        "inputs": ["booking_details", "user_profile", "historical_data"],
                        "outputs": ["risk_score", "risk_factors"]
                    },
                    {
                        "step": "compliance_check",
                        "description": "Check against compliance rules",
                        "inputs": ["booking_details", "compliance_rules"],
                        "outputs": ["compliance_status", "violations"]
                    },
                    {
                        "step": "policy_validation",
                        "description": "Validate against company policies",
                        "inputs": ["booking_details", "company_policies"],
                        "outputs": ["policy_validation_result"]
                    },
                    {
                        "step": "action_determination",
                        "description": "Determine required action based on checks",
                        "inputs": ["risk_score", "compliance_status", "policy_validation_result"],
                        "outputs": ["required_action"]
                    },
                    {
                        "step": "action_execution",
                        "description": "Execute determined action",
                        "inputs": ["required_action"],
                        "outputs": ["action_result"]
                    }
                ]
            }
        }
    
    def generate_mermaid_diagram(self) -> str:
        """
        Generate Mermaid diagram for system architecture.
        """
        mermaid_code = """
        graph TB
            %% User Interfaces
            WEB["🌐 Next.js Web App<br/>Admin Console & Planning"]
            MOBILE["📱 React Native App<br/>Mobile Trip Management"]
            
            %% API Gateway
            API["🚪 FastAPI Backend<br/>Main API Gateway"]
            
            %% Core Services
            AI["🤖 AI Agent Service<br/>Multi-Agent Planning"]
            BUDGET["💰 Budget Enforcement<br/>Spending Control"]
            GUARD["🛡️ Guardrails Service<br/>Risk Assessment"]
            HITL["👥 HITL Service<br/>Approval Workflows"]
            SAFETY["⚠️ Safety Controls<br/>Compliance Checking"]
            NOTIFY["📢 Notification Service<br/>Multi-Channel Alerts"]
            
            %% Databases
            POSTGRES[("🗄️ PostgreSQL<br/>Primary Database")]
            CHROMA[("🔍 ChromaDB<br/>Vector Database")]
            REDIS[("⚡ Redis<br/>Cache & Sessions")]
            
            %% External Services
            AMADEUS["✈️ Amadeus API<br/>Flight & Hotel Data"]
            AVIATION["🛫 AviationStack<br/>Flight Tracking"]
            WEATHER["🌤️ OpenWeather<br/>Weather Data"]
            ROUTES["🗺️ OpenRouteService<br/>Routing & Geocoding"]
            STRIPE["💳 Stripe<br/>Payment Processing"]
            FIREBASE["🔔 Firebase<br/>Push Notifications"]
            
            %% User Connections
            WEB --> API
            MOBILE --> API
            
            %% API to Services
            API --> AI
            API --> BUDGET
            API --> GUARD
            API --> HITL
            API --> SAFETY
            API --> NOTIFY
            
            %% Service Interconnections
            BUDGET --> GUARD
            BUDGET --> HITL
            GUARD --> SAFETY
            GUARD --> NOTIFY
            HITL --> NOTIFY
            AI --> CHROMA
            
            %% Database Connections
            API --> POSTGRES
            API --> REDIS
            BUDGET --> POSTGRES
            GUARD --> POSTGRES
            HITL --> POSTGRES
            SAFETY --> POSTGRES
            NOTIFY --> POSTGRES
            
            %% External API Connections
            AI --> AMADEUS
            AI --> AVIATION
            AI --> WEATHER
            AI --> ROUTES
            API --> STRIPE
            NOTIFY --> FIREBASE
            
            %% Styling
            classDef userInterface fill:#e1f5fe,stroke:#01579b,stroke-width:2px
            classDef coreService fill:#f3e5f5,stroke:#4a148c,stroke-width:2px
            classDef database fill:#e8f5e8,stroke:#1b5e20,stroke-width:2px
            classDef external fill:#fff3e0,stroke:#e65100,stroke-width:2px
            
            class WEB,MOBILE userInterface
            class API,AI,BUDGET,GUARD,HITL,SAFETY,NOTIFY coreService
            class POSTGRES,CHROMA,REDIS database
            class AMADEUS,AVIATION,WEATHER,ROUTES,STRIPE,FIREBASE external
        """
        return mermaid_code
    
    def generate_sequence_diagram(self, workflow_name: str) -> str:
        """
        Generate sequence diagram for specific workflow.
        """
        if workflow_name == "trip_planning":
            return """
            sequenceDiagram
                participant User
                participant WebApp
                participant API
                participant AI
                participant Budget
                participant External
                participant DB
                
                User->>WebApp: Submit trip request
                WebApp->>API: POST /trips
                API->>Budget: Check budget limits
                Budget-->>API: Budget validation
                API->>AI: Generate itinerary
                AI->>External: Query flights/hotels
                External-->>AI: Travel options
                AI->>DB: Store embeddings
                AI-->>API: Optimized itinerary
                API->>DB: Save trip data
                API-->>WebApp: Trip recommendations
                WebApp-->>User: Display options
                User->>WebApp: Approve booking
                WebApp->>API: Confirm booking
                API->>External: Process payment
                External-->>API: Payment confirmation
                API-->>WebApp: Booking confirmed
                WebApp-->>User: Confirmation details
            """
        elif workflow_name == "approval":
            return """
            sequenceDiagram
                participant User
                participant API
                participant Budget
                participant HITL
                participant Approver
                participant Notify
                
                User->>API: Submit high-value booking
                API->>Budget: Evaluate request
                Budget-->>API: Requires approval
                API->>HITL: Create workflow
                HITL->>Notify: Send approval request
                Notify->>Approver: Email/Push notification
                Approver->>API: Review request
                Approver->>API: Approve/Reject
                API->>HITL: Update workflow
                HITL->>Notify: Send decision
                Notify->>User: Approval notification
                alt Approved
                    API->>API: Process booking
                else Rejected
                    API->>API: Cancel request
                end
            """
        else:
            return "Workflow not found"
    
    def export_architecture_documentation(self, output_dir: str = None) -> Dict[str, str]:
        """
        Export complete architecture documentation.
        """
        if output_dir is None:
            output_dir = str(self.project_root / "docs" / "architecture")
        
        os.makedirs(output_dir, exist_ok=True)
        
        files_created = {}
        
        # Main architecture document
        architecture_doc = self._generate_architecture_document()
        arch_file = os.path.join(output_dir, "system_architecture.md")
        with open(arch_file, 'w', encoding='utf-8') as f:
            f.write(architecture_doc)
        files_created["architecture_document"] = arch_file
        
        # Component documentation
        component_doc = self._generate_component_documentation()
        comp_file = os.path.join(output_dir, "components.md")
        with open(comp_file, 'w', encoding='utf-8') as f:
            f.write(component_doc)
        files_created["component_document"] = comp_file
        
        # API documentation
        api_doc = self._generate_api_documentation()
        api_file = os.path.join(output_dir, "api_specification.md")
        with open(api_file, 'w', encoding='utf-8') as f:
            f.write(api_doc)
        files_created["api_document"] = api_file
        
        # Database schema documentation
        db_doc = self._generate_database_documentation()
        db_file = os.path.join(output_dir, "database_schema.md")
        with open(db_file, 'w', encoding='utf-8') as f:
            f.write(db_doc)
        files_created["database_document"] = db_file
        
        # Workflow documentation
        workflow_doc = self._generate_workflow_documentation()
        workflow_file = os.path.join(output_dir, "workflows.md")
        with open(workflow_file, 'w', encoding='utf-8') as f:
            f.write(workflow_doc)
        files_created["workflow_document"] = workflow_file
        
        # Mermaid diagrams
        mermaid_diagram = self.generate_mermaid_diagram()
        mermaid_file = os.path.join(output_dir, "architecture_diagram.mmd")
        with open(mermaid_file, 'w', encoding='utf-8') as f:
            f.write(mermaid_diagram)
        files_created["mermaid_diagram"] = mermaid_file
        
        # Sequence diagrams
        trip_seq = self.generate_sequence_diagram("trip_planning")
        trip_seq_file = os.path.join(output_dir, "trip_planning_sequence.mmd")
        with open(trip_seq_file, 'w', encoding='utf-8') as f:
            f.write(trip_seq)
        files_created["trip_sequence"] = trip_seq_file
        
        approval_seq = self.generate_sequence_diagram("approval")
        approval_seq_file = os.path.join(output_dir, "approval_sequence.mmd")
        with open(approval_seq_file, 'w', encoding='utf-8') as f:
            f.write(approval_seq)
        files_created["approval_sequence"] = approval_seq_file
        
        # JSON export
        json_export = asdict(self.architecture)
        # Convert datetime to string for JSON serialization
        json_export['generated_at'] = json_export['generated_at'].isoformat()
        json_file = os.path.join(output_dir, "architecture.json")
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(json_export, f, indent=2)
        files_created["json_export"] = json_file
        
        return files_created
    
    def _generate_architecture_document(self) -> str:
        """
        Generate main architecture documentation.
        """
        doc = f"""
# {self.architecture.name} - System Architecture

**Version:** {self.architecture.version}  
**Generated:** {self.architecture.generated_at.strftime('%Y-%m-%d %H:%M:%S UTC')}

## Overview

{self.architecture.description}

## System Components

The system consists of {len(self.architecture.components)} main components:

"""
        
        # Group components by type
        component_types = {}
        for component in self.architecture.components:
            if component.type not in component_types:
                component_types[component.type] = []
            component_types[component.type].append(component)
        
        for comp_type, components in component_types.items():
            doc += f"\n### {comp_type.title()} Components\n\n"
            for component in components:
                doc += f"- **{component.name}**: {component.description}\n"
        
        doc += "\n## Data Flow Architecture\n\n"
        for flow in self.architecture.data_flows:
            doc += f"### {flow['name']}\n\n"
            doc += f"{flow['description']}\n\n"
            doc += "**Steps:**\n"
            for i, step in enumerate(flow['steps'], 1):
                doc += f"{i}. {step}\n"
            doc += "\n"
        
        doc += "\n## Security Architecture\n\n"
        for layer in self.architecture.security_layers:
            doc += f"### {layer['layer']}\n\n"
            doc += f"{layer['description']}\n\n"
            doc += "**Components:**\n"
            for component in layer['components']:
                doc += f"- {component}\n"
            doc += "\n"
        
        return doc
    
    def _generate_component_documentation(self) -> str:
        """
        Generate detailed component documentation.
        """
        doc = "# System Components\n\n"
        
        for component in self.architecture.components:
            doc += f"## {component.name}\n\n"
            doc += f"**Type:** {component.type}\n"
            doc += f"**Description:** {component.description}\n\n"
            
            if component.technologies:
                doc += "**Technologies:**\n"
                for tech in component.technologies:
                    doc += f"- {tech}\n"
                doc += "\n"
            
            if component.dependencies:
                doc += "**Dependencies:**\n"
                for dep in component.dependencies:
                    doc += f"- {dep}\n"
                doc += "\n"
            
            if component.endpoints:
                doc += "**Endpoints:**\n"
                for endpoint in component.endpoints:
                    doc += f"- {endpoint}\n"
                doc += "\n"
            
            if component.security_features:
                doc += "**Security Features:**\n"
                for feature in component.security_features:
                    doc += f"- {feature}\n"
                doc += "\n"
            
            doc += "---\n\n"
        
        return doc
    
    def _generate_api_documentation(self) -> str:
        """
        Generate API documentation.
        """
        api_spec = self.architecture.api_specifications
        
        doc = f"""
# API Specification

**Version:** {api_spec['api_version']}  
**Base URL:** {api_spec['base_url']}  
**Authentication:** {api_spec['authentication']}  
**Content Type:** {api_spec['content_type']}  
**Rate Limiting:** {api_spec['rate_limiting']}

## Endpoints

"""
        
        for category, endpoints in api_spec['endpoints'].items():
            doc += f"### {category.title()}\n\n"
            for endpoint, description in endpoints.items():
                doc += f"- `{endpoint}`: {description}\n"
            doc += "\n"
        
        doc += "## Error Codes\n\n"
        for code, description in api_spec['error_handling'].items():
            doc += f"- **{code}**: {description}\n"
        
        return doc
    
    def _generate_database_documentation(self) -> str:
        """
        Generate database schema documentation.
        """
        db_schema = self.architecture.database_schema
        
        doc = f"""
# Database Schema

**Database Type:** {db_schema['database_type']}  
**Extensions:** {', '.join(db_schema['extensions'])}

## Tables

"""
        
        for table_name, table_info in db_schema['tables'].items():
            doc += f"### {table_name}\n\n"
            doc += f"{table_info['description']}\n\n"
            doc += "**Columns:**\n"
            for column in table_info['columns']:
                doc += f"- {column}\n"
            doc += "\n"
        
        doc += "## Indexes\n\n"
        for index_type, indexes in db_schema['indexes'].items():
            doc += f"### {index_type.replace('_', ' ').title()}\n\n"
            for index in indexes:
                doc += f"- {index}\n"
            doc += "\n"
        
        return doc
    
    def _generate_workflow_documentation(self) -> str:
        """
        Generate workflow documentation.
        """
        workflows = self.architecture.workflow_definitions
        
        doc = "# Workflow Definitions\n\n"
        
        for workflow_key, workflow in workflows.items():
            doc += f"## {workflow['name']}\n\n"
            doc += f"{workflow['description']}\n\n"
            
            doc += "### Steps\n\n"
            for step in workflow['steps']:
                doc += f"#### {step['step'].replace('_', ' ').title()}\n\n"
                doc += f"{step['description']}\n\n"
                
                if 'inputs' in step:
                    doc += "**Inputs:**\n"
                    for inp in step['inputs']:
                        doc += f"- {inp}\n"
                    doc += "\n"
                
                if 'outputs' in step:
                    doc += "**Outputs:**\n"
                    for out in step['outputs']:
                        doc += f"- {out}\n"
                    doc += "\n"
            
            doc += "---\n\n"
        
        return doc
    
    def get_architecture_summary(self) -> Dict[str, Any]:
        """
        Get architecture summary for API responses.
        """
        return {
            "name": self.architecture.name,
            "version": self.architecture.version,
            "description": self.architecture.description,
            "component_count": len(self.architecture.components),
            "component_types": list(set(comp.type for comp in self.architecture.components)),
            "data_flows": len(self.architecture.data_flows),
            "security_layers": len(self.architecture.security_layers),
            "generated_at": self.architecture.generated_at.isoformat()
        }