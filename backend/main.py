"""
AI Mentor Buddy - Main FastAPI Application

This is the main entry point for the AI Buddy CTA integration API.
Designed to be embedded as a conversational assistant within mentor-mentee platforms.
"""

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import uvicorn
import logging
from datetime import datetime

# Import configuration and database
from core.config import settings
from core.database import init_db
from core.logging import setup_logging
from core.exceptions import setup_exception_handlers

# Import API routers
from api.v1.auth import router as auth_router
from api.v1.chat import router as chat_router
from api.v1.documents import router as documents_router
from api.v1.users import router as users_router
from api.v1.admin import router as admin_router
from api.v1.feedback import router as feedback_router

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    logger.info("Starting AI Mentor Buddy API...")
    
    # Initialize database
    await init_db()
    
    logger.info("AI Mentor Buddy API started successfully")
    
    yield
    
    logger.info("Shutting down AI Mentor Buddy API...")

# Create FastAPI app
app = FastAPI(
    title="AI Mentor Buddy API",
    description="Intelligent chatbot assistant for mentor-mentee platforms",
    version="1.0.0",
    docs_url="/docs" if settings.ENVIRONMENT == "development" else None,
    redoc_url="/redoc" if settings.ENVIRONMENT == "development" else None,
    lifespan=lifespan
)

# Security middleware
app.add_middleware(
    TrustedHostMiddleware, 
    allowed_hosts=settings.ALLOWED_HOSTS
)

# CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup exception handlers
setup_exception_handlers(app)

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint for load balancers and monitoring"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0",
        "environment": settings.ENVIRONMENT
    }

# Root endpoint with API information
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "AI Mentor Buddy API",
        "version": "1.0.0",
        "docs_url": "/docs" if settings.ENVIRONMENT == "development" else "Contact admin for documentation",
        "description": "Intelligent chatbot assistant for mentor-mentee platforms"
    }

# API Routes
API_PREFIX = "/api/v1"

app.include_router(
    auth_router,
    prefix=f"{API_PREFIX}/auth",
    tags=["Authentication"]
)

app.include_router(
    chat_router,
    prefix=f"{API_PREFIX}/chat",
    tags=["Chat & Conversations"]
)

app.include_router(
    documents_router,
    prefix=f"{API_PREFIX}/documents",
    tags=["Document Management"]
)

app.include_router(
    users_router,
    prefix=f"{API_PREFIX}/users",
    tags=["User Management"]
)

app.include_router(
    admin_router,
    prefix=f"{API_PREFIX}/admin",
    tags=["Admin Panel"]
)

app.include_router(
    feedback_router,
    prefix=f"{API_PREFIX}/feedback",
    tags=["Feedback & Analytics"]
)

# Middleware for request logging and monitoring
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all HTTP requests for monitoring"""
    start_time = datetime.utcnow()
    
    # Process the request
    response = await call_next(request)
    
    # Calculate processing time
    process_time = (datetime.utcnow() - start_time).total_seconds()
    
    # Log request details
    logger.info(
        f"{request.method} {request.url.path} - "
        f"Status: {response.status_code} - "
        f"Time: {process_time:.3f}s"
    )
    
    # Add custom headers
    response.headers["X-Process-Time"] = str(process_time)
    response.headers["X-API-Version"] = "1.0.0"
    
    return response

# Rate limiting middleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CTA-specific endpoints for platform integration
@app.get(f"{API_PREFIX}/cta/widget-config")
async def get_widget_config(request: Request):
    """Get configuration for the AI buddy CTA widget"""
    # This endpoint provides configuration for the CTA widget
    # to be embedded in the mentor-mentee platform
    return {
        "widget_id": "ai-mentor-buddy",
        "title": "AI Mentor Assistant",
        "subtitle": "Get instant help with mentoring questions",
        "theme": {
            "primary_color": "#2563eb",
            "secondary_color": "#64748b",
            "border_radius": "8px",
            "font_family": "Inter, system-ui, sans-serif"
        },
        "position": {
            "bottom": "20px",
            "right": "20px",
            "width": "60px",
            "height": "60px",
            "expanded_width": "400px",
            "expanded_height": "600px"
        },
        "features": {
            "mentor_recommendations": True,
            "document_search": True,
            "goal_tracking": True,
            "quick_responses": True
        }
    }

@app.post(f"{API_PREFIX}/cta/initialize-session")
@limiter.limit("10/minute")
async def initialize_cta_session(request: Request):
    """Initialize a new CTA session for a user"""
    # This endpoint is called when a user first interacts with the CTA
    # It sets up the conversation context based on the user's platform data
    return {
        "session_id": "temp-session-id",  # Will be replaced with actual implementation
        "welcome_message": "Hi! I'm your AI mentor assistant. How can I help you today?",
        "quick_actions": [
            {"id": "find_mentor", "label": "Find a mentor"},
            {"id": "career_advice", "label": "Career guidance"},
            {"id": "goal_setting", "label": "Set goals"},
            {"id": "hr_policies", "label": "HR policies"}
        ]
    }

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
        log_level="info"
    )
