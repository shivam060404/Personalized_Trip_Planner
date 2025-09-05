import os
import logging
from contextlib import asynccontextmanager
from typing import Dict, Any

from fastapi import FastAPI, HTTPException, Depends, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer
import uvicorn

# Import database and services
from database import (
    setup_database, 
    test_database_connection, 
    close_database_connections,
    get_async_db_session_dependency
)
from database.vector_db import (
    initialize_vector_db, 
    close_vector_db, 
    vector_db_health_check
)
from agents.orchestrator import AgentOrchestrator
from services import (
    AmadeusService,
    OpenWeatherService,
    AviationStackService,
    GetYourGuideService,
    OpenRouteService,
    StripeService,
    TwilioService,
    NotificationService,
    BookingService
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Security
security = HTTPBearer(auto_error=False)

# Global services
services = {}
orchestrator = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    global services, orchestrator
    
    # Startup
    logger.info("Starting Trip Planner Agent API...")
    
    try:
        # Initialize database
        logger.info("Setting up database...")
        await setup_database()
        
        # Initialize database tables
        logger.info("Creating database tables...")
        from database.connection import init_db
        await init_db()
        
        # Test database connection
        db_healthy = await test_database_connection()
        if not db_healthy:
            logger.warning("Database connection test failed, continuing with limited functionality")
        
        # Initialize vector database
        # logger.info("Initializing vector database...")
        # await initialize_vector_db()
        
        # Initialize services
        logger.info("Initializing external services...")
        services.update({
            "amadeus": AmadeusService(),
            "openweather": OpenWeatherService(),
            "aviationstack": AviationStackService(),
            "getyourguide": GetYourGuideService(),
            "openroute": OpenRouteService(),
            "stripe": StripeService(),
            "twilio": TwilioService(),
            "notification": NotificationService(),
            "booking": BookingService()
        })
        
        # Initialize agent orchestrator
        logger.info("Initializing agent orchestrator...")
        orchestrator = AgentOrchestrator()
        await orchestrator.initialize()
        
        logger.info("Trip Planner Agent API started successfully")
        
        yield
        
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        raise
    
    # Shutdown
    logger.info("Shutting down Trip Planner Agent API...")
    
    try:
        # Close agent orchestrator
        if orchestrator:
            await orchestrator.shutdown()
        
        # Close vector database
        await close_vector_db()
        
        # Close database connections
        await close_database_connections()
        
        logger.info("Trip Planner Agent API shut down successfully")
        
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")

# Create FastAPI app
app = FastAPI(
    title="Trip Planner Agent API",
    description="AI-powered trip planning system with multi-agent architecture",
    version="1.0.0",
    docs_url="/docs" if os.getenv("ENVIRONMENT") != "production" else None,
    redoc_url="/redoc" if os.getenv("ENVIRONMENT") != "production" else None,
    lifespan=lifespan
)

# Security middleware
if os.getenv("ENVIRONMENT") == "production":
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["*.yourdomain.com", "localhost"]
    )

# CORS middleware
allowed_origins = [
    "http://localhost:3000",  # Next.js dev server
    "http://localhost:3001",  # Alternative frontend port
    "http://127.0.0.1:3000",
]

if os.getenv("ENVIRONMENT") == "production":
    allowed_origins = [
        "https://yourdomain.com",
        "https://www.yourdomain.com"
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "message": exc.detail,
                "type": "http_error",
                "code": exc.status_code
            }
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "message": "Internal server error",
                "type": "internal_error",
                "code": 500
            }
        }
    )

# Dependency to get services
def get_services() -> Dict[str, Any]:
    return services

async def get_db_session():
    """Dependency to get database session"""
    async with get_async_db_session() as session:
        yield session

# async def get_orchestrator():
#     """Dependency to get orchestrator instance"""
#     global orchestrator
#     if orchestrator is None:
#         orchestrator = AgentOrchestrator()
#         await orchestrator.initialize()
#     return orchestrator

# Dependency to get orchestrator
def get_orchestrator() -> AgentOrchestrator:
    if orchestrator is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Agent orchestrator not available"
        )
    return orchestrator

# Basic routes
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Trip Planner Agent API is running",
        "version": "1.0.0",
        "docs": "/docs" if os.getenv("ENVIRONMENT") != "production" else None
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check database
        db_healthy = await test_database_connection()
        
        # Check vector database
        vector_db_status = await vector_db_health_check()
        
        # Check services
        service_status = {}
        for name, service in services.items():
            if hasattr(service, 'health_check'):
                try:
                    service_status[name] = await service.health_check()
                except Exception as e:
                    service_status[name] = {"status": "error", "message": str(e)}
            else:
                service_status[name] = {"status": "unknown"}
        
        overall_status = "healthy" if db_healthy and vector_db_status.get("status") == "healthy" else "degraded"
        
        return {
            "status": overall_status,
            "service": "trip-planner-api",
            "version": "1.0.0",
            "components": {
                "database": "healthy" if db_healthy else "unhealthy",
                "vector_database": vector_db_status.get("status", "unknown"),
                "services": service_status
            }
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "error",
            "service": "trip-planner-api",
            "message": str(e)
        }

@app.get("/api/v1/status")
async def api_status():
    """API status endpoint with detailed information"""
    return {
        "api_version": "1.0.0",
        "environment": os.getenv("ENVIRONMENT", "development"),
        "features": {
            "multi_agent_planning": True,
            "real_time_monitoring": True,
            "payment_processing": True,
            "notifications": True,
            "vector_search": True
        },
        "agents": {
            "personalization": "active",
            "planner": "active",
            "feasibility": "active",
            "booking": "active",
            "monitor": "active",
            "audit": "active"
        }
    }

# Trip planning routes
@app.post("/plan-trip")
async def plan_trip(
    request: Dict[str, Any],
    orchestrator: AgentOrchestrator = Depends(get_orchestrator),
    db_session = Depends(get_db_session)
):
    """Plan a new trip using AI agents"""
    try:
        # Validate request
        destination = request.get("destination")
        if not destination:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="destination is required"
            )
        
        # Use orchestrator to plan the trip
        result = await orchestrator.plan_trip(request)
        
        return {
            "success": True,
            "data": result
        }
        
    except Exception as e:
        logger.error(f"Trip planning failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Trip planning failed: {str(e)}"
        )

@app.get("/api/v1/trips/{trip_id}")
async def get_trip(
    trip_id: str,
    db_session = Depends(get_async_db_session_dependency)
):
    """Get trip details"""
    try:
        # Implementation would fetch trip from database
        # This is a placeholder
        return {
            "success": True,
            "data": {
                "trip_id": trip_id,
                "status": "planning",
                "message": "Trip details endpoint - implementation pending"
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get trip {trip_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get trip: {str(e)}"
        )

# Booking routes
@app.post("/api/v1/bookings")
async def create_booking(
    request: Dict[str, Any],
    booking_service: BookingService = Depends(lambda: services.get("booking")),
    db_session = Depends(get_async_db_session_dependency)
):
    """Create a new booking"""
    try:
        # Implementation would use booking service
        return {
            "success": True,
            "data": {
                "message": "Booking creation endpoint - implementation pending"
            }
        }
        
    except Exception as e:
        logger.error(f"Booking creation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Booking creation failed: {str(e)}"
        )

# Monitoring routes
@app.get("/api/v1/monitoring/{booking_id}")
async def get_monitoring_status(
    booking_id: str,
    db_session = Depends(get_async_db_session_dependency)
):
    """Get monitoring status for a booking"""
    try:
        # Implementation would check monitoring status
        return {
            "success": True,
            "data": {
                "booking_id": booking_id,
                "monitoring_active": True,
                "message": "Monitoring status endpoint - implementation pending"
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get monitoring status for {booking_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get monitoring status: {str(e)}"
        )

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=os.getenv("ENVIRONMENT") != "production",
        log_level="info"
    )