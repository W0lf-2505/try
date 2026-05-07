import os
import uuid
import logging
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, HTTPException, Request, status
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.exceptions import RequestValidationError
from fastapi.responses import PlainTextResponse

from app.converter import convert_docx_to_pdf
from app.utils import get_temp_dir

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="DOCX to PDF Converter API",
    description="A microservice for converting DOCX files to PDF using LibreOffice",
    version="1.0.0",
)

# Create temp directories on startup
@app.on_event("startup")
async def startup_event():
    """Ensure temp directories exist on startup."""
    for directory in [get_temp_dir("uploads"), get_temp_dir("output")]:
        Path(directory).mkdir(parents=True, exist_ok=True)
    logger.info("Temp directories initialized")


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation exceptions."""
    errors = exc.errors()
    logger.error(f"Validation error: {errors}")
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": "Validation error", "errors": errors},
    )


@app.get("/health", response_class=PlainTextResponse)
async def health_check():
    """Health check endpoint."""
    return "OK"


@app.post("/convert", response_class=FileResponse, status_code=status.HTTP_200_OK)
async def convert_docx_to_pdf_endpoint(
    file: UploadFile = File(..., description="DOCX file to convert")
):
    """
    Convert a DOCX file to PDF.
    
    - Accepts a DOCX file via multipart/form-data
    - Returns the converted PDF file
    - Handles errors gracefully with appropriate HTTP status codes
    """
    # Validate file extension
    if not file.filename or not file.filename.lower().endswith(".docx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Only .docx files are accepted.",
        )
    
    # Generate unique filenames
    file_id = str(uuid.uuid4())
    input_path = get_temp_dir("uploads") / f"{file_id}.docx"
    output_path = get_temp_dir("output") / f"{file_id}.pdf"
    
    try:
        # Save uploaded file
        logger.info(f"Saving uploaded file: {file.filename} to {input_path}")
        with open(input_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Convert file
        logger.info(f"Converting {input_path} to PDF")
        convert_docx_to_pdf(input_path, output_path)
        
        # Verify output file exists and has content
        if not output_path.exists():
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Conversion failed: PDF file was not created.",
            )
        
        if output_path.stat().st_size == 0:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Conversion failed: PDF file is empty.",
            )
        
        # Return PDF file
        logger.info(f"Returning PDF: {output_path}")
        return FileResponse(
            path=output_path,
            filename=f"{file_id}.pdf",
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename={file_id}.pdf",
                "X-File-ID": file_id,
            },
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Conversion error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Conversion failed: {str(e)}",
        )
    finally:
        # Cleanup temp files
        try:
            if input_path.exists():
                os.unlink(input_path)
                logger.info(f"Cleaned up input file: {input_path}")
        except Exception as e:
            logger.warning(f"Failed to cleanup input file {input_path}: {str(e)}")
        
        try:
            if output_path.exists():
                os.unlink(output_path)
                logger.info(f"Cleaned up output file: {output_path}")
        except Exception as e:
            logger.warning(f"Failed to cleanup output file {output_path}: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
