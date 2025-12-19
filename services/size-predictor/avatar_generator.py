"""
SMPL-X Avatar Generator
Generates realistic 3D human body models using SMPL-X.
Falls back to parametric model if SMPL-X is not available.
"""

import base64
import io
import logging
import numpy as np
from typing import Any, Dict, Optional, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)

# Try to import SMPL-X dependencies
SMPLX_AVAILABLE = False
try:
    import torch
    import smplx
    SMPLX_AVAILABLE = True
    logger.info("SMPL-X is available")
except ImportError:
    logger.warning("SMPL-X not available, using parametric fallback")

# Try to import trimesh for GLB export
TRIMESH_AVAILABLE = False
try:
    import trimesh
    TRIMESH_AVAILABLE = True
    logger.info("Trimesh is available for GLB export")
except ImportError:
    logger.warning("Trimesh not available, using OBJ fallback")


class AvatarGenerator:
    """
    Generates 3D human body avatars based on measurements.
    Uses SMPL-X when available, falls back to parametric model.
    """
    
    # Model path - should be set to where SMPL-X models are downloaded
    MODEL_PATH = Path(__file__).parent / "models"
    
    def __init__(self):
        self.smplx_model = None
        self._load_smplx_model()
    
    def _load_smplx_model(self):
        """Load SMPL-X model if available."""
        if not SMPLX_AVAILABLE:
            logger.info("SMPL-X not installed, using parametric fallback")
            return
        
        model_path = self.MODEL_PATH / "smplx"
        if not model_path.exists():
            logger.warning(f"SMPL-X model not found at {model_path}")
            logger.info("To use SMPL-X, download models from https://smpl-x.is.tue.mpg.de/")
            logger.info("Using parametric fallback instead")
            return
        
        try:
            self.smplx_model = smplx.create(
                str(model_path),
                model_type='smplx',
                gender='neutral',
                use_pca=True,
                num_pca_comps=12,
                batch_size=1
            )
            logger.info("SMPL-X model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load SMPL-X model: {e}")
            self.smplx_model = None
    
    def generate(
        self,
        height_cm: float,
        chest_cm: float,
        waist_cm: float,
        hip_cm: float,
        gender: str = "neutral"
    ) -> Dict:
        """
        Generate a 3D avatar based on measurements.
        
        Args:
            height_cm: Height in centimeters
            chest_cm: Chest circumference in cm
            waist_cm: Waist circumference in cm
            hip_cm: Hip circumference in cm
            gender: 'male', 'female', or 'neutral'
            
        Returns:
            Dict with glb_base64, format, and metadata
        """
        if self.smplx_model is not None:
            return self._generate_smplx(height_cm, chest_cm, waist_cm, hip_cm, gender)
        else:
            return self._generate_parametric(height_cm, chest_cm, waist_cm, hip_cm)
    
    def _measurements_to_betas(
        self,
        height_cm: float,
        chest_cm: float,
        waist_cm: float,
        hip_cm: float
    ) -> Any:  # Returns torch.Tensor when SMPL-X is available
        """
        Convert body measurements to SMPL-X beta (shape) parameters.
        
        The first 10 beta parameters roughly correspond to:
        β0: Overall body size/height
        β1: Belly size
        β2: Chest/breast size
        β3-β9: Various shape dimensions
        
        This is a simplified mapping - for production, use a trained regressor.
        """
        # Normalize measurements to standard values
        height_norm = (height_cm - 170) / 20  # Standard height ~170cm
        chest_norm = (chest_cm - 96) / 15     # Standard chest ~96cm
        waist_norm = (waist_cm - 80) / 15     # Standard waist ~80cm
        hip_norm = (hip_cm - 98) / 15         # Standard hip ~98cm
        
        # Map to beta parameters (10 shape components)
        betas = torch.zeros(1, 10)
        betas[0, 0] = height_norm * 2.0       # Height/overall size
        betas[0, 1] = waist_norm * 1.5        # Belly/torso thickness
        betas[0, 2] = chest_norm * 1.2        # Chest size
        betas[0, 3] = hip_norm * 1.0          # Hip width
        betas[0, 4] = (chest_norm - waist_norm) * 0.5  # V-shape
        
        return betas
    
    def _generate_smplx(
        self,
        height_cm: float,
        chest_cm: float,
        waist_cm: float,
        hip_cm: float,
        gender: str
    ) -> Dict:
        """Generate avatar using SMPL-X model."""
        # Convert measurements to shape parameters
        betas = self._measurements_to_betas(height_cm, chest_cm, waist_cm, hip_cm)
        
        # Generate body in A-pose
        body_pose = torch.zeros(1, 63)  # 21 joints * 3
        # Set arms to A-pose (slightly down)
        body_pose[0, 47] = 0.7   # Left arm rotation
        body_pose[0, 50] = -0.7  # Right arm rotation
        
        # Run model
        output = self.smplx_model(
            betas=betas,
            body_pose=body_pose,
            return_verts=True
        )
        
        vertices = output.vertices.detach().cpu().numpy()[0]
        faces = self.smplx_model.faces
        
        # Scale to match target height
        current_height = vertices[:, 1].max() - vertices[:, 1].min()
        target_height = height_cm / 100  # Convert to meters
        scale = target_height / current_height
        vertices *= scale
        
        # Create mesh and export
        return self._export_mesh(vertices, faces, {
            "height_cm": height_cm,
            "chest_cm": chest_cm,
            "waist_cm": waist_cm,
            "hip_cm": hip_cm,
            "method": "smplx"
        })
    
    def _generate_parametric(
        self,
        height_cm: float,
        chest_cm: float,
        waist_cm: float,
        hip_cm: float
    ) -> Dict:
        """
        Generate avatar using parametric body model (fallback).
        Creates a simplified human form from basic primitives.
        """
        if not TRIMESH_AVAILABLE:
            raise RuntimeError("Trimesh is required for mesh generation")
        
        # Scale factors
        height_m = height_cm / 100
        chest_r = chest_cm / (2 * np.pi) / 100  # Radius from circumference
        waist_r = waist_cm / (2 * np.pi) / 100
        hip_r = hip_cm / (2 * np.pi) / 100
        
        # Body segment heights (proportional to total height)
        head_h = height_m * 0.12
        neck_h = height_m * 0.03
        torso_h = height_m * 0.30
        hip_h = height_m * 0.10
        leg_h = height_m * 0.45
        
        meshes = []
        
        # Head (sphere)
        head = trimesh.creation.icosphere(radius=head_h * 0.8, subdivisions=3)
        head.apply_translation([0, height_m - head_h/2, 0])
        head.visual.face_colors = [245, 208, 197, 255]  # Skin color
        meshes.append(head)
        
        # Neck (cylinder)
        neck = trimesh.creation.cylinder(radius=chest_r * 0.35, height=neck_h)
        neck.apply_translation([0, height_m - head_h - neck_h/2, 0])
        neck.visual.face_colors = [245, 208, 197, 255]
        meshes.append(neck)
        
        # Upper Torso (tapered cylinder - chest to waist)
        upper_torso = self._create_tapered_cylinder(
            bottom_radius=waist_r * 0.95,
            top_radius=chest_r,
            height=torso_h * 0.6
        )
        upper_torso.apply_translation([0, height_m - head_h - neck_h - torso_h * 0.3, 0])
        upper_torso.visual.face_colors = [124, 58, 237, 255]  # Purple shirt
        meshes.append(upper_torso)
        
        # Lower Torso (tapered - waist to hip)
        lower_torso = self._create_tapered_cylinder(
            bottom_radius=hip_r,
            top_radius=waist_r * 0.95,
            height=torso_h * 0.4
        )
        lower_torso.apply_translation([0, height_m - head_h - neck_h - torso_h * 0.8, 0])
        lower_torso.visual.face_colors = [124, 58, 237, 255]  # Purple shirt
        meshes.append(lower_torso)
        
        # Hips
        hips = trimesh.creation.cylinder(radius=hip_r, height=hip_h)
        hips.apply_translation([0, height_m - head_h - neck_h - torso_h - hip_h/2, 0])
        hips.visual.face_colors = [31, 41, 55, 255]  # Dark pants
        meshes.append(hips)
        
        # Legs
        leg_radius = hip_r * 0.4
        leg_offset = hip_r * 0.5
        leg_y = height_m - head_h - neck_h - torso_h - hip_h - leg_h/2
        
        # Left leg
        left_leg = trimesh.creation.cylinder(radius=leg_radius, height=leg_h)
        left_leg.apply_translation([leg_offset, leg_y, 0])
        left_leg.visual.face_colors = [31, 41, 55, 255]
        meshes.append(left_leg)
        
        # Right leg
        right_leg = trimesh.creation.cylinder(radius=leg_radius, height=leg_h)
        right_leg.apply_translation([-leg_offset, leg_y, 0])
        right_leg.visual.face_colors = [31, 41, 55, 255]
        meshes.append(right_leg)
        
        # Arms
        arm_radius = chest_r * 0.25
        arm_length = height_m * 0.28
        arm_y = height_m - head_h - neck_h - arm_length * 0.3
        
        # Left arm (slightly angled)
        left_arm = trimesh.creation.cylinder(radius=arm_radius, height=arm_length)
        left_arm.apply_translation([chest_r + arm_radius, arm_y, 0])
        left_arm.visual.face_colors = [124, 58, 237, 255]  # Shirt sleeve
        meshes.append(left_arm)
        
        # Right arm
        right_arm = trimesh.creation.cylinder(radius=arm_radius, height=arm_length)
        right_arm.apply_translation([-(chest_r + arm_radius), arm_y, 0])
        right_arm.visual.face_colors = [124, 58, 237, 255]
        meshes.append(right_arm)
        
        # Forearms (skin)
        forearm_y = arm_y - arm_length * 0.7
        
        left_forearm = trimesh.creation.cylinder(radius=arm_radius * 0.85, height=arm_length * 0.6)
        left_forearm.apply_translation([chest_r + arm_radius, forearm_y, 0])
        left_forearm.visual.face_colors = [245, 208, 197, 255]
        meshes.append(left_forearm)
        
        right_forearm = trimesh.creation.cylinder(radius=arm_radius * 0.85, height=arm_length * 0.6)
        right_forearm.apply_translation([-(chest_r + arm_radius), forearm_y, 0])
        right_forearm.visual.face_colors = [245, 208, 197, 255]
        meshes.append(right_forearm)
        
        # Combine all meshes
        combined = trimesh.util.concatenate(meshes)
        
        # Center the model
        combined.apply_translation([0, -height_m/2 + 0.1, 0])
        
        return self._export_mesh(
            combined.vertices,
            combined.faces,
            {
                "height_cm": height_cm,
                "chest_cm": chest_cm,
                "waist_cm": waist_cm,
                "hip_cm": hip_cm,
                "method": "parametric"
            },
            vertex_colors=combined.visual.vertex_colors if hasattr(combined.visual, 'vertex_colors') else None,
            mesh=combined
        )
    
    def _create_tapered_cylinder(
        self,
        bottom_radius: float,
        top_radius: float,
        height: float,
        sections: int = 32
    ) -> 'trimesh.Trimesh':
        """Create a cylinder that tapers from bottom to top radius."""
        # Create cone section
        angles = np.linspace(0, 2 * np.pi, sections, endpoint=False)
        
        # Bottom circle
        bottom_verts = np.column_stack([
            bottom_radius * np.cos(angles),
            np.zeros(sections) - height/2,
            bottom_radius * np.sin(angles)
        ])
        
        # Top circle
        top_verts = np.column_stack([
            top_radius * np.cos(angles),
            np.zeros(sections) + height/2,
            top_radius * np.sin(angles)
        ])
        
        # Centers
        vertices = np.vstack([
            bottom_verts,
            top_verts,
            [[0, -height/2, 0]],  # Bottom center
            [[0, height/2, 0]]    # Top center
        ])
        
        faces = []
        n = sections
        bottom_center = 2 * n
        top_center = 2 * n + 1
        
        for i in range(n):
            next_i = (i + 1) % n
            # Side quad (as two triangles)
            faces.append([i, next_i, n + next_i])
            faces.append([i, n + next_i, n + i])
            # Bottom face
            faces.append([bottom_center, next_i, i])
            # Top face
            faces.append([top_center, n + i, n + next_i])
        
        return trimesh.Trimesh(vertices=vertices, faces=faces)
    
    def _export_mesh(
        self,
        vertices: np.ndarray,
        faces: np.ndarray,
        metadata: Dict,
        vertex_colors: Optional[np.ndarray] = None,
        mesh: Optional['trimesh.Trimesh'] = None
    ) -> Dict:
        """Export mesh to GLB format."""
        if not TRIMESH_AVAILABLE:
            raise RuntimeError("Trimesh is required for GLB export")
        
        if mesh is None:
            mesh = trimesh.Trimesh(vertices=vertices, faces=faces)
            if vertex_colors is not None:
                mesh.visual.vertex_colors = vertex_colors
        
        # Export to GLB
        glb_data = mesh.export(file_type='glb')
        glb_base64 = base64.b64encode(glb_data).decode('utf-8')
        
        return {
            "glb_base64": glb_base64,
            "format": "glb",
            "vertex_count": len(vertices),
            "face_count": len(faces),
            "metadata": metadata
        }


# Singleton instance
_generator: Optional[AvatarGenerator] = None

def get_generator() -> AvatarGenerator:
    """Get the avatar generator singleton."""
    global _generator
    if _generator is None:
        _generator = AvatarGenerator()
    return _generator
