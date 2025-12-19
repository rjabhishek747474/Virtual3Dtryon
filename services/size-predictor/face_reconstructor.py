"""
Face Reconstructor Module with PIFuHD Integration
Runs PIFuHD as an isolated subprocess to create true 3D body mesh from 2D photo.
Falls back to cylindrical model if PIFuHD fails.
"""

import base64
import json
import logging
import math
import os
import subprocess
import sys
import tempfile
import uuid
import numpy as np
from typing import Dict, Optional, Tuple
from pathlib import Path
from io import BytesIO

logger = logging.getLogger(__name__)

# Check for dependencies
PIL_AVAILABLE = False
CV2_AVAILABLE = False
TRIMESH_AVAILABLE = False
TORCH_AVAILABLE = False

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    logger.warning("PIL not available")

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    logger.warning("cv2 not available")

try:
    import trimesh
    TRIMESH_AVAILABLE = True
except ImportError:
    logger.warning("trimesh not available")

try:
    import torch
    TORCH_AVAILABLE = torch.cuda.is_available()
    logger.info(f"PyTorch available, CUDA: {TORCH_AVAILABLE}")
except ImportError:
    logger.warning("PyTorch not available")

# Paths
SCRIPT_DIR = Path(__file__).parent
PIFUHD_DIR = SCRIPT_DIR / 'models' / 'pifuhd'
PIFUHD_CHECKPOINT = PIFUHD_DIR / 'checkpoints' / 'pifuhd.pt'
PIFUHD_RUNNER = SCRIPT_DIR / 'pifuhd_runner.py'


class FaceReconstructor:
    """
    Creates 3D body mesh from 2D photo using PIFuHD.
    Falls back to cylindrical model if PIFuHD unavailable.
    """
    
    def __init__(self):
        self.pifuhd_available = (
            PIL_AVAILABLE and 
            CV2_AVAILABLE and 
            TRIMESH_AVAILABLE and
            TORCH_AVAILABLE and
            PIFUHD_CHECKPOINT.exists() and
            PIFUHD_RUNNER.exists()
        )
        logger.info(f"FaceReconstructor initialized:")
        logger.info(f"  - PIL: {PIL_AVAILABLE}")
        logger.info(f"  - CV2: {CV2_AVAILABLE}")
        logger.info(f"  - Trimesh: {TRIMESH_AVAILABLE}")
        logger.info(f"  - PyTorch+CUDA: {TORCH_AVAILABLE}")
        logger.info(f"  - PIFuHD checkpoint: {PIFUHD_CHECKPOINT.exists()}")
        logger.info(f"  - PIFuHD runner: {PIFUHD_RUNNER.exists()}")
        logger.info(f"  - PIFuHD available: {self.pifuhd_available}")
    
    def is_available(self) -> bool:
        return self.pifuhd_available or (PIL_AVAILABLE and CV2_AVAILABLE and TRIMESH_AVAILABLE)
    
    def _run_pifuhd_subprocess(self, image_path: str, output_dir: str, resolution: int = 512) -> Optional[str]:
        """
        Run PIFuHD reconstruction in isolated subprocess.
        Returns path to generated .obj mesh or None if failed.
        """
        try:
            cmd = [
                sys.executable,
                str(PIFUHD_RUNNER),
                '--input', image_path,
                '--output', output_dir,
                '--resolution', str(resolution),
                '--checkpoint', str(PIFUHD_CHECKPOINT)
            ]
            
            logger.info(f"Running PIFuHD subprocess: {' '.join(cmd)}")
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,  # 2 minute timeout
                cwd=str(SCRIPT_DIR)
            )
            
            logger.info(f"PIFuHD stderr: {result.stderr[:500] if result.stderr else 'none'}")
            
            if result.returncode != 0:
                logger.error(f"PIFuHD failed with code {result.returncode}")
                logger.error(f"Stderr: {result.stderr}")
                return None
            
            # Parse JSON output
            try:
                output = json.loads(result.stdout.strip().split('\n')[-1])
                if output.get('success'):
                    return output.get('mesh_path')
                else:
                    logger.error(f"PIFuHD error: {output.get('error')}")
                    return None
            except json.JSONDecodeError:
                logger.error(f"Failed to parse PIFuHD output: {result.stdout}")
                return None
                
        except subprocess.TimeoutExpired:
            logger.error("PIFuHD subprocess timed out after 120 seconds")
            return None
        except Exception as e:
            logger.error(f"PIFuHD subprocess error: {e}")
            return None
    
    def _convert_obj_to_glb(self, obj_path: str) -> Optional[bytes]:
        """Convert OBJ mesh to GLB format."""
        try:
            mesh = trimesh.load(obj_path, force='mesh')
            
            # Center and scale the mesh
            mesh.apply_translation(-mesh.centroid)
            
            # Scale to reasonable size (1.7m height)
            current_height = mesh.bounds[1][1] - mesh.bounds[0][1]
            if current_height > 0:
                scale_factor = 1.7 / current_height
                mesh.apply_scale(scale_factor)
            
            # Export to GLB
            glb_data = mesh.export(file_type='glb')
            return glb_data
            
        except Exception as e:
            logger.error(f"OBJ to GLB conversion failed: {e}")
            return None
    
    def _remove_background_grabcut(self, img: np.ndarray) -> np.ndarray:
        """Remove background using GrabCut algorithm."""
        try:
            h, w = img.shape[:2]
            mask = np.zeros((h, w), np.uint8)
            rect = (int(w * 0.1), int(h * 0.02), int(w * 0.8), int(h * 0.96))
            bgd_model = np.zeros((1, 65), np.float64)
            fgd_model = np.zeros((1, 65), np.float64)
            cv2.grabCut(img, mask, rect, bgd_model, fgd_model, 5, cv2.GC_INIT_WITH_RECT)
            mask2 = np.where((mask == 2) | (mask == 0), 0, 255).astype('uint8')
            mask2 = cv2.GaussianBlur(mask2, (5, 5), 0)
            return np.dstack([img, mask2])
        except Exception as e:
            logger.error(f"GrabCut failed: {e}")
            alpha = np.full(img.shape[:2], 255, dtype=np.uint8)
            return np.dstack([img, alpha])
    
    def _create_cylindrical_fallback(
        self,
        img_rgba: np.ndarray,
        height_cm: float,
        chest_cm: float,
        waist_cm: float,
        hip_cm: float
    ) -> Optional[bytes]:
        """Create cylindrical body mesh as fallback (previous implementation)."""
        try:
            h, w, _ = img_rgba.shape
            height_m = height_cm / 100.0
            body_width = (chest_cm / 100.0) / math.pi
            body_depth = body_width * 0.6
            
            n_cols = 64
            n_rows = 80
            vertices = []
            uvs = []
            
            for j in range(n_rows):
                v_ratio = j / (n_rows - 1)
                y = v_ratio * height_m
                
                if v_ratio > 0.85:
                    radius_x = body_width * 0.35
                    radius_z = body_width * 0.35
                elif v_ratio > 0.75:
                    radius_x = body_width * 0.25
                    radius_z = body_width * 0.2
                elif v_ratio > 0.55:
                    chest_factor = chest_cm / 96.0
                    radius_x = body_width * 0.5 * chest_factor
                    radius_z = body_depth * 0.5 * chest_factor
                elif v_ratio > 0.45:
                    waist_factor = waist_cm / 80.0
                    radius_x = body_width * 0.4 * waist_factor
                    radius_z = body_depth * 0.4 * waist_factor
                elif v_ratio > 0.15:
                    hip_factor = hip_cm / 98.0
                    hip_blend = (v_ratio - 0.15) / 0.3
                    radius_x = body_width * (0.35 + 0.1 * hip_blend) * hip_factor
                    radius_z = body_depth * (0.35 + 0.1 * hip_blend) * hip_factor
                else:
                    leg_taper = v_ratio / 0.15
                    radius_x = body_width * 0.2 * (0.5 + 0.5 * leg_taper)
                    radius_z = body_depth * 0.2 * (0.5 + 0.5 * leg_taper)
                
                for i in range(n_cols):
                    angle = 2 * math.pi * i / n_cols
                    x = radius_x * math.sin(angle)
                    z = radius_z * math.cos(angle)
                    vertices.append([x, y, z])
                    
                    if abs(angle) <= math.pi:
                        u = 0.5 + (angle / math.pi) * 0.5
                    else:
                        back_angle = angle - math.pi if angle > math.pi else angle + math.pi
                        u = 0.5 - (back_angle / math.pi) * 0.5
                    u = max(0.0, min(1.0, u))
                    uvs.append([u, v_ratio])
            
            faces = []
            for j in range(n_rows - 1):
                for i in range(n_cols):
                    next_i = (i + 1) % n_cols
                    idx1 = j * n_cols + i
                    idx2 = j * n_cols + next_i
                    idx3 = (j + 1) * n_cols + i
                    idx4 = (j + 1) * n_cols + next_i
                    faces.append([idx1, idx2, idx4])
                    faces.append([idx1, idx4, idx3])
            
            mesh = trimesh.Trimesh(vertices=np.array(vertices), faces=np.array(faces))
            texture_image = Image.fromarray(img_rgba)
            mesh.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs), image=texture_image)
            mesh.apply_translation([0, -height_m / 2, 0])
            
            return mesh.export(file_type='glb')
            
        except Exception as e:
            logger.error(f"Cylindrical fallback failed: {e}")
            return None
    
    def reconstruct(
        self,
        photo_base64: str,
        height_cm: float,
        chest_cm: float,
        waist_cm: float,
        hip_cm: float
    ) -> Optional[Dict]:
        """
        Create 3D body mesh from photo.
        Attempts PIFuHD first, falls back to cylindrical if it fails.
        """
        if not self.is_available():
            logger.warning("Required dependencies not available")
            return None
        
        try:
            # Decode and save image
            image_data = base64.b64decode(photo_base64)
            logger.info(f"Received image: {len(image_data)} bytes")
            
            # Create temp directory for processing
            temp_dir = tempfile.mkdtemp(prefix='pifuhd_')
            temp_image = os.path.join(temp_dir, f'input_{uuid.uuid4().hex[:8]}.png')
            
            # Load and preprocess image
            img = Image.open(BytesIO(image_data)).convert('RGB')
            
            # Resize to standard size for PIFuHD (512x512 or maintain aspect ratio)
            w, h = img.size
            target_size = 512
            if w > h:
                new_w = target_size
                new_h = int(h * target_size / w)
            else:
                new_h = target_size
                new_w = int(w * target_size / h)
            
            img_resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            
            # Create square canvas
            canvas = Image.new('RGB', (target_size, target_size), (255, 255, 255))
            offset = ((target_size - new_w) // 2, (target_size - new_h) // 2)
            canvas.paste(img_resized, offset)
            canvas.save(temp_image)
            
            logger.info(f"Saved preprocessed image to {temp_image}")
            
            # Try PIFuHD reconstruction
            method = 'cylindrical_fallback'
            glb_data = None
            vertex_count = 0
            face_count = 0
            
            if self.pifuhd_available:
                logger.info("Attempting PIFuHD reconstruction...")
                output_dir = os.path.join(temp_dir, 'output')
                os.makedirs(output_dir, exist_ok=True)
                
                mesh_path = self._run_pifuhd_subprocess(temp_image, output_dir, resolution=256)
                
                if mesh_path and os.path.exists(mesh_path):
                    logger.info(f"PIFuHD generated mesh: {mesh_path}")
                    glb_data = self._convert_obj_to_glb(mesh_path)
                    
                    if glb_data:
                        method = 'pifuhd'
                        # Get mesh stats
                        mesh = trimesh.load(mesh_path, force='mesh')
                        vertex_count = len(mesh.vertices)
                        face_count = len(mesh.faces)
                        logger.info(f"PIFuHD success: {vertex_count} vertices, {face_count} faces")
                else:
                    logger.warning("PIFuHD did not generate a mesh, falling back to cylindrical")
            else:
                logger.info("PIFuHD not available, using cylindrical fallback")
            
            # Fallback to cylindrical if PIFuHD failed
            if glb_data is None:
                logger.info("Using cylindrical fallback...")
                img_np = np.array(canvas)
                img_rgba = self._remove_background_grabcut(img_np)
                glb_data = self._create_cylindrical_fallback(
                    img_rgba, height_cm, chest_cm, waist_cm, hip_cm
                )
                method = 'cylindrical_fallback'
                vertex_count = 5120
                face_count = 9920
            
            if glb_data is None:
                logger.error("All reconstruction methods failed")
                return None
            
            # Cleanup temp files
            try:
                import shutil
                shutil.rmtree(temp_dir, ignore_errors=True)
            except:
                pass
            
            glb_base64 = base64.b64encode(glb_data).decode('utf-8')
            
            return {
                'glb_base64': glb_base64,
                'format': 'glb',
                'vertex_count': vertex_count,
                'face_count': face_count,
                'metadata': {
                    'method': method,
                    'height_cm': height_cm,
                    'has_texture': method != 'pifuhd',  # PIFuHD uses vertex colors
                    'pifuhd_available': self.pifuhd_available
                }
            }
            
        except Exception as e:
            logger.error(f"Reconstruction failed: {e}")
            import traceback
            traceback.print_exc()
            return None


# Singleton instance
_reconstructor: Optional[FaceReconstructor] = None

def get_reconstructor() -> FaceReconstructor:
    global _reconstructor
    if _reconstructor is None:
        _reconstructor = FaceReconstructor()
    return _reconstructor
