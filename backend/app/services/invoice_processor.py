
from pathlib import Path
from datetime import date
from decimal import Decimal

from app.database import SessionLocal
from app.models.client import Client
from app.models.document import Document
from app.models.invoice import Invoice
from app.models.line_item import LineItem
from app.models.validation import ValidationResult
from app.models.audit_log import AuditLog

from app.services.pdf_extractor import extract_invoice_data
from app.services.ocr_extractor import extract_invoice_data_from_image
from app.services.gst_validator import validate_invoice


def extract_data_by_file_type(path: Path) -> dict:
    """Select the correct extraction method based on file extension."""

    extension = path.suffix.lower()

    if extension == ".pdf":
        return extract_invoice_data(str(path))

    if extension in [".jpg", ".jpeg", ".png"]:
        return extract_invoice_data_from_image(str(path))

    raise ValueError(f"Unsupported invoice format: {extension}")


def decimal_value(value, default="0"):
    """Safely convert a database financial value to Decimal."""
    if value is None or value == "":
        return Decimal(default)

    return Decimal(str(value))


def process_invoice_file(
    file_path: str,
    client_id: int,
    original_filename: str
) -> dict:
    """
    Extract, validate and save a PDF or image invoice.

    Missing extracted financial values are flagged for review.
    The existing database schema is preserved.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Invoice file not found: {file_path}"
        )

    db = SessionLocal()

    try:
        # 1. Confirm that the client exists and is active.
        client = db.query(Client).filter(
            Client.id == client_id,
            Client.is_active.is_(True)
        ).first()

        if not client:
            raise ValueError("Active client not found.")

        # 2. Extract invoice information.
        extracted = extract_data_by_file_type(path)

        # 3. Save uploaded document record.
        document = Document(
            client_id=client_id,
            original_filename=original_filename,
            stored_filename=path.name,
            file_path=str(path.resolve()),
            file_type=path.suffix.lower().replace(".", ""),
            file_size=path.stat().st_size,
            status="processed"
        )

        db.add(document)
        db.flush()

        # 4. Check fields required by the Invoice database model.
        required_for_storage = [
            "supplier_gstin",
            "invoice_number",
            "invoice_date"
        ]

        missing_for_storage = [
            field
            for field in required_for_storage
            if not extracted.get(field)
        ]

        if missing_for_storage:
            document.status = "extraction_incomplete"

            db.add(AuditLog(
                client_id=client_id,
                action="INVOICE_EXTRACTION_INCOMPLETE",
                entity_type="document",
                entity_id=document.id,
                description=(
                    "Invoice document saved, but an invoice record "
                    "could not be created. Missing fields: "
                    f"{', '.join(missing_for_storage)}"
                )
            ))

            db.commit()

            return {
                "document_id": document.id,
                "invoice_id": None,
                "extraction_status": "incomplete",
                "missing_fields": missing_for_storage,
                "validation_issue_count": 0,
                "validation_issues": [],
                "duplicate_detected": False,
                "extracted_data": extracted
            }

        # 5. Validate extracted invoice information.
        validation_issues = validate_invoice(extracted)

        # 6. Determine whether extraction needs manual review.
        issue_codes = {
            issue["rule_code"]
            for issue in validation_issues
        }

        missing_value_codes = {
            "MISSING_FIELD",
            "GST_COMPONENTS_MISSING"
        }

        if (
            extracted.get("extraction_status") != "complete"
            or bool(issue_codes.intersection(missing_value_codes))
        ):
            processed_extraction_status = "incomplete"
        else:
            processed_extraction_status = "complete"

        
        # 7. Check for duplicate invoices within the same client.
        existing = db.query(Invoice).filter(
            Invoice.client_id == client_id,
            Invoice.supplier_gstin == extracted["supplier_gstin"],
            Invoice.invoice_number == extracted["invoice_number"]
        ).order_by(Invoice.id.asc()).first()

        duplicate_detected = existing is not None

        if duplicate_detected:
            duplicate_issue = {
                "rule_code": "DUPLICATE_INVOICE",
                "rule_name": "Duplicate invoice detection",
                "severity": "high",
                "status": "failed",
                "field_name": "invoice_number",
                "message": (
                    "Duplicate upload blocked. An invoice with the "
                    "same supplier GSTIN and invoice number already "
                    "exists for this client."
                ),
                "expected_value": (
                    "Unique supplier GSTIN and invoice number"
                ),
                "actual_value": extracted["invoice_number"]
            }

            document.status = "duplicate"

            db.add(ValidationResult(
                invoice_id=existing.id,
                rule_code=duplicate_issue["rule_code"],
                rule_name=duplicate_issue["rule_name"],
                severity=duplicate_issue["severity"],
                status=duplicate_issue["status"],
                field_name=duplicate_issue["field_name"],
                message=duplicate_issue["message"],
                expected_value=duplicate_issue["expected_value"],
                actual_value=duplicate_issue["actual_value"],
                is_resolved=False
            ))

            db.add(AuditLog(
                client_id=client_id,
                invoice_id=existing.id,
                action="DUPLICATE_INVOICE_BLOCKED",
                entity_type="document",
                entity_id=document.id,
                description=(
                    f"Duplicate upload blocked for invoice "
                    f"{extracted['invoice_number']}. "
                    f"Original invoice ID: {existing.id}."
                )
            ))

            db.commit()

            return {
                "document_id": document.id,
                "invoice_id": existing.id,
                "invoice_number": existing.invoice_number,
                "extraction_status": existing.extraction_status,
                "review_status": existing.review_status,
                "validation_issue_count": 1,
                "validation_issues": [duplicate_issue],
                "duplicate_detected": True,
                "extracted_data": extracted
            }

        # 8. Create invoice database record.
        # The database currently requires non-null financial values.
        # Missing OCR amounts are stored as zero, but validation
        # findings and extraction status flag them for manual review.
        invoice = Invoice(
            client_id=client_id,
            document_id=document.id,
            supplier_name=extracted.get("supplier_name"),
            supplier_gstin=extracted["supplier_gstin"],
            buyer_name=extracted.get("buyer_name"),
            buyer_gstin=extracted.get("buyer_gstin"),
            invoice_number=extracted["invoice_number"],
            invoice_date=date.fromisoformat(
                extracted["invoice_date"]
            ),
            taxable_value=decimal_value(
                extracted.get("taxable_value")
            ),
            cgst_amount=decimal_value(
                extracted.get("cgst_amount")
            ),
            sgst_amount=decimal_value(
                extracted.get("sgst_amount")
            ),
            igst_amount=decimal_value(
                extracted.get("igst_amount")
            ),
            total_tax=decimal_value(
                extracted.get("total_tax")
            ),
            total_amount=decimal_value(
                extracted.get("total_amount")
            ),
            extraction_status=processed_extraction_status,
            review_status="pending"
        )

        db.add(invoice)
        db.flush()

        # 9. Save product line item when available.
        if extracted.get("product"):
            line_item = LineItem(
                invoice_id=invoice.id,
                description=extracted["product"],
                hsn_sac_code=extracted.get("hsn_sac_code"),
                quantity=decimal_value(
                    extracted.get("quantity"), "1"
                ),
                rate=decimal_value(
                    extracted.get("rate")
                ),
                taxable_value=decimal_value(
                    extracted.get("taxable_value")
                ),
                gst_rate=decimal_value(
                    extracted.get("gst_rate")
                ),
                cgst_amount=decimal_value(
                    extracted.get("cgst_amount")
                ),
                sgst_amount=decimal_value(
                    extracted.get("sgst_amount")
                ),
                igst_amount=decimal_value(
                    extracted.get("igst_amount")
                ),
                total_amount=decimal_value(
                    extracted.get("total_amount")
                )
            )

            db.add(line_item)

        # 10. Save validation findings.
        for issue in validation_issues:
            db.add(ValidationResult(
                invoice_id=invoice.id,
                rule_code=issue["rule_code"],
                rule_name=issue["rule_name"],
                severity=issue["severity"],
                status=issue["status"],
                field_name=issue.get("field_name"),
                message=issue["message"],
                expected_value=issue.get("expected_value"),
                actual_value=issue.get("actual_value"),
                is_resolved=False
            ))

        # 11. Record processing in audit log.
        db.add(AuditLog(
            client_id=client_id,
            invoice_id=invoice.id,
            action="INVOICE_PROCESSED",
            entity_type="invoice",
            entity_id=invoice.id,
            description=(
                f"Invoice {invoice.invoice_number} processed. "
                f"Extraction status: {invoice.extraction_status}. "
                f"{len(validation_issues)} validation finding(s)."
            )
        ))

        db.commit()

        return {
            "document_id": document.id,
            "invoice_id": invoice.id,
            "invoice_number": invoice.invoice_number,
            "extraction_status": invoice.extraction_status,
            "review_status": invoice.review_status,
            "validation_issue_count": len(validation_issues),
            "validation_issues": validation_issues,
            "duplicate_detected": duplicate_detected,
            "extracted_data": extracted
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
