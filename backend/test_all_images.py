
from pathlib import Path
from app.services.ocr_extractor import extract_invoice_data_from_image

image_folder = Path("sample_data/image_invoices")

image_files = (
    list(image_folder.glob("*.jpg"))
    + list(image_folder.glob("*.jpeg"))
    + list(image_folder.glob("*.png"))
)

complete = 0
incomplete = []
failed = []

print(f"\nTesting {len(image_files)} images...\n")

for image_file in image_files:
    try:
        data = extract_invoice_data_from_image(str(image_file))

        if data.get("extraction_status") == "complete":
            complete += 1
        else:
            incomplete.append(
                (image_file.name, data.get("missing_fields", []))
            )

    except Exception as error:
        failed.append((image_file.name, str(error)))

print("\n========== IMAGE TEST SUMMARY ==========")
print("Total images:", len(image_files))
print("Complete extractions:", complete)
print("Incomplete extractions:", len(incomplete))
print("Processing failures:", len(failed))

if incomplete:
    print("\nIncomplete examples:")
    for item in incomplete[:10]:
        print(item)

if failed:
    print("\nFailed examples:")
    for item in failed[:10]:
        print(item)

print("\n========================================")
