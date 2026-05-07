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
    
    # LibreOffice command - specify output directory explicitly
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
        
        logger.info(f"LibreOffice stdout: {result.stdout}")
        if result.stderr:
            logger.info(f"LibreOffice stderr: {result.stderr}")
        
        # LibreOffice creates the file with the same base name but .pdf extension
        # So we need to check for the actual file created
        expected_output = output_path.parent / f"{input_path.stem}.pdf"
        
        # Verify output file was created
        if not expected_output.exists():
            # Check if any PDF files were created in the output directory
            pdf_files = list(output_path.parent.glob("*.pdf"))
            if pdf_files:
                logger.warning(f"PDF created with different name: {pdf_files[0]}")
                # Rename to expected output if needed
                if pdf_files[0] != output_path:
                    pdf_files[0].rename(output_path)
                    expected_output = output_path
                else:
                    expected_output = pdf_files[0]
            else:
                raise FileNotFoundError(f"PDF file was not created in {output_path.parent}")
        
        # Verify the file exists and has content
        if not expected_output.exists():
            raise FileNotFoundError(f"PDF file was not created at {expected_output}")
        
        if expected_output.stat().st_size == 0:
            raise ValueError(f"PDF file is empty: {expected_output}")
            
        # Rename to expected output path if different
        if expected_output != output_path:
            expected_output.rename(output_path)
            
        logger.info(f"Conversion successful: {input_path} -> {output_path}")
            
    except subprocess.TimeoutExpired:
        logger.error(f"Conversion timed out for {input_path}")
        raise TimeoutError(f"Conversion took longer than 30 seconds for {input_path}")
    except subprocess.CalledProcessError as e:
        logger.error(f"LibreOffice conversion failed: {e.stderr}")
        raise RuntimeError(f"LibreOffice conversion failed: {e.stderr}")
