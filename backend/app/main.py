
import logging
import os
import sys
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from uuid import uuid4
from io import BytesIO

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    HTTPException,
    Form
)

from fastapi.middleware.cors import CORSMiddleware

from PIL import Image, UnidentifiedImageError

from app.database import Base, engine, SessionLocal
from app import models

from app.services.invoice_processor import process_invoice_file

from app.routes.invoice_routes import router as invoice_router
from app.routes.export_routes import router as export_router


# --------------------------------------------------
# LOGGING
# --------------------------------------------------

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# --------------------------------------------------
# DATABASE SETUP
# --------------------------------------------------

Base.metadata.create_all(bind=engine)


# --------------------------------------------------
# PROJECT AND UPLOAD FOLDERS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

data_dir = os.environ.get("GST_INVOICE_DATA_DIR")

if data_dir:
    UPLOAD_FOLDER = Path(data_dir) / "uploads"
else:
    UPLOAD_FOLDER = PROJECT_ROOT / "sample_data" / "uploads"

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png"
}


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="GST Invoice Inbox",
    description=(
        "GST Invoice Management System for CA Firms. "
        "Upload, extract, validate and review invoices."
    ),
    version="1.0.0"
)


# --------------------------------------------------
# REGISTER API ROUTERS
# --------------------------------------------------

app.include_router(invoice_router)
app.include_router(export_router)


# --------------------------------------------------
# CORS CONFIGURATION
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def validate_client(client_id: int):
    db = SessionLocal()
    try:
        client = (
            db.query(models.Client)
            .filter(models.Client.id == client_id)
            .first()
        )

        if not client:
            raise HTTPException(
                status_code=404,
                detail="Client not found."
            )

        if not client.is_active:
            raise HTTPException(
                status_code=403,
                detail="This client account is inactive."
            )

    finally:
        db.close()


# --------------------------------------------------
# FILE VALIDATION
# --------------------------------------------------

def validate_uploaded_file(
    filename: str,
    content: bytes
) -> str:

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=(
                "Unsupported file format. "
                "Upload PDF, JPG, JPEG or PNG files."
            )
        )

    if not content:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is empty."
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size cannot exceed 10 MB."
        )

    if extension == ".pdf":

        if not content.startswith(b"%PDF"):
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is not a valid PDF."
            )

    else:

        try:
            with Image.open(BytesIO(content)) as image:
                image.verify()

        except (
            UnidentifiedImageError,
            OSError,
            ValueError
        ) as error:

            raise HTTPException(
                status_code=400,
                detail="The uploaded file is not a valid image."
            ) from error

    return extension


# --------------------------------------------------
# PDF AND IMAGE INVOICE UPLOAD
# --------------------------------------------------

@app.post("/api/invoices/upload")
async def upload_invoice(
    file: UploadFile = File(...),
    client_id: int = Form(1)
):

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Please select an invoice file."
        )

    saved_path = None

    try:

        # Validate client before processing upload
        validate_client(client_id)

        # Read only up to 10 MB + 1 byte
        content = await file.read(MAX_FILE_SIZE + 1)

        extension = validate_uploaded_file(
            file.filename,
            content
        )

        stored_filename = f"{uuid4().hex}{extension}"

        saved_path = UPLOAD_FOLDER / stored_filename

        saved_path.write_bytes(content)

        processing_result = process_invoice_file(
            file_path=str(saved_path),
            client_id=client_id,
            original_filename=file.filename
        )

        return {
            "message": (
                "Invoice uploaded and processed successfully."
            ),
            "original_filename": file.filename,
            "stored_filename": stored_filename,
            "file_type": extension.replace(".", ""),
            "extracted_data": processing_result.get(
                "extracted_data"
            ),
            "processing_result": {
                key: value
                for key, value in processing_result.items()
                if key != "extracted_data"
            }
        }

    except HTTPException:

        if saved_path and saved_path.exists():
            saved_path.unlink()

        raise

    except ValueError:

        if saved_path and saved_path.exists():
            saved_path.unlink()

        logger.exception("Invoice processing validation error")

        raise HTTPException(
            status_code=400,
            detail="The invoice could not be processed. Please check the file."
        )

    except Exception:

        if saved_path and saved_path.exists():
            saved_path.unlink()

        logger.exception("Unexpected invoice processing error")

        raise HTTPException(
            status_code=500,
            detail="An internal error occurred while processing the invoice."
        )

    finally:
        await file.close()


# --------------------------------------------------
# FRONTEND STATIC FILES
# --------------------------------------------------

if getattr(sys, "frozen", False):
    FRONTEND_DIST = Path(sys._MEIPASS) / "frontend_dist"
else:
    FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"

if FRONTEND_DIST.exists():
    assets_folder = FRONTEND_DIST / "assets"

    if assets_folder.exists():
        app.mount(
            "/assets",
            StaticFiles(directory=str(assets_folder)),
            name="assets"
        )

    @app.get("/", include_in_schema=False)
    async def frontend_home():
        return FileResponse(FRONTEND_DIST / "index.html")

    @app.get("/{frontend_path:path}", include_in_schema=False)
    async def frontend_fallback(frontend_path: str):
        requested_file = FRONTEND_DIST / frontend_path

        if requested_file.is_file():
            return FileResponse(requested_file)

        return FileResponse(FRONTEND_DIST / "index.html")
