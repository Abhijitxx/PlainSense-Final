"""Services package for business logic."""

from .ocr_service import OCRService
from .clause_segmentation_service import ClauseSegmentationService
from .gemini_service import GeminiService
from .entity_validator_service import EntityValidatorService
from .risk_aggregator_service import RiskAggregatorService

__all__ = [
    "OCRService",
    "ClauseSegmentationService",
    "GeminiService",
    "EntityValidatorService",
    "RiskAggregatorService"
]
# Note: spaCy removed for Python 3.12 compatibility.
# Entity extraction uses regex-based NER instead.
