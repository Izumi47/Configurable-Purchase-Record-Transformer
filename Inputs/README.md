# Inputs

This folder is a local working area for source CSV exports. No source data is included in the public-safe project, and files placed here are ignored by Git.

## Required source shape

The application reads CSV files without a header row. The first column must contain one of these record types:

- `Header` starts a new purchase-order-style group.
- `Line` belongs to the current group.
- `Line Split` creates an account allocation for the current group and source line.

The current builder expects the following zero-based source positions. Confirm these positions against the export that will be used before processing it:

| Record | Position | Meaning |
| --- | ---: | --- |
| Header | 1 | Group reference |
| Header | 3 | Header reference |
| Header | 5 | Supplier key |
| Header | 6 | Header date or term value |
| Header | 7 | Ship-to attention |
| Header | 8 | Ship-to location |
| Header | 10 | Requester or owner |
| Line | 1 | Source line number |
| Line | 2 | Description |
| Line | 3 | Price |
| Line | 4 | Quantity |
| Line | 5 | Unit of measure |
| Line | 6 | Commodity |
| Line | 8 | Supplier auxiliary part |
| Line | 9–13 | Account Segments 1–5 |
| Line | 14 | Need-by date |
| Line | 15 | Chart of account key |
| Line | 16 | Account name |
| Line | 17 | Manufacturer |
| Line | 18 | Manufacturer part number |
| Line | 19 | Source part number |
| Line Split | 3 | Source line number to match |
| Line Split | 6–7 | Allocation amount and percent |
| Line Split | 8–12 | Account Segments 1–5 |
| Line Split | 15 | Chart of account key |

Rows before the first `Header` are ignored. Use a narrow `source_csv_pattern` and an input-only folder so generated files cannot be selected accidentally.
