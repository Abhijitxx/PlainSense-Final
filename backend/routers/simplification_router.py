"""
Simplification Router
Handles document simplification and risk analysis endpoints
"""

import logging
import time
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from typing import Optional

from services.clause_segmentation_service import ClauseSegmentationService
from services.gemini_service import GeminiService
from services.entity_validator_service import EntityValidatorService
from services.risk_aggregator_service import RiskAggregatorService
from services.ocr_service import OCRService
from services.evaluation_service import EvaluationService
from models.simplification_models import (
    SimplificationRequest,
    SimplificationResponse,
    ProcessedClause,
    ClauseMetrics,
    DocumentMetrics,
    TextInputRequest,
    TranslationRequest,
    TranslationResponse,
)

router = APIRouter()
logger = logging.getLogger(__name__)

# Initialize services
clause_service = ClauseSegmentationService()
gemini_service = GeminiService()
entity_validator = EntityValidatorService()
risk_aggregator = RiskAggregatorService()
evaluation_service = EvaluationService()


@router.post("/process", response_model=SimplificationResponse)
async def process_document(request: SimplificationRequest):
    """
    Process document text for simplification and risk analysis.
    
    Steps:
    1. Segment text into clauses
    2. Simplify each clause using Gemini
    3. Translate to target language
    4. Validate entity preservation
    5. Aggregate risks
    """
    logger.info(f"Processing document with language: {request.target_language}")
    
    try:
        # Step 1: Segment document into clauses
        clauses = clause_service.segment_clauses(request.document_text)
        logger.info(f"Segmented document into {len(clauses)} clauses")
        
        if not clauses:
            raise HTTPException(
                status_code=400,
                detail="Could not identify any clauses in the document"
            )
        
        processed_clauses = []
        all_risks = []
        all_clause_metrics = []
        originals_text = []
        simplified_texts = []

        # Step 2: Simplify + analyse ALL clauses in ONE Gemini call
        logger.info("Calling Gemini batch simplification (single API call for all clauses)")
        batch_start_ms = time.time() * 1000
        gemini_results = await gemini_service.simplify_all_clauses(
            clauses=clauses,
            target_language=str(request.target_language),
        )
        batch_elapsed_ms = time.time() * 1000 - batch_start_ms
        per_clause_ms = batch_elapsed_ms / max(len(clauses), 1)

        # Step 3-4: Validate entities + collect metrics per clause
        for i, (clause, gemini_result) in enumerate(zip(clauses, gemini_results)):
            logger.info(f"Post-processing clause {i+1}/{len(clauses)}")
            try:
                simplified_text = gemini_result.get("simplified", "") or clause
                clause_risks = gemini_result.get("risks", [])
                all_risks.extend(clause_risks)

                entities_preserved = entity_validator.validate_entities(
                    original=clause,
                    simplified=simplified_text,
                )

                # Module 2: entity recall + numeric accuracy
                entity_detail = entity_validator.get_detailed_comparison(clause, simplified_text)
                entity_recall, numeric_acc = evaluation_service.compute_entity_recall(
                    original_entities=entity_detail.get("original", {}),
                    simplified_text=simplified_text,
                )

                clause_metrics_dict = evaluation_service.compute_clause_metrics(
                    original=clause,
                    simplified=simplified_text,
                    entities_preserved=entities_preserved,
                    entity_recall=entity_recall,
                    numeric_accuracy_pct=numeric_acc,
                    detected_risks=clause_risks,
                    processing_time_ms=per_clause_ms,
                )
                clause_metrics = ClauseMetrics(**clause_metrics_dict)
                all_clause_metrics.append(clause_metrics_dict)
                originals_text.append(clause)
                simplified_texts.append(simplified_text)

                processed_clause = ProcessedClause(
                    original=clause,
                    simplified=simplified_text,
                    translation=gemini_result.get("translation", ""),
                    entities_preserved=entities_preserved,
                    risks=clause_risks,
                    metrics=clause_metrics,
                )
                processed_clauses.append(processed_clause)

            except Exception as e:
                logger.error(f"Error post-processing clause {i+1}: {str(e)}")
                processed_clauses.append(ProcessedClause(
                    original=clause,
                    simplified=f"[Error: {str(e)}]",
                    translation="",
                    entities_preserved=False,
                    risks=["Processing error occurred"],
                ))
                originals_text.append(clause)
                simplified_texts.append(clause)
        
        # Step 5: Aggregate document-level risks
        document_risk_summary = risk_aggregator.aggregate_risks(all_risks)

        # Step 6: Compute document-level evaluation metrics
        document_metrics = None
        if all_clause_metrics:
            doc_metrics_dict = evaluation_service.compute_document_metrics(
                clause_metrics_list=all_clause_metrics,
                clauses_original=originals_text,
                clauses_simplified=simplified_texts,
            )
            document_metrics = DocumentMetrics(**doc_metrics_dict)
        
        logger.info(f"Successfully processed {len(processed_clauses)} clauses")
        
        _lang_name = gemini_service.language_map.get(str(request.target_language), "")
        _language_used = _lang_name if str(request.target_language) != "en" else ""

        return SimplificationResponse(
            clauses=processed_clauses,
            document_risk_summary=document_risk_summary,
            document_metrics=document_metrics,
            language_used=_language_used,
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in document processing: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error processing document: {str(e)}"
        )


@router.post("/translate", response_model=TranslationResponse)
async def translate_clauses(request: TranslationRequest):
    """
    Translate a batch of already-simplified clause texts into the target language.
    All clauses are sent in a single Gemini call for efficiency.
    """
    logger.info(f"Translating {len(request.simplified_clauses)} clauses to '{request.target_language}'")
    try:
        translations = await gemini_service.translate_clauses(
            simplified_texts=request.simplified_clauses,
            target_language=request.target_language,
        )
        return TranslationResponse(translations=translations)
    except Exception as e:
        logger.error(f"Translation error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Translation failed: {str(e)}")


@router.post("/text-input", response_model=SimplificationResponse)
async def process_text_input(request: TextInputRequest):
    """
    Process direct text input for simplification.
    Convenience endpoint for text that's already extracted.
    """
    simplification_request = SimplificationRequest(
        document_text=request.text,
        target_language=request.target_language
    )
    return await process_document(simplification_request)


@router.get("/languages")
async def get_supported_languages():
    """Get list of supported output languages."""
    return {
        "languages": [
            {"code": "en", "name": "Plain English"},
            {"code": "ta", "name": "Tamil"},
            {"code": "hi", "name": "Hindi"}
        ]
    }
