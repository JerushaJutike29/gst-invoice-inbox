
from decimal import Decimal, ROUND_HALF_UP


def money(value):
    """Return None for missing values; preserve genuine zero values."""
    if value is None or value == "":
        return None

    return Decimal(str(value)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def validate_invoice(invoice: dict) -> list:
    issues = []

    def add_issue(code, name, severity, field, message,
                  expected=None, actual=None):
        issues.append({
            "rule_code": code,
            "rule_name": name,
            "severity": severity,
            "status": "failed",
            "field_name": field,
            "message": message,
            "expected_value": str(expected) if expected is not None else None,
            "actual_value": str(actual) if actual is not None else None
        })

    # GSTIN checksum
    from app.services.pdf_extractor import gstin_checksum_is_valid

    for field in ("supplier_gstin", "buyer_gstin"):
        value = invoice.get(field)
        if value and not gstin_checksum_is_valid(value):
            add_issue(
                "GSTIN_CHECKSUM", "GSTIN checksum validation", "high",
                field, f"The {field} has an invalid format or checksum.",
                "Valid GSTIN checksum", value
            )

    # Required fields
    required = [
        "supplier_name", "supplier_gstin", "buyer_name",
        "invoice_number", "invoice_date", "taxable_value",
        "gst_rate", "total_tax", "total_amount"
    ]

    for field in required:
        if invoice.get(field) is None or invoice.get(field) == "":
            add_issue(
                "MISSING_FIELD", "Required invoice field missing",
                "medium", field,
                f"The required field '{field}' could not be extracted."
            )

    # Tax components: missing is not the same as zero.
    cgst = money(invoice.get("cgst_amount"))
    sgst = money(invoice.get("sgst_amount"))
    igst = money(invoice.get("igst_amount"))
    total_tax = money(invoice.get("total_tax"))

    has_intrastate = cgst is not None and sgst is not None
    has_interstate = igst is not None

    if not has_intrastate and not has_interstate:
        add_issue(
            "GST_COMPONENTS_MISSING",
            "GST components missing",
            "high",
            "cgst_amount/sgst_amount/igst_amount",
            "A complete GST tax split could not be extracted. "
            "Manual review is required."
        )

    # Tax calculation
    taxable = money(invoice.get("taxable_value"))
    rate = money(invoice.get("gst_rate"))
    total_amount = money(invoice.get("total_amount"))

    if taxable is not None and rate is not None and total_tax is not None:
        expected_tax = money(taxable * rate / Decimal("100"))

        if expected_tax != total_tax:
            add_issue(
                "GST_TOTAL_MISMATCH", "GST total calculation", "high",
                "total_tax",
                "Total tax does not match taxable value multiplied by GST rate.",
                expected_tax, total_tax
            )

    # Component sum: only calculate when the required values are known.
    if has_intrastate and igst is None:
        igst = Decimal("0.00")

    if has_interstate:
        cgst = cgst if cgst is not None else Decimal("0.00")
        sgst = sgst if sgst is not None else Decimal("0.00")

    if (
        total_tax is not None
        and cgst is not None
        and sgst is not None
        and igst is not None
    ):
        actual_split = money(cgst + sgst + igst)

        if actual_split != total_tax:
            add_issue(
                "GST_SPLIT_MISMATCH", "GST component split", "high",
                "cgst_amount/sgst_amount/igst_amount",
                "The sum of CGST, SGST and IGST does not match total tax.",
                total_tax, actual_split
            )

    # Tax type consistency
    if (
        igst is not None and igst > 0
        and ((cgst is not None and cgst > 0)
             or (sgst is not None and sgst > 0))
    ):
        add_issue(
            "GST_TYPE_MISMATCH", "GST tax type consistency", "high",
            "cgst_amount/sgst_amount/igst_amount",
            "IGST should not be combined with CGST or SGST."
        )

    if (
        igst == Decimal("0.00")
        and cgst is not None and sgst is not None
        and cgst != sgst
    ):
        add_issue(
            "GST_SPLIT_INEQUALITY", "CGST and SGST equality", "medium",
            "cgst_amount/sgst_amount",
            "CGST and SGST should normally be equal for an intra-state invoice.",
            cgst, sgst
        )

    # Grand total
    if taxable is not None and total_tax is not None and total_amount is not None:
        expected_total = money(taxable + total_tax)

        if expected_total != total_amount:
            add_issue(
                "INVOICE_TOTAL_MISMATCH", "Invoice grand total", "high",
                "total_amount",
                "Grand total does not match taxable value plus total tax.",
                expected_total, total_amount
            )

    return issues
