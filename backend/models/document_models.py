"""
Document Models
Pydantic models for document upload and OCR responses
"""

from pydantic import BaseModel, Field
from typing import Optional


class DocumentUploadResponse(BaseModel):
    """Response model for document upload endpoint."""
    success: bool = Field(..., description="Whether the upload and extraction was successful")
    filename: str = Field(..., description="Original filename")
    extracted_text: str = Field(..., description="Extracted text content")
    extraction_method: str = Field(..., description="Method used for extraction (pdfplumber/tesseract)")
    character_count: int = Field(..., description="Number of characters extracted")


class ErrorResponse(BaseModel):
    """Standard error response model."""
    detail: str = Field(..., description="Error message")
    error_code: Optional[str] = Field(None, description="Error code for programmatic handling")


class DocumentMetadata(BaseModel):
    """Metadata about uploaded document."""
    filename: str
    file_size: int
    file_type: str
    page_count: Optional[int] = None
