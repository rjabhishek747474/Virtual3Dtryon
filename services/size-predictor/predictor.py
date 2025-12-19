"""
Size Predictor Logic
Hybrid approach using rules and ML for size recommendations.
"""

from typing import Any
import logging

logger = logging.getLogger(__name__)


class SizePredictor:
    """
    Size prediction engine.
    Uses a hybrid approach: deterministic rules + ML model.
    """
    
    # Standard size order for comparison
    SIZE_ORDER = ['XS', 'S', 'M', 'L', 'XL', 'XXL', 'XXXL']
    
    # Body type thresholds (chest to waist ratio)
    ATHLETIC_RATIO = 1.15  # Chest > 15% larger than waist
    STANDARD_RATIO = 1.0
    
    def __init__(self):
        self.model = None
        self.model_version = "v1.0-rules"
        self._load_model()
    
    def _load_model(self):
        """Load ML model if available."""
        # For MVP, we use rules only
        # In production, load a trained sklearn/xgboost model here
        logger.info("Using rules-based prediction (ML model not loaded)")
    
    def predict(self, measurements: dict, product_sizes: list) -> dict:
        """
        Predict the best size for given measurements.
        
        Args:
            measurements: User body measurements
            product_sizes: List of product size entries
            
        Returns:
            Dict with recommended_size, confidence, and explainers
        """
        if not product_sizes:
            return {
                'recommended_size': 'M',
                'confidence': 0.3,
                'explainers': ['No size chart available'],
                'method': 'fallback',
                'model_version': self.model_version
            }
        
        # Extract key measurements
        user_chest = measurements.get('chest_cm')
        user_shoulder = measurements.get('shoulder_cm')
        user_waist = measurements.get('waist_cm')
        user_hip = measurements.get('hip_cm')
        user_height = measurements.get('height_cm')
        
        # Score each size
        size_scores = []
        
        for size in product_sizes:
            score, factors = self._score_size(
                size,
                user_chest,
                user_shoulder,
                user_waist,
                user_hip,
                user_height
            )
            size_scores.append({
                'size_label': size['size_label'],
                'score': score,
                'factors': factors
            })
        
        # Sort by score (higher is better)
        size_scores.sort(key=lambda x: x['score'], reverse=True)
        
        best = size_scores[0]
        
        # Calculate confidence based on score margin
        confidence = min(0.95, max(0.4, best['score'] / 100))
        
        # Build explainers
        explainers = self._build_explainers(best, measurements)
        
        return {
            'recommended_size': best['size_label'],
            'confidence': round(confidence, 2),
            'explainers': explainers,
            'method': 'hybrid',
            'model_version': self.model_version,
            'all_scores': size_scores
        }
    
    def _score_size(
        self,
        size: dict,
        user_chest: int | None,
        user_shoulder: int | None,
        user_waist: int | None,
        user_hip: int | None,
        user_height: int | None
    ) -> tuple[float, list]:
        """
        Score a size based on how well it fits the user.
        Returns score (0-100) and list of scoring factors.
        """
        score = 100.0
        factors = []
        stretch = size.get('stretch_factor', 1.0)
        
        # Chest comparison (most important for tops)
        if user_chest and size.get('chest_cm'):
            prod_chest = size['chest_cm'] * stretch
            diff = prod_chest - user_chest
            
            if diff < -3:
                penalty = min(30, abs(diff) * 5)
                score -= penalty
                factors.append(f"chest_tight:{diff}cm")
            elif diff < 0:
                score -= 5
                factors.append(f"chest_snug:{diff}cm")
            elif diff > 8:
                penalty = min(20, (diff - 8) * 3)
                score -= penalty
                factors.append(f"chest_loose:{diff}cm")
            else:
                factors.append(f"chest_good:{diff}cm")
        
        # Shoulder comparison (important for fit)
        if user_shoulder and size.get('shoulder_cm'):
            prod_shoulder = size['shoulder_cm']
            diff = prod_shoulder - user_shoulder
            
            if diff < -2:
                penalty = min(25, abs(diff) * 6)
                score -= penalty
                factors.append(f"shoulder_tight:{diff}cm")
            elif diff > 4:
                penalty = min(15, (diff - 4) * 3)
                score -= penalty
                factors.append(f"shoulder_loose:{diff}cm")
            else:
                factors.append(f"shoulder_good:{diff}cm")
        
        # Waist comparison (for fitted items)
        if user_waist and size.get('waist_cm'):
            prod_waist = size['waist_cm'] * stretch
            diff = prod_waist - user_waist
            
            if diff < -2:
                penalty = min(20, abs(diff) * 4)
                score -= penalty
                factors.append(f"waist_tight:{diff}cm")
            elif diff > 10:
                score -= 10
                factors.append(f"waist_loose:{diff}cm")
            else:
                factors.append(f"waist_good:{diff}cm")
        
        # Hip comparison (for bottoms)
        if user_hip and size.get('hip_cm'):
            prod_hip = size['hip_cm'] * stretch
            diff = prod_hip - user_hip
            
            if diff < -2:
                penalty = min(20, abs(diff) * 4)
                score -= penalty
                factors.append(f"hip_tight:{diff}cm")
            elif diff > 8:
                score -= 10
                factors.append(f"hip_loose:{diff}cm")
            else:
                factors.append(f"hip_good:{diff}cm")
        
        return max(0, score), factors
    
    def _build_explainers(self, best: dict, measurements: dict) -> list:
        """Build human-readable explanations for the recommendation."""
        explainers = []
        
        for factor in best['factors']:
            name, diff = factor.split(':')
            diff_val = int(diff.replace('cm', ''))
            
            if 'tight' in name:
                part = name.replace('_tight', '').title()
                explainers.append(f"{part} may be tight (product is {abs(diff_val)}cm smaller)")
            elif 'loose' in name:
                part = name.replace('_loose', '').title()
                explainers.append(f"{part} may be loose (product is {diff_val}cm larger)")
            elif 'good' in name:
                part = name.replace('_good', '').title()
                if abs(diff_val) <= 2:
                    explainers.append(f"{part} is a great fit")
        
        if not explainers:
            explainers.append("This size should fit well based on your measurements")
        
        return explainers[:3]  # Limit to 3 explainers
