
from pathlib import Path
from collections import Counter

from app.services.pdf_extractor import extract_invoice_data
from app.services.gst_validator import validate_invoice


PDF_FOLDER = Path("sample_data/pdf_invoices")

files = sorted(PDF_FOLDER.glob("*.pdf"))

complete = 0
incomplete = 0
failed = []
issue_counts = Counter()

print(f"\nTesting {len(files)} PDF invoices...\n")

for pdf_path in files:
    try:
        data = extract_invoice_data(str(pdf_path))
        issues = validate_invoice(data)

        if data["extraction_status"] == "complete":
            complete += 1
        else:
            incomplete += 1
            print("INCOMPLETE:", pdf_path.name, data["missing_fields"])

        issue_counts.update(
            issue["rule_code"] for issue in issues
        )

    except Exception as error:
        failed.append((pdf_path.name, str(error)))


print("\n========== TEST SUMMARY ==========")
print("Total PDFs:", len(files))
print("Extraction complete:", complete)
print("Extraction incomplete:", incomplete)
print("Processing failures:", len(failed))
print("Validation findings:", dict(issue_counts))

if failed:
    print("\nProcessing errors:")
    for filename, error in failed:
        print(filename, ":", error)

print("\n==================================")
