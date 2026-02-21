"""
Document Upload Router
Handles PDF and image uploads with hybrid OCR text extraction
"""

import logging
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
import tempfile
import os

from services.ocr_service import OCRService
from models.document_models import DocumentUploadResponse, ErrorResponse

router = APIRouter()
logger = logging.getLogger(__name__)
ocr_service = OCRService()


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}}
)
async def upload_document(file: UploadFile = File(...)):
    """
    Upload a PDF or image document for text extraction.
    
    Supports:
    - PDF files (digital or scanned)
    - Image files (PNG, JPG, JPEG, TIFF)
    
    Returns extracted raw text using hybrid OCR approach.
    """
    logger.info(f"Received file upload: {file.filename}")
    
    # Validate file type
    allowed_extensions = {'.pdf', '.png', '.jpg', '.jpeg', '.tiff', '.tif'}
    file_ext = os.path.splitext(file.filename)[1].lower()
    
    if file_ext not in allowed_extensions:
        logger.warning(f"Invalid file type attempted: {file_ext}")
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed types: {', '.join(allowed_extensions)}"
        )
    
    try:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name
        
        logger.info(f"File saved temporarily at: {tmp_path}")
        
        # Extract text using hybrid OCR
        if file_ext == '.pdf':
            extracted_text, extraction_method = await ocr_service.extract_from_pdf(tmp_path)
        else:
            extracted_text, extraction_method = await ocr_service.extract_from_image(tmp_path)
        
        # Clean up temporary file
        os.unlink(tmp_path)
        
        if not extracted_text or len(extracted_text.strip()) == 0:
            raise HTTPException(
                status_code=400,
                detail="No text could be extracted from the document"
            )
        
        logger.info(f"Successfully extracted {len(extracted_text)} characters using {extraction_method}")
        
        return DocumentUploadResponse(
            success=True,
            filename=file.filename,
            extracted_text=extracted_text,
            extraction_method=extraction_method,
            character_count=len(extracted_text)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing document: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error processing document: {str(e)}"
        )


@router.post("/extract-text")
async def extract_text_only(file: UploadFile = File(...)):
    """
    Extract text from document without further processing.
    Lighter endpoint for just OCR functionality.
    """
    response = await upload_document(file)
    return {"text": response.extracted_text, "method": response.extraction_method}
