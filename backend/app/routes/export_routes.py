
import csv
import io
import xml.etree.ElementTree as ET
from collections import defaultdict
from decimal import Decimal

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
        .order_by(Invoice.invoice_date.asc(), Invoice.id.asc())
        .all()
    )


def invoice_value(invoice, field):
    value = getattr(invoice, field, None)

    if value is None:
        return ""

    if hasattr(value, "isoformat"):
        return value.isoformat()

    return value


def money(value):
    """Convert database numeric values safely to Decimal."""
    if value is None:
        return Decimal("0.00")
    return Decimal(str(value)).quantize(Decimal("0.01"))


def format_money(value):
    return f"{money(value):.2f}"


def safe_text(value):
    """Return a non-empty string suitable for XML fields."""
    if value is None or str(value).strip() == "":
        return "Not Provided"
    return str(value).strip()


# --------------------------------------------------
# EXISTING CSV EXPORT
# --------------------------------------------------

@router.get("/invoices/export/csv")
def export_invoices_csv(
    client_id: int = Query(default=1, ge=1),
    db: Session = Depends(get_db),
):
    invoices = get_export_invoices(client_id, db)

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([label for label, field in EXPORT_FIELDS])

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


# --------------------------------------------------
# EXISTING EXCEL EXPORT
# --------------------------------------------------

@router.get("/invoices/export/excel")
def export_invoices_excel(
    client_id: int = Query(default=1, ge=1),
    db: Session = Depends(get_db),
):
    invoices = get_export_invoices(client_id, db)

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "GST Invoices"

    headers = [label for label, field in EXPORT_FIELDS]
    worksheet.append(headers)

    for invoice in invoices:
        worksheet.append([
            invoice_value(invoice, field)
            for label, field in EXPORT_FIELDS
        ])

    for cell in worksheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(
            fill_type="solid",
            fgColor="17365D",
        )
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
        )

    for row in worksheet.iter_rows(
        min_row=2,
        min_col=8,
        max_col=13,
    ):
        for cell in row:
            cell.number_format = '#,##0.00'

    for column_cells in worksheet.columns:
        column_letter = get_column_letter(
            column_cells[0].column
        )

        maximum_length = max(
            len(str(cell.value or ""))
            for cell in column_cells
        )

        worksheet.column_dimensions[column_letter].width = min(
            max(maximum_length + 3, 14),
            30,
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


# --------------------------------------------------
# TALLY XML PURCHASE VOUCHER EXPORT
# --------------------------------------------------

def add_ledger_entry(
    voucher,
    ledger_name,
    amount,
    is_deemed_positive,
):
    entry = ET.SubElement(
        voucher,
        "ALLLEDGERENTRIES.LIST",
    )

    ET.SubElement(entry, "LEDGERNAME").text = safe_text(
        ledger_name
    )
    ET.SubElement(entry, "ISDEEMEDPOSITIVE").text = (
        is_deemed_positive
    )
    ET.SubElement(entry, "AMOUNT").text = format_money(amount)


def build_tally_xml(invoices):
    envelope = ET.Element("ENVELOPE")

    header = ET.SubElement(envelope, "HEADER")
    ET.SubElement(header, "TALLYREQUEST").text = "Import Data"

    body = ET.SubElement(envelope, "BODY")
    import_data = ET.SubElement(body, "IMPORTDATA")

    request_desc = ET.SubElement(import_data, "REQUESTDESC")
    ET.SubElement(request_desc, "REPORTNAME").text = "Vouchers"

    static_variables = ET.SubElement(
        request_desc,
        "STATICVARIABLES",
    )
    ET.SubElement(
        static_variables,
        "SVCURRENTCOMPANY",
    ).text = "Your Company Name"

    request_data = ET.SubElement(import_data, "REQUESTDATA")

    for invoice in invoices:
        message = ET.SubElement(
            request_data,
            "TALLYMESSAGE",
        )

        voucher = ET.SubElement(
            message,
            "VOUCHER",
            VCHTYPE="Purchase",
            ACTION="Create",
        )

        invoice_date = invoice.invoice_date

        if invoice_date:
            date_value = invoice_date.strftime("%Y%m%d")
        else:
            date_value = ""

        taxable = money(invoice.taxable_value)
        cgst = money(invoice.cgst_amount)
        sgst = money(invoice.sgst_amount)
        igst = money(invoice.igst_amount)
        total = money(invoice.total_amount)

        supplier = safe_text(invoice.supplier_name)
        invoice_number = safe_text(invoice.invoice_number)

        ET.SubElement(voucher, "DATE").text = date_value
        ET.SubElement(voucher, "VOUCHERTYPENAME").text = "Purchase"
        ET.SubElement(voucher, "VOUCHERNUMBER").text = invoice_number
        ET.SubElement(voucher, "REFERENCE").text = invoice_number
        ET.SubElement(voucher, "PARTYLEDGERNAME").text = supplier
        ET.SubElement(voucher, "PERSISTEDVIEW").text = "Accounting Voucher View"
        ET.SubElement(voucher, "ISINVOICE").text = "Yes"
        ET.SubElement(voucher, "NARRATION").text = (
            f"Imported purchase invoice {invoice_number}"
        )

        # Purchase value (debit)
        add_ledger_entry(
            voucher,
            "Purchase",
            taxable,
            "Yes",
        )

        # GST input tax ledgers (debit)
        if cgst > 0:
            add_ledger_entry(
                voucher,
                "Input CGST",
                cgst,
                "Yes",
            )

        if sgst > 0:
            add_ledger_entry(
                voucher,
                "Input SGST",
                sgst,
                "Yes",
            )

        if igst > 0:
            add_ledger_entry(
                voucher,
                "Input IGST",
                igst,
                "Yes",
            )

        # Supplier amount (credit)
        add_ledger_entry(
            voucher,
            supplier,
            -total,
            "No",
        )

        # Preserve supplier GSTIN as an additional reference field.
        ET.SubElement(
            voucher,
            "PARTYGSTIN",
        ).text = safe_text(invoice.supplier_gstin)

    return ET.tostring(
        envelope,
        encoding="utf-8",
        xml_declaration=True,
    )


@router.get("/invoices/export/tally-xml")
def export_tally_xml(
    client_id: int = Query(default=1, ge=1),
    db: Session = Depends(get_db),
):
    invoices = get_export_invoices(client_id, db)

    xml_content = build_tally_xml(invoices)

    return StreamingResponse(
        iter([xml_content]),
        media_type="application/xml",
        headers={
            "Content-Disposition":
                'attachment; filename="tally_purchase_vouchers.xml"'
        },
    )


# --------------------------------------------------
# MONTHLY PURCHASE REGISTER CSV EXPORT
# --------------------------------------------------

@router.get("/invoices/export/purchase-register")
def export_monthly_purchase_register(
    client_id: int = Query(default=1, ge=1),
    db: Session = Depends(get_db),
):
    invoices = get_export_invoices(client_id, db)

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Record Type",
        "Month",
        "Invoice Number",
        "Invoice Date",
        "Supplier Name",
        "Supplier GSTIN",
        "Taxable Value",
        "CGST",
        "SGST",
        "IGST",
        "Total Tax",
        "Grand Total",
        "Review Status",
    ])

    monthly_totals = defaultdict(
        lambda: {
            "count": 0,
            "taxable": Decimal("0.00"),
            "cgst": Decimal("0.00"),
            "sgst": Decimal("0.00"),
            "igst": Decimal("0.00"),
            "tax": Decimal("0.00"),
            "total": Decimal("0.00"),
        }
    )

    for invoice in invoices:
        if invoice.invoice_date:
            month = invoice.invoice_date.strftime("%Y-%m")
            invoice_date = invoice.invoice_date.isoformat()
        else:
            month = "Date Not Available"
            invoice_date = ""

        taxable = money(invoice.taxable_value)
        cgst = money(invoice.cgst_amount)
        sgst = money(invoice.sgst_amount)
        igst = money(invoice.igst_amount)
        tax = money(invoice.total_tax)
        total = money(invoice.total_amount)

        writer.writerow([
            "INVOICE",
            month,
            invoice.invoice_number,
            invoice_date,
            invoice.supplier_name,
            invoice.supplier_gstin,
            format_money(taxable),
            format_money(cgst),
            format_money(sgst),
            format_money(igst),
            format_money(tax),
            format_money(total),
            invoice.review_status,
        ])

        summary = monthly_totals[month]
        summary["count"] += 1
        summary["taxable"] += taxable
        summary["cgst"] += cgst
        summary["sgst"] += sgst
        summary["igst"] += igst
        summary["tax"] += tax
        summary["total"] += total

    # Add a monthly summary row after the invoice rows.
    for month in sorted(monthly_totals):
        summary = monthly_totals[month]

        writer.writerow([
            "MONTHLY TOTAL",
            month,
            f'{summary["count"]} invoices',
            "",
            "",
            "",
            format_money(summary["taxable"]),
            format_money(summary["cgst"]),
            format_money(summary["sgst"]),
            format_money(summary["igst"]),
            format_money(summary["tax"]),
            format_money(summary["total"]),
            "",
        ])

    content = "\ufeff" + output.getvalue()

    return StreamingResponse(
        iter([content.encode("utf-8")]),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition":
                'attachment; filename="monthly_purchase_register.csv"'
        },
    )
