
import json
from pathlib import Path
from collections import defaultdict

from app.services.pdf_extractor import extract_invoice_data
from app.services.gst_validator import validate_invoice


PDF_FOLDER = Path("sample_data/pdf_invoices")
MANIFEST_PATH = Path("sample_data/generated_data/invoice_manifest.json")

with open(MANIFEST_PATH, "r", encoding="utf-8") as file:
    manifest = json.load(file)

expected = {
    item["invoice_number"]: item.get("planted_error")
    for item in manifest
}

results = defaultdict(list)

for pdf_path in sorted(PDF_FOLDER.glob("*.pdf")):
    data = extract_invoice_data(str(pdf_path))
    issues = validate_invoice(data)

    for issue in issues:
        results[issue["rule_code"]].append({
            "invoice": data["invoice_number"],
            "planted_error": expected.get(data["invoice_number"]),
            "message": issue["message"]
        })

print("\n========== VALIDATION DETAILS ==========")

for rule_code, records in sorted(results.items()):
    print(f"\n{rule_code}: {len(records)} findings")

    for record in records:
        print(
            f"  Invoice: {record['invoice']} | "
            f"Planted: {record['planted_error']}"
        )
        print(f"  Explanation: {record['message']}")

print("\n========================================")
