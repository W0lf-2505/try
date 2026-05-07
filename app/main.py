import os
import uuid
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException, Request, status
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.exceptions import RequestValidationError
from starlette.background import BackgroundTask

from app.converter import convert_docx_to_pdf
from app.utils import get_temp_dir

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    for directory in [get_temp_dir("uploads"), get_temp_dir("output")]:
        Path(directory).mkdir(parents=True, exist_ok=True)
    logger.info("Temp directories initialized")
    yield


app = FastAPI(
    title="DOCX to PDF Converter API",
    description="A microservice for converting DOCX files to PDF using LibreOffice",
    version="1.0.0",
    lifespan=lifespan,
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    logger.error(f"Validation error: {errors}")
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": "Validation error", "errors": errors},
    )


@app.get("/health", response_class=PlainTextResponse)
async def health_check():
    return "OK"


def cleanup_files(*paths: Path):
    """Delete temp files after response is sent."""
    for path in paths:
        try:
            if path.exists():
                os.unlink(path)
                logger.info(f"Cleaned up: {path}")
        except Exception as e:
            logger.warning(f"Failed to cleanup {path}: {e}")


@app.post("/convert", response_class=FileResponse, status_code=status.HTTP_200_OK)
async def convert_docx_to_pdf_endpoint(
    file: UploadFile = File(..., description="DOCX file to convert"),
):
    """
    Convert a DOCX file to PDF.

    - Accepts a DOCX file via multipart/form-data
    - Returns the converted PDF file
    - Handles errors gracefully with appropriate HTTP status codes
    """
    if not file.filename or not file.filename.lower().endswith(".docx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Only .docx files are accepted.",
        )

    file_id = str(uuid.uuid4())
    input_path = get_temp_dir("uploads") / f"{file_id}.docx"
    output_path = get_temp_dir("output") / f"{file_id}.pdf"
    original_stem = Path(file.filename).stem
    output_filename = f"{original_stem}.pdf"

    try:
        # Save uploaded file in chunks
        logger.info(f"Saving uploaded file: {file.filename} to {input_path}")
        with open(input_path, "wb") as f:
            while chunk := await file.read(1024 * 1024):  # 1 MB chunks
                f.write(chunk)

        # Convert — file_id is passed for isolated LibreOffice profile
        logger.info(f"Converting {input_path} to PDF")
        convert_docx_to_pdf(input_path, output_path, file_id)

        # Verify output (converter raises on failure, but double-check)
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

        logger.info(f"Returning PDF: {output_path}")
        return FileResponse(
            path=output_path,
            filename=output_filename,
            media_type="application/pdf",
            # Cleanup runs AFTER the file is fully streamed to the client
            background=BackgroundTask(cleanup_files, input_path, output_path),
            headers={
                "Content-Disposition": f'attachment; filename="{output_filename}"',
                "X-File-ID": file_id,
            },
        )

    except HTTPException:
        cleanup_files(input_path, output_path)
        raise
    except Exception as e:
        cleanup_files(input_path, output_path)
        logger.error(f"Conversion error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Conversion failed: {str(e)}",
        )


@app.get("/debug/files")
async def debug_files():
    uploads = list(get_temp_dir("uploads").glob("*"))
    output = list(get_temp_dir("output").glob("*"))
    return {
        "uploads": [str(f) for f in uploads],
        "output": [str(f) for f in output],
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)