from __future__ import annotations

import re
from typing import Any

import pandas as pd

from .constants import OUTPUT_COLUMNS, TEMPLATE_HEADERS

_PLACEHOLDER_PATTERN = re.compile(r"<[^>\r\n]+>")


class ConfigValidator:
    """Validate configuration and report actionable errors."""

    REQUIRED_KEYS = {
        "file_paths": ["input_folder", "output_folder", "log_folder"],
        "output": ["columns", "template_header_rows", "prefix"],
        "supplier": ["prefix", "apply_prefix"],
        "tag": ["object_number", "name"],
        "padding": ["length", "char", "side"],
        "defaults": ["submit_for_approval", "department_name", "transmission_method"],
        "logging": ["level"],
    }

    @staticmethod
    def _find_placeholders(value: Any, path: str = "config") -> list[str]:
        found: list[str] = []
        if isinstance(value, dict):
            for key, child in value.items():
                found.extend(ConfigValidator._find_placeholders(child, f"{path}.{key}"))
        elif isinstance(value, list):
            for index, child in enumerate(value):
                found.extend(ConfigValidator._find_placeholders(child, f"{path}[{index}]"))
        elif isinstance(value, str) and _PLACEHOLDER_PATTERN.search(value):
            found.append(f"{path}={value!r}")
        return found

    @staticmethod
    def validate(config: dict[str, Any]) -> tuple[bool, list[str]]:
        errors: list[str] = []
        if not isinstance(config, dict):
            return False, ["Configuration root must be an object"]

        placeholders = ConfigValidator._find_placeholders(config)
        if placeholders:
            errors.append(
                "Replace unresolved configuration placeholders before running: "
                + ", ".join(placeholders)
            )

        for section, keys in ConfigValidator.REQUIRED_KEYS.items():
            if section not in config or not isinstance(config[section], dict):
                errors.append(f"Missing section: '{section}'")
                continue
            for key in keys:
                if key not in config[section]:
                    errors.append(f"Missing key: '{section}.{key}'")

        file_paths = config.get("file_paths", {})
        if isinstance(file_paths, dict):
            if not str(file_paths.get("input_folder", "")).strip():
                errors.append("file_paths.input_folder must not be blank")
            if not file_paths.get("source_csv_pattern") and not file_paths.get("source_csv_keywords"):
                errors.append(
                    "At least one of file_paths.source_csv_pattern or "
                    "file_paths.source_csv_keywords is required"
                )
            keywords = file_paths.get("source_csv_keywords")
            if keywords is not None and not isinstance(keywords, (str, list)):
                errors.append(
                    "file_paths.source_csv_keywords must be a string or list of strings"
                )
            elif isinstance(keywords, list) and any(not str(value).strip() for value in keywords):
                errors.append("file_paths.source_csv_keywords cannot contain blank values")

        output = config.get("output", {})
        if isinstance(output, dict):
            columns = output.get("columns")
            if not isinstance(columns, int) or columns < 1:
                errors.append("output.columns must be a positive integer")
            elif columns < 1:
                errors.append("output.columns must be at least 1")
            header_rows = output.get("template_header_rows")
            if header_rows != len(TEMPLATE_HEADERS):
                errors.append(
                    f"output.template_header_rows must be {len(TEMPLATE_HEADERS)}"
                )
            remove_columns = output.get("remove_columns", [])
            if not isinstance(remove_columns, list) or any(
                not isinstance(index, int) or index < 0 or index >= OUTPUT_COLUMNS
                for index in remove_columns
            ):
                errors.append(
                    "output.remove_columns must contain only valid zero-based column indexes"
                )

        padding = config.get("padding", {})
        if isinstance(padding, dict):
            if padding.get("side") not in {"left", "right"}:
                errors.append("padding.side must be 'left' or 'right'")
            if not isinstance(padding.get("length"), int) or padding.get("length") < 1:
                errors.append("padding.length must be a positive integer")
            if not isinstance(padding.get("char"), str) or len(padding.get("char", "")) != 1:
                errors.append("padding.char must be exactly one character")

        logging_config = config.get("logging", {})
        if isinstance(logging_config, dict) and logging_config.get("level") not in {
            "DEBUG", "INFO", "WARNING", "ERROR"
        }:
            errors.append("logging.level must be DEBUG, INFO, WARNING, or ERROR")

        segment_rules = config.get("segment_rules", {})
        if segment_rules and not isinstance(segment_rules, dict):
            errors.append("segment_rules must be an object")
        elif isinstance(segment_rules, dict):
            for key in (
                "primary_source_segments",
                "general_source_segments",
                "project_source_segments",
                "segment_3_source_segments",
            ):
                if key in segment_rules and not isinstance(segment_rules[key], list):
                    errors.append(f"segment_rules.{key} must be a list")

        return not errors, errors


def validate_csv_structure(file_path: str) -> tuple[bool, str]:
    """Validate that a source CSV is readable and has expected record types."""
    try:
        frame = pd.read_csv(file_path, header=None, nrows=10)
        if frame.empty:
            return False, "CSV file is empty"
        if 0 not in frame.columns:
            return False, "CSV file has no first column for record types"

        record_types = set(frame[0].astype(str).str.strip().unique())
        expected_types = {"Header", "Line", "Line Split"}
        if not record_types & expected_types:
            return False, f"No expected record types found. Expected: {sorted(expected_types)}"
        return True, ""
    except Exception as exc:
        return False, f"Error reading CSV: {exc}"
