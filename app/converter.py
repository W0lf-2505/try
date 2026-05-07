import subprocess
import logging
import shutil
from pathlib import Path

logger = logging.getLogger(__name__)


def convert_docx_to_pdf(input_path: Path, output_path: Path, file_id: str) -> None:
    """
    Convert a DOCX file to PDF using LibreOffice headless.

    Args:
        input_path: Path to the input DOCX file
        output_path: Path where the PDF output should be saved
        file_id: Unique ID for this conversion (used to isolate LibreOffice profile)

    Raises:
        FileNotFoundError: If LibreOffice is not found or output not produced
        TimeoutError: If conversion exceeds 60 seconds
        RuntimeError: If LibreOffice returns a non-zero exit code
        ValueError: If the produced PDF is empty
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    lo_profile = Path(f"/tmp/lo_profile/{file_id}")
    lo_profile.mkdir(parents=True, exist_ok=True)

    cmd = [
        "libreoffice",
        "--headless",
        f"-env:UserInstallation=file://{lo_profile}",
        "--convert-to", "pdf",
        "--outdir", str(output_path.parent),
        str(input_path),
    ]

    logger.info(f"Running LibreOffice command: {' '.join(cmd)}")

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60,
        )

        logger.info(f"LibreOffice stdout: {result.stdout}")
        if result.stderr:
            logger.warning(f"LibreOffice stderr: {result.stderr}")

        if result.returncode != 0:
            raise RuntimeError(
                f"LibreOffice exited with code {result.returncode}: {result.stderr}"
            )

        # LibreOffice always names the output after the input stem
        libreoffice_output = output_path.parent / f"{input_path.stem}.pdf"

        if not libreoffice_output.exists():
            raise FileNotFoundError(
                f"LibreOffice did not produce expected output at {libreoffice_output}. "
                f"stdout: {result.stdout} | stderr: {result.stderr}"
            )

        if libreoffice_output.stat().st_size == 0:
            raise ValueError(f"Produced PDF is empty: {libreoffice_output}")

        if libreoffice_output != output_path:
            shutil.move(str(libreoffice_output), str(output_path))

        logger.info(f"Conversion successful: {input_path} -> {output_path}")

    except subprocess.TimeoutExpired:
        logger.error(f"Conversion timed out for {input_path}")
        raise TimeoutError(f"Conversion exceeded 60 seconds for {input_path}")
    except (FileNotFoundError, ValueError, RuntimeError):
        raise
    except Exception as e:
        logger.error(f"Unexpected error during conversion: {e}")
        raise RuntimeError(f"Unexpected conversion error: {e}") from e
    finally:
        # Always clean up the profile dir, even on failure
        try:
            shutil.rmtree(lo_profile, ignore_errors=True)
            logger.info(f"Cleaned up LibreOffice profile: {lo_profile}")
        except Exception as e:
            logger.warning(f"Failed to cleanup LO profile {lo_profile}: {e}")