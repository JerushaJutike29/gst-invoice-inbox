
from pathlib import Path
import json
import re
import importlib

import pytesseract
from PIL import Image

from app.services import ocr_extractor as ocr

# Tesseract installation
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

IMAGE_FOLDER = Path("sample_data/image_invoices")
MANIFEST_PATH = Path("sample_data/generated_data/invoice_manifest.json")

# Load expected invoice data
with open(MANIFEST_PATH, "r", encoding="utf-8") as file:
    manifest = json.load(file)

expected_by_number = {
    item["invoice_number"]: item
    for item in manifest
}

# Use the 150 original JPG files, excluding the extra PNG test file.
image_files = sorted(IMAGE_FOLDER.glob("*.jpg"))

# Preserve the original OCR functions
real_ocr_function = pytesseract.image_to_string
real_preprocess_function = ocr.preprocess_invoice_image

modes = {
    "Original PSM 4": {
        "preprocess": False,
        "psm": 4,
    },
    "Original PSM 6": {
        "preprocess": False,
        "psm": 6,
    },
    "Preprocessed PSM 6": {
        "preprocess": True,
        "psm": 6,
    },
}

fields = [
    "invoice_number",
    "invoice_date",
    "supplier_name",
    "supplier_gstin",
    "buyer_name",
    "buyer_gstin",
    "product",
    "hsn_sac_code",
    "quantity",
    "rate",
    "gst_rate",
    "taxable_value",
    "cgst_amount",
    "sgst_amount",
    "igst_amount",
    "total_tax",
    "total_amount",
]


def normalize_text(value):
    if value is None:
        return ""

    return re.sub(r"\s+", "", str(value)).upper()


def values_match(actual, expected, field):
    if actual is None:
        return False

    numeric_fields = {
        "quantity",
        "rate",
        "gst_rate",
        "taxable_value",
        "cgst_amount",
        "sgst_amount",
        "igst_amount",
        "total_tax",
        "total_amount",
    }

    if field in numeric_fields:
        try:
            return abs(float(actual) - float(expected)) <= 0.01
        except (ValueError, TypeError):
            return False

    return normalize_text(actual) == normalize_text(expected)


results = {}

for mode_name, settings in modes.items():
    print(f"\nTesting: {mode_name}")

    results[mode_name] = {
        "correct": 0,
        "total": 0,
        "failed": 0,
        "field_correct": {field: 0 for field in fields},
        "field_total": {field: 0 for field in fields},
    }

    # Select original or preprocessed image
    if settings["preprocess"]:
        ocr.preprocess_invoice_image = real_preprocess_function
    else:
        ocr.preprocess_invoice_image = lambda image: image

    # Force the selected Tesseract page segmentation mode
    def selected_ocr(image, *args, **kwargs):
        return real_ocr_function(
            image,
            config=f"--oem 3 --psm {settings['psm']}"
        )

    pytesseract.image_to_string = selected_ocr

    for image_path in image_files:
        invoice_number = image_path.stem

        expected = expected_by_number.get(invoice_number)

        if expected is None:
            continue

        try:
            actual = ocr.extract_invoice_data_from_image(
                str(image_path)
            )

            for field in fields:
                results[mode_name]["total"] += 1
                results[mode_name]["field_total"][field] += 1

                if values_match(
                    actual.get(field),
                    expected.get(field),
                    field
                ):
                    results[mode_name]["correct"] += 1
                    results[mode_name]["field_correct"][field] += 1

        except Exception as error:
            results[mode_name]["failed"] += 1
            print(f"Failed: {image_path.name}: {error}")

    # Restore original functions after each mode
    pytesseract.image_to_string = real_ocr_function
    ocr.preprocess_invoice_image = real_preprocess_function


# Final report
print("\n\n========== OCR ACCURACY COMPARISON ==========")
print("Images tested:", len(image_files))
print("Manifest invoices:", len(manifest))

for mode_name, result in results.items():
    total = result["total"]
    correct = result["correct"]

    accuracy = (
        (correct / total) * 100
        if total else 0
    )

    print(f"\n{mode_name}")
    print(f"Correct fields: {correct}/{total}")
    print(f"Field accuracy: {accuracy:.2f}%")
    print(f"Processing failures: {result['failed']}")

    print("\nIndividual field accuracy:")

    for field in fields:
        field_total = result["field_total"][field]
        field_correct = result["field_correct"][field]

        percentage = (
            field_correct / field_total * 100
            if field_total else 0
        )

        print(
            f"{field}: "
            f"{field_correct}/{field_total} "
            f"({percentage:.1f}%)"
        )

print("\n============================================")
