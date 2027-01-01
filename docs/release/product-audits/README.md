# product-audits

One record for each version for the phone: the app compared with its documents. `config/scripts/check_product_audit.py --begin` writes the next one.

Write `"$schema": "docs/release/product-audits/record.schema.json"` by hand as the first field of each new record, because `--begin` does not write it.
