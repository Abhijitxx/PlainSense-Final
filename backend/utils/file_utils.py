"""
File Utilities
Helper functions for file handling and validation
"""

import os
from typing import Set, Tuple


# Allowed file extensions
ALLOWED_EXTENSIONS: Set[str] = {'.pdf', '.png', '.jpg', '.jpeg', '.tiff', '.tif'}

# Maximum file size (10 MB)
MAX_FILE_SIZE: int = 10 * 1024 * 1024


def validate_file_type(filename: str) -> Tuple[bool, str]:
    """
    Validate if file type is allowed.
    
    Args:
        filename: Name of the file
        
    Returns:
        Tuple of (is_valid, message)
    """
    ext = get_file_extension(filename)
    
    if ext not in ALLOWED_EXTENSIONS:
        return False, f"File type '{ext}' not allowed. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
    
    return True, "File type is valid"


def get_file_extension(filename: str) -> str:
    """
    Get file extension in lowercase.
    
    Args:
        filename: Name of the file
        
    Returns:
        Lowercase file extension (including dot)
    """
    return os.path.splitext(filename)[1].lower()


def is_pdf(filename: str) -> bool:
    """
    Check if file is a PDF.
    
    Args:
        filename: Name of the file
        
    Returns:
        True if PDF, False otherwise
    """
    return get_file_extension(filename) == '.pdf'


def is_image(filename: str) -> bool:
    """
    Check if file is an image.
    
    Args:
        filename: Name of the file
        
    Returns:
        True if image, False otherwise
    """
    image_extensions = {'.png', '.jpg', '.jpeg', '.tiff', '.tif'}
    return get_file_extension(filename) in image_extensions


def validate_file_size(file_size: int) -> Tuple[bool, str]:
    """
    Validate file size.
    
    Args:
        file_size: Size of file in bytes
        
    Returns:
        Tuple of (is_valid, message)
    """
    if file_size > MAX_FILE_SIZE:
        max_mb = MAX_FILE_SIZE / (1024 * 1024)
        actual_mb = file_size / (1024 * 1024)
        return False, f"File size ({actual_mb:.2f} MB) exceeds maximum allowed ({max_mb} MB)"
    
    return True, "File size is valid"


def get_safe_filename(filename: str) -> str:
    """
    Sanitize filename for safe storage.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    import re
    # Remove directory components
    filename = os.path.basename(filename)
    # Remove potentially dangerous characters
    filename = re.sub(r'[^\w\s.-]', '', filename)
    # Replace spaces with underscores
    filename = filename.replace(' ', '_')
    return filename
