import os
import tempfile
from pathlib import Path

# Base temp directory
TEMP_BASE = Path(tempfile.gettempdir())


def get_temp_dir(subdir: str) -> Path:
    """
    Get a temporary directory path for a specific purpose.
    
    Args:
        subdir: Subdirectory name (e.g., 'uploads', 'output')
        
    Returns:
        Path object for the temp directory
    """
    return TEMP_BASE / "docx2pdf" / subdir
