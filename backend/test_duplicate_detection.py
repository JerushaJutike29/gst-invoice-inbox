
import json

from app.services.duplicate_detector import detect_duplicates


with open(
    "sample_data/generated_data/invoice_manifest.json",
    "r",
    encoding="utf-8"
) as file:
    invoices = json.load(file)

duplicates = detect_duplicates(invoices)

print("\n========== DUPLICATE DETECTION ==========")
print("Total duplicate groups:", len(duplicates))

for duplicate in duplicates:
    print("\nInvoice number:", duplicate["invoice_number"])
    print("Supplier GSTIN:", duplicate["supplier_gstin"])
    print("Occurrences:", duplicate["occurrences"])
    print("Explanation:", duplicate["message"])

print("\n=========================================")
