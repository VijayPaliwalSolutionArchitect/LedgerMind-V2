# LedgerMind-V2 Edge Cases & Mitigation Matrix

| Edge Case Scenario | Risk Impact | Automated Mitigation Mechanism | Verification Test |
|---|---|---|---|
| **Penny Rounding Discrepancy** (e.g. $999.99 \times 0.18 = 179.9982$) | Inaccurate tax withholding or false exception flagging | Built-in $\pm \$0.05$ rounding tolerance in `TaxValidator.verify_invoice_math` handles IEEE 754 precision | `test_verify_invoice_math_with_acceptable_rounding` |
| **Unbalanced Journal Line Attempt** ($\text{Debits} \neq \text{Credits}$) | Corrupted General Ledger, audit failure | `AccountingRepository` calculates delta; raises `DoubleEntryImbalanceError` and rolls back transaction atomically | `test_post_unbalanced_journal_entry_raises_error` |
| **Degraded OCR Scan** (Coffee stains, skewed angle) | Erroneous invoice number or missing tax totals | Per-field confidence scoring; any critical field $< 0.85$ or overall $< 0.90$ routes to `EXCEPTION_QUEUE` | `test_stp_rejects_low_overall_confidence` |
| **Fraudulent / Malformed GSTIN** | Disallowed Input Tax Credit (ITC) under CGST Sec 16 | Strict statutory regex `\d{2}[A-Z]{5}\d{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}` and state code range check (01–37) | `test_invalid_gstin_formats` |
| **Supplier Price Variance on PO** | Overpayment to vendor | `ThreeWayMatcher` detects variance $> \$0.01$; classifies as `AMOUNT_MISMATCH` and halts auto-settlement | `test_three_way_match_amount_mismatch` |
| **Delayed Banking Statement Settlement** | False assumption of uncollected payment | Distinguishes `BANK_TXN_MISSING` from actual variance, allowing invoice approval while flagging open cash leg | `test_three_way_match_bank_missing` |
| **Duplicate Invoice Submission** | Double payment of identical supplier invoice | Database unique compound index `UNIQUE(vendor_id, invoice_number)` prevents duplicate persistence | `test_create_and_fetch_invoice_with_line_items` |
