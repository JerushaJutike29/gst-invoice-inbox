# GST Invoice Inbox

A GST Invoice Management System designed for Chartered Accountant (CA) firms to extract, validate, review, and export invoice information.

## 1. Project Overview

GST Invoice Inbox helps CA firms manage invoice documents digitally. Users can upload PDF and image invoices, extract invoice information, identify validation issues, review invoice records, and export invoice data.

## 2. Project Objectives

- Simplify invoice data extraction.
- Reduce manual invoice entry.
- Validate important GST invoice fields.
- Identify duplicate invoices and calculation mismatches.
- Provide an invoice review interface.
- Export invoice records into CSV and Excel formats.

## 3. Main Features

### Invoice Upload
- Supports PDF, JPG, JPEG, and PNG files.
- Maximum upload size: 10 MB.
- Validates file extensions and file contents.
- Generates unique filenames for uploaded documents.

### Data Extraction
- Extracts invoice information from PDF and image documents.
- Supports supplier and buyer details.
- Extracts invoice number and date.
- Extracts taxable values and GST amounts.

### GST Validation
- Checks GST-related invoice information.
- Identifies GSTIN checksum issues.
- Checks tax split mismatches.
- Checks invoice total mismatches.
- Identifies duplicate invoices.
- Displays validation findings for review.

### Invoice Management
- Displays invoice records.
- Supports searching and filtering.
- Allows invoice details to be edited.
- Allows invoices to be marked as reviewed.
- Supports resolving validation findings.

### Export
- Exports invoice records as CSV.
- Exports invoice records as Excel workbooks.

## 4. Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, JavaScript, CSS |
| Backend | Python, FastAPI |
| Database | SQLite |
| ORM | SQLAlchemy |
| PDF Processing | PyMuPDF |
| Image Processing | Pillow |
| OCR | Tesseract, pytesseract |
| Excel Export | openpyxl |
| PDF Generation | ReportLab |
| API Testing | Pytest |
| API Documentation | Swagger UI |

## 5. Project Structure

```text
GST-Invoice-Box/
|
|-- backend/
|   |-- app/
|   |   |-- models/
|   |   |-- routes/
|   |   |-- services/
|   |   |-- main.py
|   |   |-- database.py
|   |
|   |-- tests/
|   |-- requirements.txt
|
|-- frontend/
|   |-- src/
|   |-- public/
|   |-- package.json
|
|-- sample_data/
|   |-- pdf_invoices/
|   |-- image_invoices/
|   |-- generated_data/
|   |-- uploads/
|
|-- docs/
|   |-- screenshots/
|
|-- gst_invoice_box.db
|-- README.md
```

## 6. Installation and Setup

### Prerequisites

- Python 3.12
- Node.js and npm
- Git

### Backend Setup

Open PowerShell in the project directory.

Create and activate the virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r backend/requirements.txt
```

Start the backend:

```powershell
python -m uvicorn app.main:app --app-dir backend --reload
```

Backend URL:

http://127.0.0.1:8000

API documentation:

http://127.0.0.1:8000/docs

### Frontend Setup

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend URL:

http://localhost:5173/

## 7. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Application welcome |
| GET | /health | Health check |
| POST | /api/invoices/upload | Upload and process invoice |
| GET | /api/invoices | Retrieve invoice records |
| GET | /api/invoices/{invoice_id} | View invoice details |
| PUT | /api/invoices/{invoice_id} | Update invoice |
| PUT | /api/invoices/{invoice_id}/review | Mark invoice as reviewed |
| PUT | /api/validations/{validation_id}/resolve | Resolve validation finding |
| GET | /api/invoices/export/csv | Export CSV |
| GET | /api/invoices/export/excel | Export Excel |

## 8. Testing

Automated API tests were implemented using Pytest.

The following eight tests passed:

1. Health endpoint.
2. Root endpoint.
3. Invoice list endpoint.
4. Invoice list limit.
5. Invoice details endpoint.
6. Invoice not found.
7. CSV export.
8. Excel export.

Final automated test result:

**8 passed, 0 failed.**

Additional manual testing covered:

- Successful PDF invoice upload.
- Invoice extraction.
- Invoice editing.
- Invoice review.
- CSV and Excel exports.
- Valid client ID.
- Invalid client ID.
- Unsupported file format.

## 9. Security Measures

- Restricts uploads to supported file extensions.
- Enforces a 10 MB upload limit.
- Checks PDF signatures.
- Verifies uploaded image content.
- Generates unique uploaded filenames.
- Checks that the selected client exists and is active.
- Returns generic messages for unexpected server errors and logs internal details.

Note: Client existence validation is implemented, but full user authentication and multi-client authorization are not yet implemented.

## 10. Future Enhancements

- User authentication and role-based access control.
- Complete multi-client data isolation.
- Advanced GST compliance checks.
- Improved OCR accuracy.
- Dashboard analytics and reporting.
- Cloud deployment and secure document storage.

## 11. Conclusion

GST Invoice Inbox provides a digital workflow for invoice uploading, data extraction, GST validation, invoice review, and exporting.

The application combines a React frontend, FastAPI backend, and SQLite database to support invoice management for CA firms.

The project demonstrates practical implementation of document processing, API development, database management, validation, and automated testing.

---

**Project:** GST Invoice Inbox  
**Purpose:** GST Invoice Management for CA Firms  
**Repository:** https://github.com/JerushaJutike29/gst-invoice-inbox
