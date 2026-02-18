"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import ai, conversations, insights, tasks
from app.core.database import create_db_and_tables


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup/shutdown events."""
    # Startup: Create database tables
    create_db_and_tables()
    yield
    # Shutdown: Nothing to clean up


app = FastAPI(
    title="Todo API",
    description="Fullstack Todo Application API with JWT authentication",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS configuration for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
# Tasks API - user identity comes from JWT token, not URL
app.include_router(tasks.router, prefix="/api/v1")
# AI Actions API - natural language task management
app.include_router(ai.router, prefix="/api/v1")
# Conversations API - persistent AI conversation memory
app.include_router(conversations.router, prefix="/api/v1")
# Insights API - productivity analytics and AI insights
app.include_router(insights.router, prefix="/api/v1")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}
