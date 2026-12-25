# GST Invoice Box – Extraction Accuracy Report

**Version:** 1.0.0  
**Project:** GST Invoice Inbox for CA Firms  
**Date:** 25 December 2026

## 1. Objective

This report evaluates the invoice extraction performance of GST Invoice Box using synthetic PDF and image invoices.

The system extracts invoice information using PDF text extraction and OCR for image-based documents.

## 2. Test Dataset

| Dataset | Number of files |
|---|---:|
| Synthetic PDF invoices | 150 |
| Image invoices included in release ZIP | 151 |
| PDF extraction test records | 150 |
| Image extraction test records | 151 |

The additional image file is a test image and is not counted as one of the 150 generated PDF invoices.

## 3. PDF Extraction Results

| Metric | Result |
|---|---:|
| Total PDFs tested | 150 |
| Complete extractions | 150 |
| Incomplete extractions | 0 |
| Processing failures | 0 |
| Completion rate | 100% |

## 4. Image OCR Results

| Metric | Result |
|---|---:|
| Total images tested | 151 |
| Complete extractions | 128 |
| Incomplete extractions | 23 |
| Processing failures | 0 |

Image extraction performance varies depending on image quality, text clarity and document layout.

## 5. Field-Level OCR Accuracy

An OCR benchmark was performed using 148 filename-matched image records.

| Metric | Result |
|---|---:|
| Correct field matches | 2,198 |
| Total field comparisons | 2,516 |
| Field-level accuracy | 87.36% |

**Calculation:** 2,198 / 2,516 × 100 = 87.36%.

This is field-level accuracy, not the percentage of documents completely extracted.

## 6. Extracted Fields

The system supports extraction of:

- Supplier name
- Buyer name
- Supplier GSTIN
- Buyer GSTIN
- Invoice number
- Invoice date
- Taxable value
- GST rate
- CGST amount
- SGST amount
- IGST amount
- Total tax
- Invoice total

## 7. Limitations

- OCR accuracy depends on image resolution and document quality.
- Complex invoice layouts may require manual review.
- Some image invoices may produce incomplete extracted fields.
- Extraction currently uses PDF parsing and OCR-based processing rather than an LLM-based extraction service.

## 8. Conclusion

The PDF extraction test achieved 100% complete extraction across 150 synthetic PDF invoices.

The image OCR benchmark achieved 87.36% field-level accuracy across 2,516 field comparisons. The results demonstrate that the application can process synthetic invoice documents and provide extracted data for GST validation and manual review.

**Report prepared for GST Invoice Box Version 1.0.0.**