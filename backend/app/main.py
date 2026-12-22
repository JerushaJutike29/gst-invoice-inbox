
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app import models
from app.services.pdf_extractor import extract_invoice_data


# --------------------------------------------------
# DATABASE SETUP
# --------------------------------------------------

Base.metadata.create_all(bind=engine)


# --------------------------------------------------
# PROJECT AND UPLOAD FOLDERS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

UPLOAD_FOLDER = PROJECT_ROOT / "sample_data" / "uploads"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="GST Invoice Inbox",
    description="GST Invoice Management System for CA Firms",
    version="1.0.0"
)


# --------------------------------------------------
# CORS CONFIGURATION
# Allows React frontend to communicate with FastAPI
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# HOME ROUTE
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "Welcome to GST Invoice Inbox!",
        "status": "Application is running",
        "database": "Connected"
    }


# --------------------------------------------------
# HEALTH CHECK ROUTE
# --------------------------------------------------

@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


# --------------------------------------------------
# PDF INVOICE UPLOAD AND EXTRACTION ROUTE
# --------------------------------------------------

@app.post("/api/invoices/upload")
async def upload_invoice(file: UploadFile = File(...)):

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Please select a PDF file."
        )

    if Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is empty."
        )

    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="File size cannot exceed 10 MB."
        )

    if not content.startswith(b"%PDF"):
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid PDF."
        )

    # Generate a unique filename
    stored_filename = f"{uuid4().hex}.pdf"

    saved_path = UPLOAD_FOLDER / stored_filename

    try:
        # Save uploaded PDF
        saved_path.write_bytes(content)

        # Extract invoice information
        extracted_data = extract_invoice_data(
            str(saved_path)
        )

        return {
            "message": "Invoice uploaded and processed successfully.",
            "original_filename": file.filename,
            "stored_filename": stored_filename,
            "extracted_data": extracted_data
        }

    except Exception as error:

        # Delete incomplete upload if processing fails
        if saved_path.exists():
            saved_path.unlink()

        raise HTTPException(
            status_code=500,
            detail=f"Invoice processing failed: {str(error)}"
        ) from error

    finally:
        await file.close()
