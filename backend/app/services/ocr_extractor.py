
from pathlib import Path
import re

import pytesseract
from PIL import Image, ImageOps


# ==================================================
# 1. TESSERACT CONFIGURATION
# ==================================================

import sys
import os

if getattr(sys, "frozen", False):
    application_dir = Path(sys._MEIPASS)
    tesseract_dir = application_dir / "Tesseract-OCR"
else:
    application_dir = Path(__file__).resolve().parents[3]
    tesseract_dir = application_dir / "packaging" / "Tesseract-OCR"

bundled_tesseract = tesseract_dir / "tesseract.exe"

if bundled_tesseract.exists():
    pytesseract.pytesseract.tesseract_cmd = str(bundled_tesseract)
    os.environ["TESSDATA_PREFIX"] = str(tesseract_dir / "tessdata")
else:
    pytesseract.pytesseract.tesseract_cmd = (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    )


# ==================================================
# 2. SAFE NUMBER CONVERSION
# ==================================================

def safe_float(value):
    """Safely convert OCR text into a number."""

    if value is None:
        return None

    cleaned = str(value).strip().replace(",", "")

    if not cleaned:
        return None

    try:
        return float(cleaned)
    except (ValueError, TypeError):
        return None


# ==================================================
# 3. IMAGE PREPROCESSING
# ==================================================

def preprocess_invoice_image(image):
    """
    Retained for compatibility with existing project code.
    Returns the original image without destructive processing.
    """

    return ImageOps.exif_transpose(image)


# ==================================================
# 4. IMAGE TEXT EXTRACTION
# ==================================================

def extract_text_from_image(image_path: str) -> str:
    """Extract text from original invoice images using PSM 6."""

    path = Path(image_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Invoice image not found: {image_path}"
        )

    try:
        with Image.open(path) as original_image:
            image = ImageOps.exif_transpose(
                original_image
            ).convert("RGB")

            extracted_text = pytesseract.image_to_string(
                image,
                lang="eng",
                config="--oem 3 --psm 6"
            )

        return extracted_text.strip()

    except Exception as error:
        raise RuntimeError(
            f"Could not extract text from invoice image: {error}"
        ) from error


# ==================================================
# 5. REGEX HELPER
# ==================================================

def find_value(
    pattern,
    text,
    group=1,
    flags=re.IGNORECASE
):
    """Find a matching value in OCR text."""

    match = re.search(pattern, text, flags)

    if match:
        return match.group(group).strip()

    return None


# ==================================================
# 6. AMOUNT EXTRACTION
# ==================================================

AMOUNT_PATTERN = (
    r"(?:Rs\.?\s*|₹\s*)?"
    r"([0-9OIl|,]+(?:\.[0-9OIl]{1,2})?)"
)


def clean_ocr_amount(value):
    """Correct common OCR character errors in amounts."""

    if not value:
        return None

    cleaned = value.replace(",", "")
    cleaned = cleaned.replace("O", "0").replace("o", "0")
    cleaned = cleaned.replace("I", "1").replace("l", "1")
    cleaned = cleaned.replace("|", "1")

    return safe_float(cleaned)


def extract_amount(label: str, text: str):
    """Extract a monetary amount following a GST label."""

    label_patterns = {
        "CGST": r"C\s*G\s*S\s*T",
        "SGST": r"S\s*G\s*S\s*T",
        "IGST": r"I\s*G\s*S\s*T",
        "Total Tax": r"Total\s*Tax",
    }

    label_pattern = label_patterns.get(
        label,
        re.escape(label)
    )

    pattern = (
        rf"{label_pattern}"
        rf"[^\d\n]{{0,20}}"
        rf"{AMOUNT_PATTERN}"
    )

    match = re.search(
        pattern,
        text,
        re.IGNORECASE
    )

    if not match:
        return None

    return clean_ocr_amount(match.group(1))


# ==================================================
# 7. PRODUCT EXTRACTION
# ==================================================

def extract_product_details(text: str):
    """Extract product details from invoice table rows."""

    product_pattern = re.compile(
        r"^\s*"
        r"([A-Za-z][A-Za-z0-9 &()./-]*?)"
        r"[\s|_]+"
        r"(\d{4,8})"
        r"[\s|_]+"
        r"(\d+(?:\.\d+)?)"
        r"[\s|_]+"
        r"(?:Rs\.?\s*)?"
        r"([\d,]+(?:\.\d{1,2})?)"
        r"[\s|_]+"
        r"(?:Rs\.?\s*)?"
        r"([\d,]+(?:\.\d{1,2})?)"
        r"\s*$",
        re.IGNORECASE
    )

    for line in text.splitlines():
        match = product_pattern.search(line)

        if not match:
            continue

        product = match.group(1).strip(" |_")

        quantity = safe_float(match.group(3))
        rate = safe_float(match.group(4))
        taxable_value = safe_float(match.group(5))

        if all(
            value is not None
            for value in [quantity, rate, taxable_value]
        ):
            return {
                "product": product,
                "hsn_sac_code": match.group(2),
                "quantity": quantity,
                "rate": rate,
                "taxable_value": taxable_value,
            }

    return {
        "product": None,
        "hsn_sac_code": None,
        "quantity": None,
        "rate": None,
        "taxable_value": None,
    }


# ==================================================
# 8. GST RATE EXTRACTION
# ==================================================

def extract_gst_rate(text: str):
    """Extract GST percentage."""

    patterns = [
        r"GST\s*Rate\s*[:|=\-]*\s*(\d+(?:\.\d+)?)\s*%",
        r"[|_\s]*[a-z]{0,2}ast\s*Rate\s*[:|=\-]*"
        r"(\d+(?:\.\d+)?)\s*%",
    ]

    for pattern in patterns:
        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:
            value = safe_float(match.group(1))

            if value in (0, 5, 12, 18, 28):
                return value

    return None


# ==================================================
# 9. GSTIN EXTRACTION
# ==================================================

def extract_gstin(label: str, text: str):
    """
    Extract GSTIN without silently changing ambiguous
    OCR characters such as O and 0.
    """

    pattern = (
        rf"{label}\s*GSTIN\s*[:|]?\s*"
        r"([A-Z0-9]{15})"
    )

    value = find_value(pattern, text)

    if value:
        return value.upper()

    return None


# ==================================================
# 10. STRUCTURED INVOICE EXTRACTION
# ==================================================

def extract_invoice_data_from_image(image_path: str) -> dict:
    """Extract structured invoice data from an image."""

    raw_text = extract_text_from_image(image_path)

    result = {
        "supplier_name": None,
        "supplier_gstin": None,
        "buyer_name": None,
        "buyer_gstin": None,
        "invoice_number": None,
        "invoice_date": None,
        "product": None,
        "hsn_sac_code": None,
        "quantity": None,
        "rate": None,
        "taxable_value": None,
        "gst_rate": None,
        "cgst_amount": None,
        "sgst_amount": None,
        "igst_amount": None,
        "total_tax": None,
        "total_amount": None,
        "raw_text": raw_text,
        "source_type": "image",
    }

    if not raw_text:
        result["missing_fields"] = list(result.keys())
        result["extraction_status"] = "incomplete"
        return result

    text = raw_text.replace("\r", "\n")

    # --------------------------------------------------
    # SUPPLIER AND BUYER DETAILS
    # --------------------------------------------------

    result["supplier_name"] = find_value(
        r"Supplier\s*:\s*([^\n]+)",
        text
    )

    result["buyer_name"] = find_value(
        r"Buyer\s*:\s*([^\n]+)",
        text
    )

    result["supplier_gstin"] = extract_gstin(
        "Supplier",
        text
    )

    result["buyer_gstin"] = extract_gstin(
        "Buyer",
        text
    )

    for field in ("supplier_name", "buyer_name"):
        if result[field]:
            result[field] = result[field].strip(" ,|_.")

    # --------------------------------------------------
    # INVOICE DETAILS
    # --------------------------------------------------

    result["invoice_number"] = find_value(
        r"Invoice\s*Number\s*:\s*([A-Z0-9-]+)",
        text
    )

    result["invoice_date"] = find_value(
        r"Invoice\s*Date\s*:\s*(\d{4}-\d{2}-\d{2})",
        text
    )

    # --------------------------------------------------
    # GST DETAILS
    # --------------------------------------------------

    result["gst_rate"] = extract_gst_rate(text)

    result["cgst_amount"] = extract_amount(
        "CGST",
        text
    )

    result["sgst_amount"] = extract_amount(
        "SGST",
        text
    )

    result["igst_amount"] = extract_amount(
        "IGST",
        text
    )

    result["total_tax"] = extract_amount(
        "Total Tax",
        text
    )

    # --------------------------------------------------
    # GRAND TOTAL
    # --------------------------------------------------

    total_match = re.search(
        r"GRAND\s*TOTAL[^\d]*"
        r"([\d,]+(?:\.\d{1,2})?)",
        text,
        re.IGNORECASE
    )

    if total_match:
        result["total_amount"] = safe_float(
            total_match.group(1)
        )

    # --------------------------------------------------
    # PRODUCT DETAILS
    # --------------------------------------------------

    result.update(
        extract_product_details(text)
    )

    # --------------------------------------------------
    # MISSING FIELD DETECTION
    # --------------------------------------------------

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
        "total_amount",
    ]

    result["missing_fields"] = [
        field
        for field in required_fields
        if result[field] is None
    ]

    result["extraction_status"] = (
        "complete"
        if not result["missing_fields"]
        else "incomplete"
    )

    return result
