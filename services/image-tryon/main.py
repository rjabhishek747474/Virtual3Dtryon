"""
Image Try-On Microservice
Generates visual previews of users wearing products.
For MVP, returns mock/placeholder responses.
In production, integrates with Stability API or self-hosted Stable Diffusion.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional
import logging
import uuid
import time

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="MatchFashion Image Try-On",
    description="AI-powered virtual try-on image generation service",
    version="1.0.0"
)

# CORS middleware - use environment-based origins in production
import os
CORS_ORIGINS = os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000").split(",")
DEBUG_MODE = os.getenv("DEBUG", "false").lower() == "true"

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

# Mock image storage (in production, use S3/cloud storage)
MOCK_PREVIEW_BASE = "https://placehold.co/400x600/1a1a2e/eee?text="


class GenerateRequest(BaseModel):
    """Image generation request."""
    user_image_url: Optional[str] = Field(None, description="URL of user's photo")
    product_image_url: Optional[str] = Field(None, description="URL of product image")
    measurements: Optional[dict] = Field(default_factory=dict, description="User measurements")
    options: Optional[dict] = Field(default_factory=dict, description="Generation options")


class GenerateResponse(BaseModel):
    """Image generation response."""
    preview_url: str
    thumbnail_url: str
    generation_time_ms: int
    method: str
    job_id: str


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    service: str
    version: str
    mode: str


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        service="image-tryon",
        version="1.0.0",
        mode="mock"  # Change to "api" or "local" when integrating real services
    )


@app.post("/generate", response_model=GenerateResponse)
async def generate_preview(request: GenerateRequest):
    """
    Generate a try-on preview image.
    
    MVP Mode: Returns a placeholder image.
    Production Mode: Would call Stability API or local Stable Diffusion.
    """
    start_time = time.time()
    job_id = str(uuid.uuid4())
    
    try:
        logger.info(f"Generating preview for job {job_id}")
        
        # Simulate processing time
        time.sleep(0.5)
        
        # In MVP mode, return placeholder
        # The placeholder shows a generic try-on preview
        preview_text = "Try-On+Preview"
        
        if request.product_image_url:
            # In production, this would composite the product onto the user image
            preview_text = "Virtual+Try-On"
        
        preview_url = f"{MOCK_PREVIEW_BASE}{preview_text}"
        thumbnail_url = f"{MOCK_PREVIEW_BASE}{preview_text}&w=200&h=300"
        
        generation_time = int((time.time() - start_time) * 1000)
        
        logger.info(f"Preview generated for job {job_id} in {generation_time}ms")
        
        return GenerateResponse(
            preview_url=preview_url,
            thumbnail_url=thumbnail_url,
            generation_time_ms=generation_time,
            method="mock",
            job_id=job_id
        )
        
    except Exception as e:
        logger.error(f"Generation failed for job {job_id}: {e}")
        error_detail = str(e) if DEBUG_MODE else "Image generation failed. Please try again."
        raise HTTPException(status_code=500, detail=error_detail)


@app.post("/generate/async")
async def generate_preview_async(request: GenerateRequest):
    """
    Start async preview generation.
    Returns immediately with job ID, client polls for result.
    """
    job_id = str(uuid.uuid4())
    
    # In production, this would queue the job for background processing
    # For MVP, we return a mock response indicating the job is queued
    
    return {
        "job_id": job_id,
        "status": "queued",
        "estimated_wait_seconds": 5,
        "poll_url": f"/generate/status/{job_id}"
    }


@app.get("/generate/status/{job_id}")
async def get_generation_status(job_id: str):
    """
    Get status of async generation job.
    """
    # In production, this would check job status from queue/database
    # For MVP, we always return completed with mock image
    
    return {
        "job_id": job_id,
        "status": "done",
        "preview_url": f"{MOCK_PREVIEW_BASE}Virtual+Try-On",
        "thumbnail_url": f"{MOCK_PREVIEW_BASE}Virtual+Try-On&w=200&h=300"
    }


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "MatchFashion Image Try-On",
        "version": "1.0.0",
        "mode": "mock",
        "endpoints": {
            "generate": "POST /generate",
            "generate_async": "POST /generate/async",
            "status": "GET /generate/status/{job_id}",
            "health": "GET /health"
        },
        "note": "Running in mock mode. Preview images are placeholders."
    }
