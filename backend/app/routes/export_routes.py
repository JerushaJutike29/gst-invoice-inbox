
import csv
import io

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from app.database import get_db
from app.models.invoice import Invoice


router = APIRouter(prefix="/api", tags=["Invoice Export"])


EXPORT_FIELDS = [
    ("Invoice ID", "id"),
    ("Supplier Name", "supplier_name"),
    ("Supplier GSTIN", "supplier_gstin"),
    ("Buyer Name", "buyer_name"),
    ("Buyer GSTIN", "buyer_gstin"),
    ("Invoice Number", "invoice_number"),
    ("Invoice Date", "invoice_date"),
    ("Taxable Value", "taxable_value"),
    ("CGST", "cgst_amount"),
    ("SGST", "sgst_amount"),
    ("IGST", "igst_amount"),
    ("Total Tax", "total_tax"),
    ("Grand Total", "total_amount"),
    ("Extraction Status", "extraction_status"),
    ("Review Status", "review_status"),
]


def get_export_invoices(client_id: int, db: Session):
    return (
        db.query(Invoice)
        .filter(Invoice.client_id == client_id)
        .order_by(Invoice.id.asc())
        .all()
    )


def invoice_value(invoice, field):
    value = getattr(invoice, field, None)

    if value is None:
        return ""

    if hasattr(value, "isoformat"):
        return value.isoformat()

    return value


@router.get("/invoices/export/csv")
def export_invoices_csv(
    client_id: int = Query(default=1, ge=1),
    db: Session = Depends(get_db),
):
    invoices = get_export_invoices(client_id, db)

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        label for label, field in EXPORT_FIELDS
    ])

    for invoice in invoices:
        writer.writerow([
            invoice_value(invoice, field)
            for label, field in EXPORT_FIELDS
        ])

    content = "\ufeff" + output.getvalue()

    return StreamingResponse(
        iter([content.encode("utf-8")]),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition":
                'attachment; filename="gst_invoices.csv"'
        },
    )


@router.get("/invoices/export/excel")
def export_invoices_excel(
    client_id: int = Query(default=1, ge=1),
    db: Session = Depends(get_db),
):
    invoices = get_export_invoices(client_id, db)

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "GST Invoices"

    headers = [
        label for label, field in EXPORT_FIELDS
    ]

    worksheet.append(headers)

    for invoice in invoices:
        worksheet.append([
            invoice_value(invoice, field)
            for label, field in EXPORT_FIELDS
        ])

    # Header styling
    for cell in worksheet[1]:
        cell.font = Font(
            bold=True,
            color="FFFFFF"
        )

        cell.fill = PatternFill(
            fill_type="solid",
            fgColor="17365D"
        )

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center"
        )

    # Financial number formatting
    for row in worksheet.iter_rows(
        min_row=2,
        min_col=8,
        max_col=13
    ):
        for cell in row:
            cell.number_format = '#,##0.00'

    # Automatic column widths
    for column_cells in worksheet.columns:
        column_letter = get_column_letter(
            column_cells[0].column
        )

        maximum_length = max(
            len(str(cell.value or ""))
            for cell in column_cells
        )

        worksheet.column_dimensions[
            column_letter
        ].width = min(
            max(maximum_length + 3, 14),
            30
        )

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions
    worksheet.row_dimensions[1].height = 25

    output = io.BytesIO()
    workbook.save(output)
    output.seek(0)

    return StreamingResponse(
        output,
        media_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        headers={
            "Content-Disposition":
                'attachment; filename="gst_invoices.xlsx"'
        },
    )
