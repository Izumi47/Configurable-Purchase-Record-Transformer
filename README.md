# Configurable Purchase Record Transformer

A public-safe Python command-line pipeline for converting a structured CSV export into a requisition-style bulk-upload CSV. The project keeps the transformation workflow configurable and contains no real input files, mapping workbooks, logs, credentials, recipients, URLs, or business records.

## What it does

1. Loads built-in safe defaults and an optional JSON or YAML configuration file.
2. Searches only the configured input folder for matching CSV files.
3. Selects the most recently modified match.
4. Validates that the source contains `Header`, `Line`, or `Line Split` records.
5. Loads user-supplied lookup files from the configured mapping folder.
6. Groups source rows into purchase-order-style record groups.
7. Builds `Requisition`, `Tag`, `Requisition Line`, and optional `Account Allocation` records.
8. Applies configured lookup, routing, normalization, and padding rules.
9. Writes a timestamped CSV and a processing log, unless `--dry-run` is used.

The application does not send data to an external system, authenticate, send email, delete files, or overwrite input files.

## Public-safe boundary

The source project was inspected before this copy was created. The original project was not modified. This generalized project intentionally excludes:

- source exports and generated business files
- mapping workbooks and mapping CSVs
- screenshots, presentations, archives, logs, executables, and browser artifacts
- organization, client, project, employee, supplier, account, location, and system identifiers
- local, network, and cloud-storage paths
- credentials, tokens, certificates, and authentication details

The `Inputs/` and `Mappings/` directories contain documentation only. Add compatible files locally and keep them untracked.

## Repository layout

```text
configurable-purchase-record-transformer/
├── main.py
├── requirements.txt
├── config.example.json
├── build.bat
├── purchase_transformer/
│   ├── builders.py
│   ├── config.py
│   ├── constants.py
│   ├── lookups.py
│   ├── models.py
│   ├── processor.py
│   ├── reporting.py
│   ├── runtime.py
│   ├── transforms.py
│   └── validation.py
├── Inputs/README.md
├── Mappings/README.md
├── Outputs/README.md
├── Logs/README.md
├── tests/
└── docs/workflow.mmd
```

## Requirements and setup

- Python 3.10 or newer is recommended.
- Runtime packages are listed in `requirements.txt`: `pandas`, `openpyxl`, and optional YAML support through `PyYAML`.
- No environment is created by this project copy. Create and manage one locally if desired.

Typical setup after reviewing the files:

```text
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

The commands above are documentation only; they were not run while creating this public-safe copy.

## Configuration

`config.example.json` is deliberately incomplete. It contains placeholders such as `<INPUT_FOLDER>` and `<LOOKUP_FILE>`. Replace every placeholder with values appropriate to the user’s environment, then save the result as a private file such as `config.json`.

The validator rejects unresolved placeholder values before input discovery or lookup loading and reports the configuration path that must be changed. Private configuration files are ignored by Git.

Configuration precedence is:

1. built-in safe defaults
2. values loaded from `--config`
3. `--pattern` and `--output-folder` command-line overrides

The built-in defaults use `Inputs`, `Outputs`, and `Logs`, do not require lookup files, and leave source values unchanged when no lookup is configured. Add lookup definitions only when the target workflow requires them.

### Important configuration sections

| Section | Purpose |
| --- | --- |
| `file_paths` | Input folder, CSV selection, output folder, and log folder |
| `output` | Output width, filename prefix, and optional columns to remove |
| `supplier` | Optional supplier prefix behavior |
| `tag` | Generic tag values written to generated tag records |
| `padding` | Segment padding behavior |
| `defaults` | Safe fallback values for generated records |
| `segment_rules` | Configurable segment routing and override behavior |
| `lookup_tables` | User-provided CSV or Excel key/value mappings |
| `logging` | Console output and log level |

## Input contract

Place one or more source CSV files under the configured input folder. The first column identifies the record type:

- `Header`: starts a new group and supplies header-level values.
- `Line`: supplies a detail line for the current group.
- `Line Split`: supplies an allocation row for the current detail line.

Rows before the first `Header` are ignored. A line split is matched to a detail line using the source line-number position documented in `Inputs/README.md`. The exact field positions are part of the source contract and must be confirmed before using a new export format.

The application processes only the latest modified matching file. Use a narrow pattern when multiple CSV files are present.

## Mapping contract

Mappings can be CSV or supported Excel workbooks. Each configured lookup specifies:

- a relative `file` or a set of filename keywords
- an optional worksheet name
- zero-based `key_column` and `value_column` indexes
- header rows to skip
- optional leading-zero and punctuation normalization
- whether blank mapped values are meaningful

The loader fails before transformation if a configured file is missing, ambiguous, unreadable, has the wrong worksheet or columns, or produces no entries. See `Mappings/README.md` for the neutral lookup names and contracts.

## Configurable transformations

The original workflow’s transformation engine is retained, but deployment-specific selectors are configuration-driven:

- exact-match translation keeps the original value when no mapping exists
- an optional override keyword can route Segment 1 to a configured value
- configured Segment 1 groups select a primary lookup, a general lookup, or a project lookup for Segment 2
- a primary lookup match can optionally change the effective Segment 1
- a configured fallback lookup can intentionally return a blank Segment 2
- Segment 3 is translated only for configured Segment 1 values; otherwise it is blank
- the account segment uses an exact lookup followed by configured padding
- product values use an exact lookup

No source-specific segment codes are embedded in the public-safe defaults. Configure them in `segment_rules` when the source contract requires routing.

## Running

From the project root:

```text
python main.py --help
python main.py --validate-config config.example.json
python main.py --config config.json --dry-run --verbose
python main.py --config config.json
python main.py --save-config-template
```

Expected behavior:

- `--validate-config config.example.json` fails intentionally until placeholders are replaced.
- `--dry-run` performs validation, lookup loading, grouping, and row construction without creating an output CSV. Logging may still create a log file.
- A normal run writes a timestamped CSV under the configured output folder.
- Missing input files or configured mappings stop the run with an actionable message.

## Packaging

`build.bat` is an optional Windows packaging helper. Install PyInstaller separately, review the generated package, and keep user-provided `Inputs/` and `Mappings/` files outside source control. The packaged executable still needs its configured runtime folders beside it.

Packaging is not required to run the Python application and was not performed for this public-safe copy.

## Validation and limitations

Validation performed for this copy should include:

```text
python main.py --help
python main.py --validate-config config.example.json
python -m json.tool config.example.json
```

The project does not run against a real external system and does not include real business data for an end-to-end output comparison. The included tests use only neutral in-memory values. Before operational use, verify the source column contract, output import contract, mapping workbook schemas, data retention rules, and review/approval process for the intended environment.
