
import json
import random
import string
from datetime import date, timedelta
from pathlib import Path

import pymupdf
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.lib.styles import getSampleStyleSheet
from PIL import Image, ImageFilter, ImageEnhance


# Project root: GST-Invoice-Box
PROJECT_ROOT = Path(__file__).resolve().parents[3]
PDF_DIR = PROJECT_ROOT / "sample_data" / "pdf_invoices"
IMAGE_DIR = PROJECT_ROOT / "sample_data" / "image_invoices"
DATA_DIR = PROJECT_ROOT / "sample_data" / "generated_data"

TOTAL_INVOICES = 150
RANDOM_SEED = 42

random.seed(RANDOM_SEED)

SUPPLIERS = [
    "Aarav Office Supplies",
    "BlueSky Technologies",
    "GreenLeaf Traders",
    "Metro Electronics",
    "Sunrise Stationers",
    "Prime Industrial Solutions",
    "Silverline Computers",
    "National Packaging Works",
]

BUYERS = [
    "Demo Client One",
    "Demo Client Two",
    "Demo Client Three",
    "Demo Client Four",
]

PRODUCTS = [
    ("Laptop", "8471", 45000),
    ("Computer Mouse", "8471", 500),
    ("Keyboard", "8471", 1200),
    ("Office Chair", "9401", 4500),
    ("Printer Paper", "4802", 350),
    ("LED Monitor", "8528", 12000),
    ("USB Drive", "8523", 700),
    ("Office Desk", "9403", 8500),
]

GST_RATES = [5, 12, 18, 28]

ERROR_TYPES = [
    "gstin_checksum",
    "tax_split_mismatch",
    "incorrect_total",
    "duplicate_invoice",
]


def gstin_checksum(first_14):
    """Calculate the GSTIN-style base-36 checksum character."""
    chars = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    factor = 2
    total = 0

    for char in reversed(first_14):
        code = int(char) if char.isdigit() else ord(char) - ord("A") + 10
        product = code * factor
        total += product // 36 + product % 36
        factor = 1 if factor == 2 else 2

    return chars[(36 - (total % 36)) % 36]


def random_gstin():
    """Create a fictional GSTIN-shaped identifier with a calculated checksum."""
    state_code = random.choice(["27", "29", "07", "33", "09"])
    pan_part = "".join(random.choices(string.ascii_uppercase, k=5))
    pan_numbers = "".join(random.choices(string.digits, k=4))
    pan_last = random.choice(string.ascii_uppercase)
    entity_code = random.choice("123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ")

    first_14 = (
        state_code
        + pan_part
        + pan_numbers
        + pan_last
        + entity_code
        + "Z"
    )

    return first_14 + gstin_checksum(first_14)


def calculate_invoice(invoice_number, index):
    """Create the expected invoice information."""

    supplier = random.choice(SUPPLIERS)
    buyer = random.choice(BUYERS)

    product, hsn, rate = random.choice(PRODUCTS)
    quantity = random.randint(1, 5)
    taxable_value = round(rate * quantity, 2)

    gst_rate = random.choice(GST_RATES)
    total_tax = round(taxable_value * gst_rate / 100, 2)

    intra_state = random.choice([True, False])

    if intra_state:
        cgst = round(total_tax / 2, 2)
        sgst = round(total_tax - cgst, 2)
        igst = 0.00
    else:
        cgst = 0.00
        sgst = 0.00
        igst = total_tax

    invoice_total = round(taxable_value + total_tax, 2)

    invoice_date = date(2026, 4, 1) + timedelta(
        days=random.randint(0, 250)
    )

    return {
        "invoice_number": invoice_number,
        "invoice_date": invoice_date.isoformat(),
        "supplier_name": supplier,
        "supplier_gstin": random_gstin(),
        "buyer_name": buyer,
        "buyer_gstin": random_gstin(),
        "product": product,
        "hsn_sac_code": hsn,
        "quantity": quantity,
        "rate": rate,
        "gst_rate": gst_rate,
        "taxable_value": taxable_value,
        "cgst_amount": cgst,
        "sgst_amount": sgst,
        "igst_amount": igst,
        "total_tax": total_tax,
        "total_amount": invoice_total,
        "planted_error": None,
        "expected_issue": None,
    }


def plant_error(invoice, error_type):
    """Intentionally introduce a known invoice error."""

    invoice["planted_error"] = error_type

    if error_type == "gstin_checksum":
        current = invoice["supplier_gstin"]
        replacement = "0" if current[-1] != "0" else "1"
        invoice["supplier_gstin"] = current[:-1] + replacement
        invoice["expected_issue"] = (
            "Supplier GSTIN checksum requires validation"
        )

    elif error_type == "tax_split_mismatch":
        invoice["cgst_amount"] = round(
            invoice["cgst_amount"] + 10, 2
        )
        invoice["expected_issue"] = (
            "GST tax split does not match calculated tax"
        )

    elif error_type == "incorrect_total":
        invoice["total_amount"] = round(
            invoice["total_amount"] + 100, 2
        )
        invoice["expected_issue"] = (
            "Invoice total does not match component amounts"
        )

    elif error_type == "duplicate_invoice":
        invoice["expected_issue"] = "Duplicate invoice record"


def create_pdf(invoice, output_path):
    """Generate a readable synthetic GST invoice PDF."""

    styles = getSampleStyleSheet()

    document = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )

    story = []

    story.append(Paragraph("TAX INVOICE - SAMPLE", styles["Title"]))
    story.append(Spacer(1, 8 * mm))

    story.append(Paragraph(
        "<b>Supplier:</b> " + invoice["supplier_name"],
        styles["Normal"]
    ))
    story.append(Paragraph(
        "<b>Supplier GSTIN:</b> " + invoice["supplier_gstin"],
        styles["Normal"]
    ))
    story.append(Paragraph(
        "<b>Buyer:</b> " + invoice["buyer_name"],
        styles["Normal"]
    ))
    story.append(Paragraph(
        "<b>Buyer GSTIN:</b> " + invoice["buyer_gstin"],
        styles["Normal"]
    ))

    story.append(Spacer(1, 6 * mm))

    story.append(Paragraph(
        "<b>Invoice Number:</b> " + invoice["invoice_number"],
        styles["Normal"]
    ))
    story.append(Paragraph(
        "<b>Invoice Date:</b> " + invoice["invoice_date"],
        styles["Normal"]
    ))

    story.append(Spacer(1, 8 * mm))

    rows = [
        ["Description", "HSN/SAC", "Qty", "Rate", "Taxable"],
        [
            invoice["product"],
            invoice["hsn_sac_code"],
            str(invoice["quantity"]),
            f'Rs. {invoice["rate"]:.2f}',
            f'Rs. {invoice["taxable_value"]:.2f}',
        ],
    ]

    table = Table(rows, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCE6F1")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("PADDING", (0, 0), (-1, -1), 8),
    ]))

    story.append(table)
    story.append(Spacer(1, 8 * mm))

    tax_rows = [
        ["GST Rate", f'{invoice["gst_rate"]}%'],
        ["CGST", f'Rs. {invoice["cgst_amount"]:.2f}'],
        ["SGST", f'Rs. {invoice["sgst_amount"]:.2f}'],
        ["IGST", f'Rs. {invoice["igst_amount"]:.2f}'],
        ["Total Tax", f'Rs. {invoice["total_tax"]:.2f}'],
        ["GRAND TOTAL", f'Rs. {invoice["total_amount"]:.2f}'],
    ]

    tax_table = Table(tax_rows, colWidths=[70 * mm, 65 * mm])
    tax_table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#DCE6F1")),
    ]))

    story.append(tax_table)
    story.append(Spacer(1, 10 * mm))

    story.append(Paragraph(
        "SYNTHETIC TEST DOCUMENT - NOT A VALID TAX INVOICE",
        styles["Italic"]
    ))

    document.build(story)


def create_image_from_pdf(pdf_path, image_path):
    """Render the PDF into a photographed-style test image."""

    pdf = pymupdf.open(str(pdf_path))
    try:
        page = pdf[0]

        pixmap = page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5))
        image = Image.frombytes(
            "RGB",
            [pixmap.width, pixmap.height],
            pixmap.samples
        )

        image = image.rotate(
            random.uniform(-1.2, 1.2),
            expand=False,
            fillcolor="white"
        )

        image = ImageEnhance.Contrast(image).enhance(0.92)
        image = image.filter(ImageFilter.GaussianBlur(radius=0.25))

        image.save(str(image_path), "JPEG", quality=88)
    finally:
        pdf.close()


def generate_dataset():
    """Generate 150 PDFs, images and a JSON manifest."""

    PDF_DIR.mkdir(parents=True, exist_ok=True)
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    manifest = []
    original_duplicate = None

    for index in range(1, TOTAL_INVOICES + 1):
        invoice_number = f"SYN-2026-{index:04d}"

        invoice = calculate_invoice(invoice_number, index)

        if index % 10 == 0:
            error_type = ERROR_TYPES[(index // 10 - 1) % len(ERROR_TYPES)]
            plant_error(invoice, error_type)

        # Create two additional copies of invoice 50.
        if index == 50:
            original_duplicate = invoice.copy()

        if index in (51, 101):
            if original_duplicate is None:
                raise RuntimeError("Original duplicate invoice was not created.")

            invoice = original_duplicate.copy()
            invoice["invoice_number"] = "SYN-2026-0050"
            invoice["planted_error"] = "duplicate_invoice"
            invoice["expected_issue"] = "Duplicate invoice record"

        filename = invoice_number.replace("/", "_")

        pdf_path = PDF_DIR / f"{filename}.pdf"
        image_path = IMAGE_DIR / f"{filename}.jpg"

        create_pdf(invoice, pdf_path)
        create_image_from_pdf(pdf_path, image_path)

        manifest.append(invoice)

        if index % 25 == 0:
            print(f"Generated {index}/{TOTAL_INVOICES} invoices")

    manifest_path = DATA_DIR / "invoice_manifest.json"

    with open(manifest_path, "w", encoding="utf-8") as file:
        json.dump(manifest, file, indent=4)

    print("\nDATASET GENERATION COMPLETE")
    print(f"PDF invoices: {len(list(PDF_DIR.glob('*.pdf')))}")
    print(f"Image invoices: {len(list(IMAGE_DIR.glob('*.jpg')))}")
    print(f"Manifest: {manifest_path}")


if __name__ == "__main__":
    generate_dataset()
