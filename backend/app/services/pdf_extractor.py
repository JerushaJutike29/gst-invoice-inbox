
import re
from pathlib import Path

import pymupdf


def extract_invoice_data(pdf_path: str) -> dict:
    """
    Extract structured invoice information from a text-based PDF.
    """

    path = Path(pdf_path)

    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    document = pymupdf.open(str(path))

    try:
        text = "\n".join(page.get_text() for page in document)
    finally:
        document.close()

    def find_value(pattern, default=None):
        match = re.search(
            pattern,
            text,
            re.IGNORECASE | re.MULTILINE
        )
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

    def find_taxable_value():
        lines = text.splitlines()

        for index, line in enumerate(lines):
            if line.strip().lower() == "taxable":
                following_lines = lines[index + 1:index + 8]

                amounts = []

                for item in following_lines:
                    match = re.search(
                        r"Rs\.?\s*([\d,]+(?:\.\d{1,2})?)",
                        item,
                        re.IGNORECASE
                    )

                    if match:
                        amounts.append(
                            float(match.group(1).replace(",", ""))
                        )

                if amounts:
                    return amounts[-1]

        return 0.0

    invoice_data = {
        "supplier_name": find_value(r"Supplier:\s*(.+)"),
        "supplier_gstin": find_value(
            r"Supplier GSTIN:\s*([A-Z0-9]{15})"
        ),
        "buyer_name": find_value(r"Buyer:\s*(.+)"),
        "buyer_gstin": find_value(
            r"Buyer GSTIN:\s*([A-Z0-9]{15})"
        ),
        "invoice_number": find_value(r"Invoice Number:\s*(.+)"),
        "invoice_date": find_value(
            r"Invoice Date:\s*(\d{4}-\d{2}-\d{2})"
        ),
        "taxable_value": find_taxable_value(),
        "gst_rate": find_value(
            r"GST Rate\s*\n\s*(\d+(?:\.\d+)?)%"
        ),
        "cgst_amount": find_amount("CGST"),
        "sgst_amount": find_amount("SGST"),
        "igst_amount": find_amount("IGST"),
        "total_tax": find_amount("Total Tax"),
        "total_amount": find_amount("GRAND TOTAL"),
        "raw_text": text,
    }

    missing_fields = [
        field
        for field, value in invoice_data.items()
        if value is None and field != "raw_text"
    ]

    invoice_data["extraction_status"] = (
        "complete" if not missing_fields else "incomplete"
    )

    invoice_data["missing_fields"] = missing_fields

    return invoice_data
