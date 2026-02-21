"""
Simplification Models
Pydantic models for simplification and risk analysis
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum


class TargetLanguage(str, Enum):
    """Supported target languages for simplification."""
    PLAIN_ENGLISH = "en"
    TAMIL = "ta"
    HINDI = "hi"
    MARATHI = "mr"
    TELUGU = "te"
    KANNADA = "kn"


class ClauseMetrics(BaseModel):
    """Evaluation metrics for a single clause (original vs simplified)."""
    # ── Module 1A: Readability ──
    # Flesch Reading Ease (0-100, higher = easier)
    fre_original: float = 0.0
    fre_simplified: float = 0.0
    fre_improvement: float = 0.0
    # Flesch-Kincaid Grade Level (US school grade, lower = simpler)
    fkgl_original: float = 0.0
    fkgl_simplified: float = 0.0
    fkgl_reduction: float = 0.0
    # Gunning Fog Index
    gfi_original: float = 0.0
    gfi_simplified: float = 0.0
    gfi_reduction: float = 0.0
    # SMOG Index
    smog_original: float = 0.0
    smog_simplified: float = 0.0
    smog_reduction: float = 0.0
    # Coleman-Liau Index
    cli_original: float = 0.0
    cli_simplified: float = 0.0
    cli_reduction: float = 0.0
    # Average Sentence Length (words)
    asl_original: float = 0.0
    asl_simplified: float = 0.0
    asl_reduction: float = 0.0
    # Average Syllables per Word
    asw_original: float = 0.0
    asw_simplified: float = 0.0
    asw_reduction: float = 0.0
    # Type-Token Ratio (vocabulary richness)
    ttr_original: float = 0.0
    ttr_simplified: float = 0.0
    # Compression ratio (simplified words / original words)
    compression_ratio: float = 0.0
    # Jargon
    jargon_count_original: int = 0
    jargon_count_simplified: int = 0
    jargon_reduction_pct: float = 0.0
    # ── Module 1B: Semantic Similarity ──
    semantic_similarity: float = 0.0    # TF-IDF cosine, 0–1; high = meaning preserved
    # ── Module 2: Entity Preservation ──
    entities_preserved: bool = True
    entity_recall: float = 1.0          # fraction of entities found in simplified text
    numeric_accuracy_pct: float = 100.0 # % of numeric values preserved
    # ── Module 3: Risk Detection ──
    risk_precision: float = 0.0
    risk_recall: float = 0.0
    risk_f1: float = 0.0
    # ── Module 4: System Performance ──
    processing_time_ms: float = 0.0
    estimated_tokens_original: int = 0
    estimated_tokens_simplified: int = 0


class DocumentMetrics(BaseModel):
    """Document-level aggregated evaluation metrics (4-module research framework)."""
    # ── Module 1A: Document-level readability (on full concatenated text) ──
    doc_fre_original: float = 0.0
    doc_fre_simplified: float = 0.0
    doc_fre_improvement: float = 0.0
    doc_fkgl_original: float = 0.0
    doc_fkgl_simplified: float = 0.0
    doc_fkgl_reduction: float = 0.0
    doc_gfi_original: float = 0.0
    doc_gfi_simplified: float = 0.0
    doc_gfi_reduction: float = 0.0
    doc_smog_original: float = 0.0
    doc_smog_simplified: float = 0.0
    doc_smog_reduction: float = 0.0
    doc_cli_original: float = 0.0
    doc_cli_simplified: float = 0.0
    doc_cli_reduction: float = 0.0
    doc_asl_original: float = 0.0
    doc_asl_simplified: float = 0.0
    doc_asl_reduction: float = 0.0
    doc_asw_original: float = 0.0
    doc_asw_simplified: float = 0.0
    doc_asw_reduction: float = 0.0
    # Per-clause readability averages
    avg_fre_original: float = 0.0
    avg_fre_simplified: float = 0.0
    avg_fre_improvement: float = 0.0
    avg_fkgl_original: float = 0.0
    avg_fkgl_simplified: float = 0.0
    avg_fkgl_reduction: float = 0.0
    avg_gfi_original: float = 0.0
    avg_gfi_simplified: float = 0.0
    avg_gfi_reduction: float = 0.0
    avg_compression_ratio: float = 0.0
    avg_jargon_reduction_pct: float = 0.0
    # ── Module 1B: Semantic Similarity ──
    doc_semantic_similarity: float = 0.0   # document-level cosine similarity
    avg_semantic_similarity: float = 0.0   # per-clause average
    min_semantic_similarity: float = 0.0   # worst clause
    std_semantic_similarity: float = 0.0   # standard deviation
    # ── Module 2: Entity Preservation ──
    entity_preservation_rate: float = 0.0  # % clauses with full entity preservation
    avg_entity_recall: float = 0.0         # avg fraction of entities found (0-100)
    avg_numeric_accuracy_pct: float = 0.0  # avg % numeric values preserved
    # ── Module 3: Risk Detection ──
    avg_risk_precision: float = 0.0
    avg_risk_recall: float = 0.0
    avg_risk_f1: float = 0.0
    # ── Module 4: System Performance ──
    total_latency_ms: float = 0.0
    avg_latency_per_clause_ms: float = 0.0
    total_tokens_original: int = 0
    total_tokens_simplified: int = 0
    # ── Counts ──
    total_words_original: int = 0
    total_words_simplified: int = 0
    total_jargon_original: int = 0
    total_jargon_simplified: int = 0
    overall_jargon_reduction_pct: float = 0.0
    total_clauses: int = 0


class ProcessedClause(BaseModel):
    """Model for a single processed clause."""
    original: str = Field(..., description="Original clause text")
    simplified: str = Field(..., description="Simplified version of the clause")
    translation: str = Field("", description="Translation in target language")
    entities_preserved: bool = Field(..., description="Whether all entities were preserved")
    risks: List[str] = Field(default_factory=list, description="Risk items identified in this clause")
    metrics: Optional[ClauseMetrics] = Field(None, description="Evaluation metrics for this clause")


class SimplificationRequest(BaseModel):
    """Request model for document simplification."""
    document_text: str = Field(..., description="Full document text to process", min_length=10)
    target_language: TargetLanguage = Field(
        default=TargetLanguage.PLAIN_ENGLISH,
        description="Target language for simplification/translation"
    )


class SimplificationResponse(BaseModel):
    """Response model for document simplification."""
    clauses: List[ProcessedClause] = Field(..., description="List of processed clauses")
    document_risk_summary: List[str] = Field(
        default_factory=list,
        description="Aggregated document-level risk summary"
    )
    document_metrics: Optional[DocumentMetrics] = Field(
        None, description="Document-level evaluation metrics"
    )
    language_used: str = Field(
        "", description="Human-readable name of the translation language (empty if English-only)"
    )


class TranslationRequest(BaseModel):
    """Request to translate a batch of already-simplified clause texts."""
    simplified_clauses: List[str] = Field(..., description="List of simplified clause texts")
    target_language: str = Field(..., description="Target language code: hi, ta, mr, te, kn")


class TranslationResponse(BaseModel):
    """Response containing one translation string per input clause."""
    translations: List[str] = Field(..., description="Translated texts in the same order as input")


class TextInputRequest(BaseModel):
    """Request model for direct text input."""
    text: str = Field(..., description="Text to process", min_length=10)
    target_language: TargetLanguage = Field(
        default=TargetLanguage.PLAIN_ENGLISH,
        description="Target language for simplification/translation"
    )


class EntityValidationResult(BaseModel):
    """Result of entity preservation validation."""
    preserved: bool = Field(..., description="Whether entities were preserved")
    original_entities: List[str] = Field(default_factory=list, description="Entities in original")
    simplified_entities: List[str] = Field(default_factory=list, description="Entities in simplified")
    missing_entities: List[str] = Field(default_factory=list, description="Entities that were lost")
    modified_values: List[str] = Field(default_factory=list, description="Values that were modified")
