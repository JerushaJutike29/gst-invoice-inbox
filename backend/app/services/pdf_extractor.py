
import re
from pathlib import Path
from datetime import date
from decimal import Decimal, InvalidOperation

import pymupdf


def gstin_checksum_is_valid(gstin: str) -> bool:
    """
    Validate the structure and checksum of a GSTIN-shaped identifier.
    This is a technical checksum check, not proof of GST registration.
    """
    if not gstin or not re.fullmatch(r"[0-9A-Z]{15}", gstin):
        return False

    chars = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    first_14 = gstin[:14]

    factor = 2
    total = 0

    for char in reversed(first_14):
        code = int(char) if char.isdigit() else ord(char) - ord("A") + 10
        product = code * factor
        total += product // 36 + product % 36
        factor = 1 if factor == 2 else 2

    expected = chars[(36 - (total % 36)) % 36]
    return gstin[-1] == expected


def extract_invoice_data(pdf_path: str) -> dict:
    """
    Extract structured information from a text-based GST invoice PDF.
    """

    path = Path(pdf_path)

    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    document = pymupdf.open(str(path))

    try:
        text = "\n".join(page.get_text() for page in document)
    finally:
        document.close()

    lines = [line.strip() for line in text.splitlines() if line.strip()]

    def find_value(pattern, default=None):
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        return match.group(1).strip() if match else default

    def find_amount(label, default=0.0):
        pattern = (
            rf"{re.escape(label)}\s*[:\n]?\s*"
            rf"(?:Rs\.?\s*)?([\d,]+(?:\.\d{{1,2}})?)"
        )
        value = find_value(pattern)

        if value is None:
            return default

        return float(value.replace(",", ""))

    def find_table_details():
        details = {
            "product": None,
            "hsn_sac_code": None,
            "quantity": None,
            "rate": None,
            "taxable_value": 0.0
        }

        try:
            index = next(
                i for i, line in enumerate(lines)
                if line.lower() == "taxable"
            )

            values = lines[index + 1:index + 7]

            if len(values) >= 5:
                details["product"] = values[0]
                details["hsn_sac_code"] = values[1]

                try:
                    details["quantity"] = float(values[2])
                except ValueError:
                    pass

                rate_match = re.search(
                    r"([\d,]+(?:\.\d{1,2})?)",
                    values[3]
                )

                taxable_match = re.search(
                    r"([\d,]+(?:\.\d{1,2})?)",
                    values[4]
                )

                if rate_match:
                    details["rate"] = float(
                        rate_match.group(1).replace(",", "")
                    )

                if taxable_match:
                    details["taxable_value"] = float(
                        taxable_match.group(1).replace(",", "")
                    )

        except (StopIteration, IndexError):
            pass

        return details

    table = find_table_details()

    supplier_gstin = find_value(
        r"Supplier GSTIN:\s*([A-Z0-9]{15})"
    )

    buyer_gstin = find_value(
        r"Buyer GSTIN:\s*([A-Z0-9]{15})"
    )

    invoice_date = find_value(
        r"Invoice Date:\s*(\d{4}-\d{2}-\d{2})"
    )

    if invoice_date:
        try:
            date.fromisoformat(invoice_date)
        except ValueError:
            invoice_date = None

    gst_rate = find_value(
        r"GST Rate\s*\n\s*(\d+(?:\.\d+)?)%"
    )

    invoice_data = {
        "supplier_name": find_value(r"Supplier:\s*([^\n]+)"),
        "supplier_gstin": supplier_gstin,
        "buyer_name": find_value(r"Buyer:\s*([^\n]+)"),
        "buyer_gstin": buyer_gstin,
        "invoice_number": find_value(
            r"Invoice Number:\s*([^\n]+)"
        ),
        "invoice_date": invoice_date,
        "product": table["product"],
        "hsn_sac_code": table["hsn_sac_code"],
        "quantity": table["quantity"],
        "rate": table["rate"],
        "taxable_value": table["taxable_value"],
        "gst_rate": float(gst_rate) if gst_rate else None,
        "cgst_amount": find_amount("CGST"),
        "sgst_amount": find_amount("SGST"),
        "igst_amount": find_amount("IGST"),
        "total_tax": find_amount("Total Tax"),
        "total_amount": find_amount("GRAND TOTAL"),
        "raw_text": text
    }

    required_fields = [
        "supplier_name",
        "supplier_gstin",
        "buyer_name",
        "invoice_number",
        "invoice_date",
        "product",
        "hsn_sac_code",
        "quantity",
        "rate",
        "taxable_value",
        "gst_rate",
        "total_amount"
    ]

    missing_fields = [
        field for field in required_fields
        if invoice_data.get(field) is None
    ]

    invoice_data["missing_fields"] = missing_fields

    invoice_data["extraction_status"] = (
        "complete" if not missing_fields else "incomplete"
    )

    invoice_data["supplier_gstin_checksum_valid"] = (
        gstin_checksum_is_valid(supplier_gstin)
        if supplier_gstin else False
    )

    invoice_data["buyer_gstin_checksum_valid"] = (
        gstin_checksum_is_valid(buyer_gstin)
        if buyer_gstin else False
    )

    return invoice_data
