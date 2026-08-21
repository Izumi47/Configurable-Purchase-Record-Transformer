from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

import pandas as pd

from .runtime import get_base_path

SUPPORTED_LOOKUP_EXTENSIONS = {".csv", ".xlsx", ".xlsm", ".xltx", ".xltm"}


def _normalize_lookup_search_text(value: str) -> str:
    return " ".join(re.sub(r"[^0-9a-z]+", " ", str(value).lower()).split())


def normalize_lookup_match_key(value: str) -> str:
    return re.sub(r"[^0-9A-Za-z]+", "", str(value).upper())


def _resolve_lookup_file_path(base_path: Path, table_name: str, table_config: dict[str, Any]) -> Path:
    file_keywords = table_config.get("file_keywords")
    if file_keywords:
        raw_keywords = [file_keywords] if isinstance(file_keywords, str) else file_keywords
        if not isinstance(raw_keywords, list):
            raise ValueError(
                f"Lookup file keywords for '{table_name}' must be a string or list"
            )
        normalized_keywords = [
            _normalize_lookup_search_text(keyword)
            for keyword in raw_keywords
            if str(keyword).strip()
        ]
        if not normalized_keywords:
            raise ValueError(f"Lookup file keywords are empty for '{table_name}'")

        search_path = Path(get_base_path()) / table_config.get("search_folder", "Mappings")
        if not search_path.exists():
            raise FileNotFoundError(
                f"Lookup search folder not found for '{table_name}': {search_path}"
            )
        matching_files = [
            candidate
            for candidate in sorted(search_path.iterdir())
            if candidate.is_file()
            and candidate.suffix.lower() in SUPPORTED_LOOKUP_EXTENSIONS
            and all(
                keyword in _normalize_lookup_search_text(candidate.name)
                for keyword in normalized_keywords
            )
        ]
        if not matching_files:
            raise FileNotFoundError(
                f"Lookup file not found for '{table_name}' in {search_path} using keywords: "
                + ", ".join(str(keyword) for keyword in raw_keywords)
            )
        if len(matching_files) > 1:
            raise RuntimeError(
                f"Multiple lookup files matched for '{table_name}': "
                + ", ".join(path.name for path in matching_files)
            )
        return matching_files[0]

    file_value = table_config.get("file")
    if not file_value:
        raise ValueError(
            f"Lookup '{table_name}' requires either file or file_keywords"
        )
    file_path = Path(str(file_value))
    if not file_path.is_absolute():
        file_path = base_path / file_path
    if not file_path.exists() or not file_path.is_file():
        raise FileNotFoundError(f"Lookup file not found for '{table_name}': {file_path}")
    return file_path


def _read_lookup_frame(file_path: Path, table_config: dict[str, Any]) -> pd.DataFrame:
    sheet_name = table_config.get("sheet")
    if file_path.suffix.lower() == ".csv":
        return pd.read_csv(file_path, header=None, dtype=object, keep_default_na=False)
    return pd.read_excel(
        file_path,
        sheet_name=sheet_name if sheet_name else 0,
        header=None,
        dtype=object,
        keep_default_na=False,
    )


def load_lookup_tables(config: dict[str, Any]) -> dict[str, dict[str, str]]:
    """Load configured key/value lookups, failing safely on invalid files."""
    tables: dict[str, dict[str, str]] = {}
    base_path = Path(get_base_path())

    for table_name, table_config in config.get("lookup_tables", {}).items():
        if not isinstance(table_config, dict):
            raise ValueError(f"Lookup configuration for '{table_name}' must be an object")
        file_path = _resolve_lookup_file_path(base_path, table_name, table_config)
        logging.info("Loading lookup table '%s' from file: %s", table_name, file_path.name)

        key_column = table_config.get("key_column", 0)
        value_column = table_config.get("value_column", 1)
        if not isinstance(key_column, int) or not isinstance(value_column, int):
            raise ValueError(
                f"Lookup '{table_name}' key_column and value_column must be integers"
            )
        header_rows = table_config.get("header_rows")
        if header_rows is None:
            header_rows = 1 if table_config.get("has_header", True) else 0
        if not isinstance(header_rows, int) or header_rows < 0:
            raise ValueError(f"Lookup '{table_name}' header_rows must be non-negative")

        try:
            frame = _read_lookup_frame(file_path, table_config)
            required_column = max(key_column, value_column)
            if required_column >= frame.shape[1]:
                raise ValueError(
                    f"requires column index {required_column}, but file has {frame.shape[1]} columns"
                )

            mapping: dict[str, str] = {}
            normalized_mapping: dict[str, str] = {}
            normalize_keys = bool(table_config.get("normalize_keys", False))
            match_normalized_keys = bool(table_config.get("match_normalized_keys", False))
            preserve_blank_values = bool(table_config.get("preserve_blank_values", False))

            for row_number, row in enumerate(frame.itertuples(index=False, name=None)):
                if row_number < header_rows:
                    continue
                key_raw = row[key_column]
                value_raw = row[value_column]
                if key_raw is None or str(key_raw).strip() == "":
                    continue

                key = str(key_raw).strip()
                if normalize_keys:
                    key = key.lstrip("0") or "0"
                if value_raw is None or str(value_raw).strip() == "":
                    if not preserve_blank_values:
                        continue
                    mapped_value = ""
                else:
                    mapped_value = str(value_raw).strip()

                mapping[key] = mapped_value
                if match_normalized_keys:
                    normalized_key = normalize_lookup_match_key(key)
                    if normalized_key:
                        existing = normalized_mapping.get(normalized_key)
                        if existing is not None and existing != mapped_value:
                            raise ValueError(
                                f"conflicting normalized key matches for '{normalized_key}'"
                            )
                        normalized_mapping[normalized_key] = mapped_value

            if not mapping:
                raise ValueError("lookup loaded zero entries")
            tables[table_name] = mapping
            if match_normalized_keys:
                tables[f"{table_name}__normalized"] = normalized_mapping
            logging.info("Loaded '%s' lookup: %s entries", table_name, len(mapping))
        except Exception as exc:
            raise RuntimeError(
                f"Failed to load lookup table '{table_name}' from {file_path}: {exc}"
            ) from exc

    return tables
