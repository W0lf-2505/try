import os
import subprocess
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def convert_docx_to_pdf(input_path: Path, output_path: Path) -> None:
    """
    Convert a DOCX file to PDF using LibreOffice headless.
    
    Args:
        input_path: Path to the input DOCX file
        output_path: Path where the PDF output should be saved
        
    Raises:
        subprocess.CalledProcessError: If LibreOffice conversion fails
        FileNotFoundError: If LibreOffice is not found
    """
    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # LibreOffice command
    cmd = [
        "libreoffice",
        "--headless",
        "--convert-to", "pdf",
        "--outdir", str(output_path.parent),
        str(input_path)
    ]
    
    logger.info(f"Running LibreOffice command: {' '.join(cmd)}")
    
    try:
        # Run LibreOffice with timeout (30 seconds)
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
            check=True
        )
        
        logger.info(f"Conversion successful: {input_path} -> {output_path}")
        
        # Verify output file was created
        if not output_path.exists():
            raise FileNotFoundError(f"PDF file was not created at {output_path}")
            
    except subprocess.TimeoutExpired:
        logger.error(f"Conversion timed out for {input_path}")
        raise TimeoutError(f"Conversion took longer than 30 seconds for {input_path}")
    except subprocess.CalledProcessError as e:
        logger.error(f"LibreOffice conversion failed: {e.stderr}")
        raise RuntimeError(f"LibreOffice conversion failed: {e.stderr}")
