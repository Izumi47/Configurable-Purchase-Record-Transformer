from __future__ import annotations

import glob
import logging
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

_step = 0


def _normalize_search_text(value: str) -> str:
    """Normalize text for case-insensitive filename keyword matching."""
    return " ".join(re.sub(r"[^0-9a-z]+", " ", str(value).lower()).split())


def _normalize_csv_search_keywords(raw_keywords: Any) -> list[str]:
    """Normalize configured CSV filename keywords."""
    if raw_keywords is None:
        return []
    if isinstance(raw_keywords, str):
        candidates = [raw_keywords]
    elif isinstance(raw_keywords, list):
        candidates = [str(keyword) for keyword in raw_keywords]
    else:
        raise ValueError(
            "file_paths.source_csv_keywords must be a string or list of strings"
        )

    return [
        normalized
        for keyword in candidates
        if str(keyword).strip()
        for normalized in [_normalize_search_text(keyword)]
        if normalized
    ]


def get_base_path() -> str:
    """Return the project root or the directory containing a packaged executable."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get_resource_path(relative_path: str) -> str:
    """Resolve a relative runtime path against the project base."""
    path = Path(relative_path)
    if path.is_absolute():
        return str(path)
    return str(Path(get_base_path()) / path)


def setup_logging(log_folder: str, log_level: str, console_output: bool = True) -> str:
    """Configure a daily file log and optional console output."""
    log_path = Path(get_resource_path(log_folder))
    log_path.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d")
    log_file = log_path / f"purchase_transformer_{timestamp}.log"

    handlers: list[logging.Handler] = [
        logging.FileHandler(log_file, mode="a", encoding="utf-8")
    ]
    if console_output:
        handlers.append(logging.StreamHandler(sys.stdout))

    level = getattr(logging, log_level.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(message)s",
        handlers=handlers,
        force=True,
    )
    return str(log_file)


def log_step(message: str) -> None:
    """Log a numbered processing step."""
    global _step
    _step += 1
    logging.info("STEP %s: %s", _step, message)


def find_csv_files(config: dict[str, Any]) -> list[str]:
    """Find CSV files only under the configured input folder."""
    file_paths = config["file_paths"]
    input_folder = Path(get_resource_path(file_paths["input_folder"]))
    pattern = file_paths.get("source_csv_pattern") or "*.csv"
    search_pattern = str(input_folder / "**" / pattern)
    matching_files = [
        path for path in glob.glob(search_pattern, recursive=True) if os.path.isfile(path)
    ]

    keywords = _normalize_csv_search_keywords(file_paths.get("source_csv_keywords"))
    if keywords:
        matching_files = [
            path
            for path in matching_files
            if all(
                keyword in _normalize_search_text(os.path.basename(path))
                for keyword in keywords
            )
        ]

    return sorted(matching_files)
