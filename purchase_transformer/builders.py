from __future__ import annotations

from typing import Any

from .transforms import (
    resolve_account_segments,
    safe_get,
    transform_chart_of_account,
    transform_supplier_number,
)


def create_empty_row(config: dict[str, Any]) -> list[str]:
    """Create an empty output row of the configured width."""
    return [""] * config["output"]["columns"]


def create_requisition_header(header_row: Any, config: dict[str, Any]) -> list[str]:
    """Build a requisition header record from source positions."""
    row = create_empty_row(config)
    defaults = config["defaults"]
    row[0] = "Requisition"
    row[3] = defaults["submit_for_approval"]
    row[6] = defaults["department_name"]
    row[9] = safe_get(header_row, 10)
    row[13] = safe_get(header_row, 7)
    row[23] = safe_get(header_row, 8)
    row[25] = safe_get(header_row, 1)
    return row


def create_tag_header(header_row: Any, config: dict[str, Any]) -> list[str]:
    """Build a generic tag record."""
    row = create_empty_row(config)
    tag_config = config["tag"]
    row[0] = "Tag"
    row[1] = str(tag_config["object_number"])
    row[3] = str(tag_config["name"])
    return row


def _resolve_output_account_segments(
    source_row: Any,
    coa_name: str,
    segment_indexes: tuple[int, int, int, int, int],
    config: dict[str, Any],
    lookup_tables: dict[str, dict[str, str]],
) -> tuple[str, str, str, str, str]:
    """Resolve output Account Segments 1–5 from a source row."""
    if source_row is None:
        default_value = config["defaults"]["account_segment"]
        return (default_value,) * 5

    return resolve_account_segments(
        safe_get(source_row, segment_indexes[0]),
        safe_get(source_row, segment_indexes[1]),
        safe_get(source_row, segment_indexes[2]),
        safe_get(source_row, segment_indexes[3]),
        safe_get(source_row, segment_indexes[4]),
        coa_name,
        lookup_tables,
        config,
    )


def create_requisition_line(
    header_row: Any,
    line_row: Any,
    line_number: int,
    config: dict[str, Any],
    include_segments: bool = True,
    lookup_tables: dict[str, dict[str, str]] | None = None,
    split_line_row: Any = None,
) -> list[str]:
    """Build a requisition line record."""
    row = create_empty_row(config)
    defaults = config["defaults"]
    lookup_tables = lookup_tables or {}

    row[0] = "Requisition Line"
    row[2] = safe_get(line_row, 1, str(line_number))
    row[5] = safe_get(line_row, 2)
    row[7] = safe_get(line_row, 8)
    row[8] = safe_get(line_row, 4)
    row[9] = safe_get(line_row, 3)
    row[10] = safe_get(line_row, 14)
    row[11] = defaults["transmission_method"]
    row[14] = transform_supplier_number(safe_get(header_row, 5), lookup_tables, config)
    row[16] = safe_get(line_row, 5)
    row[17] = safe_get(line_row, 6)
    row[19] = safe_get(header_row, 6)
    row[46] = safe_get(header_row, 3)
    row[49] = safe_get(line_row, 16)
    row[50] = safe_get(line_row, 17)
    row[61] = safe_get(line_row, 19)

    if include_segments:
        row[21] = transform_chart_of_account(safe_get(line_row, 15), lookup_tables)
        row[24:29] = _resolve_output_account_segments(
            line_row,
            row[21],
            (9, 10, 11, 12, 13),
            config,
            lookup_tables,
        )
    else:
        split_coa_raw = safe_get(split_line_row, 15) if split_line_row is not None else ""
        row[21] = (
            transform_chart_of_account(split_coa_raw, lookup_tables)
            if split_coa_raw
            else defaults["chart_of_account"]
        )
        if split_line_row is not None:
            row[24:29] = _resolve_output_account_segments(
                split_line_row,
                row[21],
                (8, 9, 10, 11, 12),
                config,
                lookup_tables,
            )
        else:
            row[24:29] = [defaults["account_segment"]] * 5

    return row


def create_account_allocation(
    line_split_row: Any,
    line_number: str,
    config: dict[str, Any],
    lookup_tables: dict[str, dict[str, str]] | None = None,
) -> list[str]:
    """Build an account allocation record."""
    row = create_empty_row(config)
    lookup_tables = lookup_tables or {}
    row[0] = "Account Allocation"
    row[2] = str(line_number)
    row[3] = safe_get(line_split_row, 6)
    row[4] = safe_get(line_split_row, 7)
    coa_name = transform_chart_of_account(safe_get(line_split_row, 15), lookup_tables)
    row[8:13] = _resolve_output_account_segments(
        line_split_row,
        coa_name,
        (8, 9, 10, 11, 12),
        config,
        lookup_tables,
    )
    return row
