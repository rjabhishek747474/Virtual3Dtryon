"""
Service layer for try-on orchestration.
Calls Size Predictor and Image Try-On microservices.
"""

import time
import logging
import requests
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


class FitRule:
    """Individual fit rule for deterministic scoring."""
    
    def __init__(self, name, check_fn, severity='warning'):
        self.name = name
        self.check_fn = check_fn
        self.severity = severity  # 'warning', 'error'

    def evaluate(self, user_measurements, product_measurements):
        return self.check_fn(user_measurements, product_measurements)


class FitEngine:
    """
    Deterministic rules engine for fit scoring.
    Used alongside ML size predictor for explainability.
    """
    
    # Tolerance thresholds (in cm)
    TIGHT_THRESHOLD = -2
    LOOSE_THRESHOLD = 5
    
    def __init__(self):
        self.rules = [
            FitRule('chest_tight', self._check_chest_tight),
            FitRule('chest_loose', self._check_chest_loose),
            FitRule('shoulder_tight', self._check_shoulder_tight),
            FitRule('waist_tight', self._check_waist_tight),
            FitRule('length_short', self._check_length_short),
        ]

    def _check_chest_tight(self, user, product):
        user_chest = user.get('chest_cm')
        prod_chest = product.get('chest_cm')
        if user_chest and prod_chest:
            diff = prod_chest - user_chest
            if diff < self.TIGHT_THRESHOLD:
                return f"Chest may be tight (your {user_chest}cm vs product {prod_chest}cm)"
        return None

    def _check_chest_loose(self, user, product):
        user_chest = user.get('chest_cm')
        prod_chest = product.get('chest_cm')
        if user_chest and prod_chest:
            diff = prod_chest - user_chest
            if diff > self.LOOSE_THRESHOLD:
                return f"Chest may be loose (your {user_chest}cm vs product {prod_chest}cm)"
        return None

    def _check_shoulder_tight(self, user, product):
        user_shoulder = user.get('shoulder_cm')
        prod_shoulder = product.get('shoulder_cm')
        if user_shoulder and prod_shoulder:
            diff = prod_shoulder - user_shoulder
            if diff < self.TIGHT_THRESHOLD:
                return f"Shoulder may be tight (your {user_shoulder}cm vs product {prod_shoulder}cm)"
        return None

    def _check_waist_tight(self, user, product):
        user_waist = user.get('waist_cm')
        prod_waist = product.get('waist_cm')
        if user_waist and prod_waist:
            diff = prod_waist - user_waist
            if diff < self.TIGHT_THRESHOLD:
                return f"Waist may be tight (your {user_waist}cm vs product {prod_waist}cm)"
        return None

    def _check_length_short(self, user, product):
        user_height = user.get('height_cm')
        prod_length = product.get('length_cm')
        if user_height and prod_length:
            # Simple heuristic: if height > 180 and length < 70, may be short
            if user_height > 180 and prod_length and prod_length < 70:
                return "Length may be short for your height"
        return None

    def evaluate(self, user_measurements, product_measurements):
        """
        Evaluate all rules and return warnings + fit score.
        """
        warnings = []
        triggered_rules = []
        
        for rule in self.rules:
            result = rule.evaluate(user_measurements, product_measurements)
            if result:
                warnings.append(result)
                triggered_rules.append(rule.name)
        
        # Calculate fit score (100 - penalties)
        penalty = len(warnings) * 15
        fit_score = max(0, min(100, 100 - penalty))
        
        return {
            'fit_score': fit_score,
            'warnings': warnings,
            'triggered_rules': triggered_rules
        }


class TryOnOrchestrator:
    """
    Orchestrates the try-on workflow by calling microservices.
    """
    
    def __init__(self):
        self.size_predictor_url = settings.SIZE_PREDICTOR_URL
        self.image_tryon_url = settings.IMAGE_TRYON_URL
        self.fit_engine = FitEngine()

    def call_size_predictor(self, measurements, product_sizes):
        """Call the size predictor microservice."""
        try:
            response = requests.post(
                f"{self.size_predictor_url}/predict",
                json={
                    'measurements': measurements,
                    'product_sizes': product_sizes
                },
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Size predictor call failed: {e}")
            # Fallback to rules-only prediction
            return self._fallback_size_prediction(measurements, product_sizes)

    def _fallback_size_prediction(self, measurements, product_sizes):
        """Fallback size prediction using simple rules."""
        if not product_sizes:
            return {'recommended_size': 'M', 'confidence': 0.5}
        
        user_chest = measurements.get('chest_cm', 96)
        
        # Simple matching based on chest
        best_size = None
        best_diff = float('inf')
        
        for size in product_sizes:
            if size.get('chest_cm'):
                diff = abs(size['chest_cm'] - user_chest)
                if diff < best_diff:
                    best_diff = diff
                    best_size = size['size_label']
        
        return {
            'recommended_size': best_size or 'M',
            'confidence': 0.7 if best_size else 0.5,
            'method': 'fallback_rules'
        }

    def call_image_tryon(self, image_url, product_image_url, measurements):
        """Call the image try-on microservice."""
        try:
            response = requests.post(
                f"{self.image_tryon_url}/generate",
                json={
                    'user_image_url': image_url,
                    'product_image_url': product_image_url,
                    'measurements': measurements
                },
                timeout=30
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Image try-on call failed: {e}")
            return {'preview_url': '', 'error': str(e)}

    def process_tryon(self, tryon):
        """
        Main orchestration method.
        Processes a TryOn job through the pipeline.
        """
        start_time = time.time()
        
        try:
            # Get product size info
            product = tryon.product
            product_sizes = list(product.sizes.values(
                'size_label', 'chest_cm', 'shoulder_cm', 'waist_cm',
                'hip_cm', 'length_cm', 'sleeve_cm', 'stretch_factor'
            ))
            
            # Get the requested size measurements
            requested_size_data = next(
                (s for s in product_sizes if s['size_label'] == tryon.requested_size),
                {}
            )
            
            user_measurements = tryon.measurements
            
            # 1. Run deterministic fit engine
            fit_result = self.fit_engine.evaluate(user_measurements, requested_size_data)
            
            # 2. Call size predictor
            size_prediction = self.call_size_predictor(user_measurements, product_sizes)
            
            # 3. Generate preview image (if user image provided)
            preview_url = ''
            if tryon.image_url and product.images:
                product_image = product.images[0] if product.images else ''
                image_result = self.call_image_tryon(
                    tryon.image_url,
                    product_image,
                    user_measurements
                )
                preview_url = image_result.get('preview_url', '')
            
            # 4. Determine verdict
            recommended_size = size_prediction.get('recommended_size', tryon.requested_size)
            if recommended_size == tryon.requested_size and fit_result['fit_score'] >= 70:
                verdict = 'buy'
            elif recommended_size > tryon.requested_size:
                verdict = 'size_up'
            elif recommended_size < tryon.requested_size:
                verdict = 'size_down'
            else:
                verdict = 'skip' if fit_result['fit_score'] < 50 else 'buy'
            
            # 5. Build explanation
            explanation = self._build_explanation(fit_result, size_prediction, tryon.requested_size, recommended_size)
            
            # Update tryon record
            tryon.status = 'done'
            tryon.fit_score = fit_result['fit_score']
            tryon.recommended_size = recommended_size
            tryon.verdict = verdict
            tryon.warnings = fit_result['warnings']
            tryon.preview_url = preview_url
            tryon.explanation = explanation
            tryon.rule_triggers = fit_result['triggered_rules']
            tryon.model_version = size_prediction.get('model_version', 'v1.0-rules')
            tryon.processing_time_ms = int((time.time() - start_time) * 1000)
            tryon.completed_at = timezone.now()
            tryon.save()
            
            return tryon
            
        except Exception as e:
            logger.exception(f"TryOn processing failed: {e}")
            tryon.status = 'failed'
            tryon.warnings = [str(e)]
            tryon.processing_time_ms = int((time.time() - start_time) * 1000)
            tryon.save()
            raise

    def _build_explanation(self, fit_result, size_prediction, requested, recommended):
        """Build human-readable explanation."""
        parts = []
        
        if requested == recommended:
            parts.append(f"Based on your measurements, {requested} appears to be a good fit.")
        else:
            parts.append(f"Based on your measurements, we recommend {recommended} instead of {requested}.")
        
        if fit_result['warnings']:
            parts.append("Fit notes: " + "; ".join(fit_result['warnings']))
        
        confidence = size_prediction.get('confidence', 0)
        if confidence >= 0.8:
            parts.append("We're highly confident in this recommendation.")
        elif confidence >= 0.6:
            parts.append("This recommendation has moderate confidence.")
        else:
            parts.append("This is an approximate recommendation based on available data.")
        
        return " ".join(parts)
