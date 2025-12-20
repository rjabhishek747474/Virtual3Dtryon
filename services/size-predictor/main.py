"""
Size Predictor Microservice
Provides ML-powered size recommendations based on user measurements and product size charts.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional
import logging

# Local imports
from predictor import SizePredictor
from avatar_generator import get_generator
from face_reconstructor import get_reconstructor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="MatchFashion Size Predictor",
    description="ML-powered size prediction service",
    version="1.0.0"
)

# CORS middleware - use environment-based origins in production
import os
CORS_ORIGINS = os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000").split(",")
DEBUG_MODE = os.getenv("DEBUG", "false").lower() == "true"
MAX_PHOTO_SIZE_MB = 10  # Max photo size in MB

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

# Initialize predictor
predictor = SizePredictor()


class Measurements(BaseModel):
    """User body measurements."""
    height_cm: Optional[int] = Field(None, ge=100, le=250)
    chest_cm: Optional[int] = Field(None, ge=60, le=200)
    shoulder_cm: Optional[int] = Field(None, ge=30, le=80)
    waist_cm: Optional[int] = Field(None, ge=50, le=200)
    hip_cm: Optional[int] = Field(None, ge=60, le=200)


class ProductSize(BaseModel):
    """Product size chart entry."""
    size_label: str
    chest_cm: Optional[int] = None
    shoulder_cm: Optional[int] = None
    waist_cm: Optional[int] = None
    hip_cm: Optional[int] = None
    length_cm: Optional[int] = None
    sleeve_cm: Optional[int] = None
    stretch_factor: float = 1.0


class PredictRequest(BaseModel):
    """Size prediction request."""
    measurements: Measurements
    product_sizes: list[ProductSize]


class PredictResponse(BaseModel):
    """Size prediction response."""
    recommended_size: str
    confidence: float
    explainers: list[str]
    model_version: str
    method: str


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    service: str
    version: str


class AvatarRequest(BaseModel):
    """Avatar generation request."""
    height_cm: int = Field(..., ge=100, le=250)
    chest_cm: int = Field(..., ge=60, le=200)
    waist_cm: int = Field(..., ge=50, le=200)
    hip_cm: int = Field(..., ge=60, le=200)
    gender: str = "neutral"
    photo_base64: Optional[str] = Field(None, description="Base64-encoded face/body photo for reconstruction")


class AvatarResponse(BaseModel):
    """Avatar generation response."""
    glb_base64: str
    format: str = "glb"
    vertex_count: int
    face_count: int
    method: str
    pifuhd_available: bool = False


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        service="size-predictor",
        version="1.0.0"
    )


@app.post("/predict", response_model=PredictResponse)
async def predict_size(request: PredictRequest):
    """
    Predict the best size for a user given their measurements and product size chart.
    
    Uses a hybrid approach:
    1. Rule-based heuristics for simple cases
    2. ML model for complex predictions (when available)
    """
    try:
        logger.info(f"Received prediction request: {request.measurements}")
        
        # Convert to dict for processing
        measurements = request.measurements.model_dump(exclude_none=True)
        product_sizes = [ps.model_dump() for ps in request.product_sizes]
        
        if not product_sizes:
            raise HTTPException(
                status_code=400,
                detail="At least one product size is required"
            )
        
        # Run prediction
        result = predictor.predict(measurements, product_sizes)
        
        return PredictResponse(
            recommended_size=result['recommended_size'],
            confidence=result['confidence'],
            explainers=result.get('explainers', []),
            model_version=result.get('model_version', 'v1.0-rules'),
            method=result.get('method', 'hybrid')
        )
        
    except HTTPException:
        raise  # Re-raise HTTP exceptions as-is
    except Exception as e:
        logger.error(f"Prediction failed: {e}")
        error_detail = str(e) if DEBUG_MODE else "Size prediction failed. Please try again."
        raise HTTPException(status_code=500, detail=error_detail)


@app.post("/generate-avatar", response_model=AvatarResponse)
async def generate_avatar(request: AvatarRequest):
    """
    Generate a 3D avatar mesh based on body measurements and optional photo.
    
    If photo_base64 is provided, attempts PIFuHD reconstruction.
    Otherwise falls back to parametric model based on measurements.
    
    Returns a GLB file encoded as base64 that can be loaded in Three.js.
    """
    try:
        # Log request without the photo data
        log_data = request.model_dump(exclude={'photo_base64'})
        log_data['has_photo'] = request.photo_base64 is not None
        logger.info(f"Generating avatar: {log_data}")
        
        reconstructor = get_reconstructor()
        pifuhd_available = reconstructor.is_available()
        result = None
        
        # Try PIFuHD reconstruction if photo provided
        if request.photo_base64 and pifuhd_available:
            logger.info("Attempting PIFuHD reconstruction from photo")
            result = reconstructor.reconstruct(
                photo_base64=request.photo_base64,
                height_cm=request.height_cm,
                chest_cm=request.chest_cm,
                waist_cm=request.waist_cm,
                hip_cm=request.hip_cm
            )
        
        # Fall back to parametric generation
        if result is None:
            generator = get_generator()
            result = generator.generate(
                height_cm=request.height_cm,
                chest_cm=request.chest_cm,
                waist_cm=request.waist_cm,
                hip_cm=request.hip_cm,
                gender=request.gender
            )
        
        return AvatarResponse(
            glb_base64=result['glb_base64'],
            format=result['format'],
            vertex_count=result['vertex_count'],
            face_count=result['face_count'],
            method=result['metadata']['method'],
            pifuhd_available=pifuhd_available
        )
        
    except HTTPException:
        raise  # Re-raise HTTP exceptions as-is
    except Exception as e:
        logger.error(f"Avatar generation failed: {e}")
        error_detail = str(e) if DEBUG_MODE else "Avatar generation failed. Please try again."
        raise HTTPException(status_code=500, detail=error_detail)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "MatchFashion Size Predictor",
        "version": "1.0.0",
        "endpoints": {
            "predict": "POST /predict",
            "generate_avatar": "POST /generate-avatar",
            "health": "GET /health"
        }
    }
