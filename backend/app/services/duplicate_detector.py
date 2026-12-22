
from collections import defaultdict


def detect_duplicates(invoices: list) -> list:
    """
    Detect duplicate invoices using supplier GSTIN
    and invoice number.

    Each invoice should contain:
    supplier_gstin and invoice_number.
    """

    groups = defaultdict(list)

    for invoice in invoices:
        supplier_gstin = invoice.get("supplier_gstin")
        invoice_number = invoice.get("invoice_number")

        if not supplier_gstin or not invoice_number:
            continue

        key = (
            supplier_gstin.strip().upper(),
            invoice_number.strip().upper()
        )

        groups[key].append(invoice)

    duplicates = []

    for key, records in groups.items():
        if len(records) > 1:
            duplicates.append({
                "supplier_gstin": key[0],
                "invoice_number": key[1],
                "occurrences": len(records),
                "message": (
                    f"Duplicate invoice detected: "
                    f"{key[1]} appears {len(records)} times "
                    f"for supplier GSTIN {key[0]}."
                )
            })

    return duplicates
