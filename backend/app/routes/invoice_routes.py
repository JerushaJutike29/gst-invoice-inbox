
from datetime import date
from decimal import Decimal, InvalidOperation

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.invoice import Invoice
from app.models.document import Document
from app.models.line_item import LineItem
from app.models.validation import ValidationResult
from app.models.audit_log import AuditLog


router = APIRouter(prefix="/api", tags=["Invoice Review"])


# Fields that a CA reviewer is allowed to edit.
class InvoiceUpdate(BaseModel):
    supplier_name: str | None = None
    supplier_gstin: str | None = None
    buyer_name: str | None = None
    buyer_gstin: str | None = None
    invoice_number: str | None = None
    invoice_date: date | None = None

    taxable_value: Decimal | None = Field(default=None, ge=0)
    cgst_amount: Decimal | None = Field(default=None, ge=0)
    sgst_amount: Decimal | None = Field(default=None, ge=0)
    igst_amount: Decimal | None = Field(default=None, ge=0)
    total_tax: Decimal | None = Field(default=None, ge=0)
    total_amount: Decimal | None = Field(default=None, ge=0)


def invoice_to_dict(invoice):
    return {
        "id": invoice.id,
        "client_id": invoice.client_id,
        "document_id": invoice.document_id,
        "supplier_name": invoice.supplier_name,
        "supplier_gstin": invoice.supplier_gstin,
        "buyer_name": invoice.buyer_name,
        "buyer_gstin": invoice.buyer_gstin,
        "invoice_number": invoice.invoice_number,
        "invoice_date": invoice.invoice_date,
        "taxable_value": invoice.taxable_value,
        "cgst_amount": invoice.cgst_amount,
        "sgst_amount": invoice.sgst_amount,
        "igst_amount": invoice.igst_amount,
        "total_tax": invoice.total_tax,
        "total_amount": invoice.total_amount,
        "extraction_status": invoice.extraction_status,
        "review_status": invoice.review_status,
        "created_at": invoice.created_at,
    }


def validation_to_dict(issue):
    return {
        "id": issue.id,
        "rule_code": issue.rule_code,
        "rule_name": issue.rule_name,
        "severity": issue.severity,
        "status": issue.status,
        "field_name": issue.field_name,
        "message": issue.message,
        "expected_value": issue.expected_value,
        "actual_value": issue.actual_value,
        "is_resolved": issue.is_resolved,
        "created_at": issue.created_at,
    }


# 1. List invoices for the review queue.
@router.get("/invoices")
def list_invoices(
    client_id: int = Query(default=1, ge=1),
    review_status: str | None = None,
    extraction_status: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    query = db.query(Invoice).filter(
        Invoice.client_id == client_id
    )

    if review_status:
        query = query.filter(
            Invoice.review_status == review_status
        )

    if extraction_status:
        query = query.filter(
            Invoice.extraction_status == extraction_status
        )

    invoices = query.order_by(
        Invoice.id.desc()
    ).limit(limit).all()

    results = []

    for invoice in invoices:
        issue_count = db.query(ValidationResult).filter(
            ValidationResult.invoice_id == invoice.id,
            ValidationResult.status == "failed",
            ValidationResult.is_resolved.is_(False),
        ).count()

        results.append({
            **invoice_to_dict(invoice),
            "unresolved_issue_count": issue_count,
        })

    return {
        "total": len(results),
        "client_id": client_id,
        "invoices": results,
    }


# 2. View an invoice with document, line item and validation details.
@router.get("/invoices/{invoice_id}")
def get_invoice_details(
    invoice_id: int,
    client_id: int = Query(default=1, ge=1),
    db: Session = Depends(get_db),
):
    invoice = db.query(Invoice).filter(
        Invoice.id == invoice_id,
        Invoice.client_id == client_id,
    ).first()

    if not invoice:
        raise HTTPException(
            status_code=404,
            detail="Invoice not found for this client.",
        )

    document = db.query(Document).filter(
        Document.id == invoice.document_id,
        Document.client_id == client_id,
    ).first()

    line_items = db.query(LineItem).filter(
        LineItem.invoice_id == invoice.id
    ).all()

    issues = db.query(ValidationResult).filter(
        ValidationResult.invoice_id == invoice.id
    ).order_by(ValidationResult.id.asc()).all()

    return {
        "invoice": invoice_to_dict(invoice),
        "document": {
            "id": document.id,
            "original_filename": document.original_filename,
            "file_type": document.file_type,
            "file_size": document.file_size,
            "status": document.status,
            "uploaded_at": document.uploaded_at,
        } if document else None,
        "line_items": [
            {
                "id": item.id,
                "description": item.description,
                "hsn_sac_code": item.hsn_sac_code,
                "quantity": item.quantity,
                "unit": item.unit,
                "rate": item.rate,
                "taxable_value": item.taxable_value,
                "gst_rate": item.gst_rate,
                "cgst_amount": item.cgst_amount,
                "sgst_amount": item.sgst_amount,
                "igst_amount": item.igst_amount,
                "total_amount": item.total_amount,
            }
            for item in line_items
        ],
        "validation_issues": [
            validation_to_dict(issue) for issue in issues
        ],
    }


# 3. Edit invoice information and record every change.
@router.put("/invoices/{invoice_id}")
def update_invoice(
    invoice_id: int,
    payload: InvoiceUpdate,
    client_id: int = Query(default=1, ge=1),
    db: Session = Depends(get_db),
):
    invoice = db.query(Invoice).filter(
        Invoice.id == invoice_id,
        Invoice.client_id == client_id,
    ).first()

    if not invoice:
        raise HTTPException(
            status_code=404,
            detail="Invoice not found for this client.",
        )

    changes = payload.model_dump(exclude_unset=True)

    if not changes:
        raise HTTPException(
            status_code=400,
            detail="No invoice fields were provided for updating.",
        )

    for field, new_value in changes.items():
        if new_value is None:
            continue

        if isinstance(new_value, str):
            new_value = new_value.strip()
            if not new_value:
                raise HTTPException(
                    status_code=400,
                    detail=f"{field} cannot be empty.",
                )

        old_value = getattr(invoice, field)

        if old_value != new_value:
            db.add(AuditLog(
                client_id=client_id,
                invoice_id=invoice.id,
                action="INVOICE_FIELD_UPDATED",
                entity_type="invoice",
                entity_id=invoice.id,
                field_name=field,
                old_value=str(old_value) if old_value is not None else None,
                new_value=str(new_value),
                description=f"Invoice field '{field}' was updated during manual review.",
            ))

            setattr(invoice, field, new_value)

    try:
        db.commit()
        db.refresh(invoice)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Unable to save invoice changes.",
        )

    return {
        "message": "Invoice updated successfully.",
        "invoice": invoice_to_dict(invoice),
    }


# 4. Mark an invoice as reviewed.
@router.put("/invoices/{invoice_id}/review")
def mark_invoice_reviewed(
    invoice_id: int,
    client_id: int = Query(default=1, ge=1),
    db: Session = Depends(get_db),
):
    invoice = db.query(Invoice).filter(
        Invoice.id == invoice_id,
        Invoice.client_id == client_id,
    ).first()

    if not invoice:
        raise HTTPException(
            status_code=404,
            detail="Invoice not found for this client.",
        )

    old_status = invoice.review_status

    if old_status != "reviewed":
        invoice.review_status = "reviewed"

        db.add(AuditLog(
            client_id=client_id,
            invoice_id=invoice.id,
            action="INVOICE_REVIEWED",
            entity_type="invoice",
            entity_id=invoice.id,
            field_name="review_status",
            old_value=old_status,
            new_value="reviewed",
            description="Invoice manually marked as reviewed.",
        ))

        db.commit()
        db.refresh(invoice)

    return {
        "message": "Invoice marked as reviewed.",
        "invoice_id": invoice.id,
        "review_status": invoice.review_status,
    }


# 5. Resolve a validation issue.
@router.put("/validations/{validation_id}/resolve")
def resolve_validation(
    validation_id: int,
    client_id: int = Query(default=1, ge=1),
    db: Session = Depends(get_db),
):
    issue = (
        db.query(ValidationResult)
        .join(Invoice, ValidationResult.invoice_id == Invoice.id)
        .filter(
            ValidationResult.id == validation_id,
            Invoice.client_id == client_id,
        )
        .first()
    )

    if not issue:
        raise HTTPException(
            status_code=404,
            detail="Validation issue not found for this client.",
        )

    if not issue.is_resolved:
        issue.is_resolved = True

        db.add(AuditLog(
            client_id=client_id,
            invoice_id=issue.invoice_id,
            action="VALIDATION_ISSUE_RESOLVED",
            entity_type="validation_result",
            entity_id=issue.id,
            field_name="is_resolved",
            old_value="False",
            new_value="True",
            description=f"Validation issue '{issue.rule_code}' marked as resolved.",
        ))

        db.commit()
        db.refresh(issue)

    return {
        "message": "Validation issue resolved.",
        "validation": validation_to_dict(issue),
    }
