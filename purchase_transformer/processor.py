from __future__ import annotations

import logging
import os
import time
from datetime import datetime
from typing import Any

import pandas as pd

from .builders import (
    create_account_allocation,
    create_requisition_header,
    create_requisition_line,
    create_tag_header,
)
from .constants import TEMPLATE_HEADERS
from .lookups import load_lookup_tables
from .models import ProcessingStats
from .runtime import get_resource_path
from .transforms import safe_get
from .validation import validate_csv_structure


def _group_purchase_orders(df: pd.DataFrame) -> list[dict[str, list[list[Any]]]]:
    """Group source rows by Header records in one pass."""
    groups: list[dict[str, list[list[Any]]]] = []
    current: dict[str, list[list[Any]]] | None = None

    for _, row in df.iterrows():
        row_type = str(row.iloc[0]).strip() if not pd.isna(row.iloc[0]) else ""
        row_values = row.tolist()
        if row_type == "Header":
            if current is not None:
                groups.append(current)
            current = {"header": row_values, "lines": [], "line_splits": []}
            continue
        if current is None:
            continue
        if row_type == "Line":
            current["lines"].append(row_values)
        elif row_type == "Line Split":
            current["line_splits"].append(row_values)

    if current is not None:
        groups.append(current)
    return groups


def _build_output_rows(
    purchase_orders: list[dict[str, list[list[Any]]]],
    config: dict[str, Any],
    lookup_tables: dict[str, dict[str, str]],
) -> tuple[list[list[str]], ProcessingStats]:
    """Build output rows and run statistics."""
    output_rows: list[list[str]] = []
    stats = ProcessingStats(total_groups=len(purchase_orders))

    for purchase_order in purchase_orders:
        header_row = purchase_order["header"]
        line_rows = purchase_order["lines"]
        split_rows = purchase_order["line_splits"]
        if not line_rows:
            continue

        is_split_billing = bool(split_rows)
        if is_split_billing:
            stats.split_billing_groups += 1
        else:
            stats.default_billing_groups += 1

        output_rows.append(create_requisition_header(header_row, config))
        output_rows.append(create_tag_header(header_row, config))

        split_rows_by_line: dict[str, list[Any]] = {}
        for split_row in split_rows:
            split_line_number = safe_get(split_row, 3, "1")
            split_rows_by_line.setdefault(split_line_number, split_row)

        for line_number, line_row in enumerate(line_rows, start=1):
            source_line_number = safe_get(line_row, 1, str(line_number))
            split_line_row = split_rows_by_line.get(source_line_number)
            output_rows.append(
                create_requisition_line(
                    header_row,
                    line_row,
                    line_number,
                    config,
                    include_segments=not is_split_billing,
                    lookup_tables=lookup_tables,
                    split_line_row=split_line_row,
                )
            )
            if is_split_billing:
                stats.split_billing_records += 1
            else:
                stats.default_billing_lines += 1

        for split_row in split_rows:
            line_number = safe_get(split_row, 3, "1")
            output_rows.append(
                create_account_allocation(split_row, line_number, config, lookup_tables)
            )
            if is_split_billing:
                stats.split_billing_records += 1

    stats.total_output_records = len(output_rows)
    return output_rows, stats


def _fit_template_headers(columns: int) -> list[list[str]]:
    """Fit generic header rows to the configured output width."""
    return [
        row[:columns] + [""] * max(0, columns - len(row))
        for row in TEMPLATE_HEADERS
    ]


def process_csv_file(
    file_path: str,
    config: dict[str, Any],
    dry_run: bool = False,
) -> tuple[str | None, ProcessingStats]:
    """Process one CSV file and optionally write the generated output."""
    stats = ProcessingStats()
    start_time = time.time()

    try:
        logging.info("Validating input file: %s", file_path)
        is_valid, error_message = validate_csv_structure(file_path)
        if not is_valid:
            stats.errors.append(error_message)
            logging.error("CSV validation failed: %s", error_message)
            return None, stats

        logging.info("Loading lookup tables...")
        lookup_tables = load_lookup_tables(config)
        logging.info("Reading source CSV...")
        source_df = pd.read_csv(file_path, header=None, dtype=object, keep_default_na=False)
        logging.info("Grouping source records...")
        purchase_orders = _group_purchase_orders(source_df)
        output_rows, stats = _build_output_rows(purchase_orders, config, lookup_tables)

        if dry_run:
            logging.info("[DRY RUN] Output CSV will not be written")
            return None, stats
        if not output_rows:
            stats.warnings.append("No data to output")
            return None, stats

        final_output_df = pd.concat(
            [
                pd.DataFrame(_fit_template_headers(config["output"]["columns"])),
                pd.DataFrame(output_rows),
            ],
            ignore_index=True,
        )
        remove_columns = config["output"].get("remove_columns", [])
        if remove_columns:
            final_output_df = final_output_df.drop(columns=remove_columns)

        output_folder = get_resource_path(config["file_paths"]["output_folder"])
        os.makedirs(output_folder, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = os.path.join(
            output_folder,
            f"{config['output']['prefix']}{timestamp}.csv",
        )
        final_output_df.to_csv(output_file, index=False, header=False)
        logging.info("Output saved to: %s", output_file)
        return output_file, stats
    except Exception as exc:
        stats.errors.append(str(exc))
        logging.error("Processing failed: %s", exc, exc_info=True)
        return None, stats
    finally:
        stats.processing_time = time.time() - start_time
