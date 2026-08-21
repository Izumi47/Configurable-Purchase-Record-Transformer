from __future__ import annotations

import re
from typing import Any


def safe_get(row: Any, index: int, default: str = "") -> str:
    """Return a trimmed string from a row or a default for missing values."""
    try:
        value = row[index]
    except (IndexError, KeyError, TypeError):
        return default
    if value is None:
        return default

    try:
        import pandas as pd
        if pd.isna(value):
            return default
    except Exception:
        pass

    text = str(value).strip()
    return default if text == "" and default != "" else text


def pad_segment(value: Any, config: dict[str, Any]) -> str:
    """Pad a value according to the configured length, character, and side."""
    if value is None or str(value).strip() in {"", "0"}:
        return "0"

    padding = config["padding"]
    string_value = str(value).strip()
    if padding["side"] == "left":
        try:
            return str(int(string_value)).zfill(padding["length"])
        except ValueError:
            return string_value.zfill(padding["length"])

    try:
        return str(int(string_value)).ljust(padding["length"], padding["char"])
    except ValueError:
        return string_value.ljust(padding["length"], padding["char"])


def add_prefix(value: str, config: dict[str, Any]) -> str:
    """Apply an optional configured prefix to a nonblank value."""
    prefix = str(config.get("supplier", {}).get("prefix", ""))
    if not value or not config.get("supplier", {}).get("apply_prefix", False) or not prefix:
        return value
    return value if value.startswith(prefix) else f"{prefix}{value}"


def lookup_exact_value(raw_value: Any, lookup_dict: dict[str, str], default: str | None = None) -> str:
    """Translate an exact key, preserving the source value on a miss by default."""
    value = str(raw_value).strip() if raw_value is not None else ""
    if value == "":
        return "" if default is None else default
    if value in lookup_dict:
        return lookup_dict[value]
    return value if default is None else default


def lookup_value_with_normalized_fallback(
    raw_value: Any,
    lookup_dict: dict[str, str],
    normalized_lookup_dict: dict[str, str],
    default: str | None = None,
) -> str:
    """Translate exactly first, then use punctuation-insensitive fallback matching."""
    value = str(raw_value).strip() if raw_value is not None else ""
    if value == "":
        return "" if default is None else default
    if value in lookup_dict:
        return lookup_dict[value]
    normalized = re.sub(r"[^0-9A-Za-z]+", "", value.upper())
    if normalized in normalized_lookup_dict:
        return normalized_lookup_dict[normalized]
    return value if default is None else default


def _build_segment_candidates(segment: str) -> list[str]:
    candidates = [segment]
    normalized = segment.lstrip("0") or "0"
    if normalized != segment:
        candidates.append(normalized)
    return candidates


def _lookup_candidates(candidates: list[str], lookup: dict[str, str]) -> tuple[bool, str]:
    for candidate in candidates:
        if candidate in lookup:
            return True, lookup[candidate]
    return False, ""


def transform_supplier_number(
    raw_value: Any,
    lookup_tables: dict[str, dict[str, str]],
    config: dict[str, Any],
) -> str:
    """Translate a supplier key and optionally apply a configured prefix."""
    translated = lookup_exact_value(raw_value, lookup_tables.get("supplier", {}))
    return add_prefix(translated, config)


def transform_chart_of_account(raw_value: Any, lookup_tables: dict[str, dict[str, str]]) -> str:
    """Translate a chart-of-account key."""
    return lookup_exact_value(raw_value, lookup_tables.get("chart_of_account", {}))


def transform_segment_2(
    segment_1: str,
    segment_2: str,
    lookup_tables: dict[str, dict[str, str]],
    config: dict[str, Any],
) -> tuple[str, str]:
    """Route Segment 2 through configured lookup groups."""
    if not segment_2:
        return "", segment_1

    rules = config.get("segment_rules", {})
    candidates = _build_segment_candidates(segment_2)

    primary_segments = {str(value) for value in rules.get("primary_source_segments", [])}
    general_segments = {str(value) for value in rules.get("general_source_segments", [])}
    project_segments = {str(value) for value in rules.get("project_source_segments", [])}

    if segment_1 in primary_segments:
        found, mapped = _lookup_candidates(
            candidates, lookup_tables.get("segment_2_primary", {})
        )
        if found:
            target_segment = str(rules.get("primary_target_segment", "")).strip()
            return mapped, target_segment or segment_1

        found, fallback = _lookup_candidates(
            candidates, lookup_tables.get("segment_2_fallback", {})
        )
        if found and fallback == "":
            return "", segment_1
        return segment_2, segment_1

    if segment_1 in general_segments:
        return lookup_exact_value(segment_2, lookup_tables.get("segment_2_general", {})), segment_1

    if segment_1 in project_segments:
        return lookup_value_with_normalized_fallback(
            segment_2,
            lookup_tables.get("segment_2_project", {}),
            lookup_tables.get("segment_2_project__normalized", {}),
        ), segment_1

    return segment_2, segment_1


def transform_account(raw_value: Any, lookup_tables: dict[str, dict[str, str]], config: dict[str, Any]) -> str:
    """Translate an account value and pad it when nonblank."""
    translated = lookup_exact_value(raw_value, lookup_tables.get("account", {}))
    return pad_segment(translated, config) if translated else ""


def translate_segment(raw_value: Any, lookup_dict: dict[str, str]) -> str:
    """Translate a segment value using an exact lookup."""
    return lookup_exact_value(raw_value, lookup_dict)


def transform_segment_3(
    segment_1: str,
    segment_3: str,
    lookup_tables: dict[str, dict[str, str]],
    config: dict[str, Any],
) -> str:
    """Translate Segment 3 only for configured effective Segment 1 values."""
    allowed_segments = {
        str(value) for value in config.get("segment_rules", {}).get("segment_3_source_segments", [])
    }
    if segment_1 not in allowed_segments:
        return ""
    return translate_segment(segment_3, lookup_tables.get("segment_3", {}))


def resolve_account_segments(
    segment_1: str,
    segment_2: str,
    segment_3: str,
    segment_4: str,
    segment_5: str,
    coa_name: str,
    lookup_tables: dict[str, dict[str, str]],
    config: dict[str, Any],
) -> tuple[str, str, str, str, str]:
    """Resolve Account Segments 1–5 using configuration-driven rules."""
    rules = config.get("segment_rules", {})
    override_keyword = str(rules.get("override_keyword", "")).strip().lower()
    override_segment = str(rules.get("override_segment", "")).strip()
    effective_segment_1 = segment_1
    if override_keyword and override_segment and override_keyword in coa_name.lower():
        effective_segment_1 = override_segment

    effective_segment_2, effective_segment_1 = transform_segment_2(
        effective_segment_1,
        segment_2,
        lookup_tables,
        config,
    )
    effective_segment_3 = transform_segment_3(
        effective_segment_1,
        segment_3,
        lookup_tables,
        config,
    )
    effective_segment_4 = transform_account(segment_4, lookup_tables, config)
    effective_segment_5 = translate_segment(segment_5, lookup_tables.get("product", {}))
    return (
        effective_segment_1,
        effective_segment_2,
        effective_segment_3,
        effective_segment_4,
        effective_segment_5,
    )
