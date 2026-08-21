from __future__ import annotations

import copy
import importlib
import json
from pathlib import Path
from typing import Any

from .constants import OUTPUT_COLUMNS, TEMPLATE_HEADERS
from .runtime import get_base_path

try:
    import yaml as yaml_module  # pyright: ignore[reportMissingImports]
except ImportError:
    yaml_module = None


DEFAULT_CONFIG: dict[str, Any] = {
    "file_paths": {
        "input_folder": "Inputs",
        "source_csv_pattern": "*.csv",
        "source_csv_keywords": [],
        "output_folder": "Outputs",
        "log_folder": "Logs",
    },
    "output": {
        "columns": OUTPUT_COLUMNS,
        "template_header_rows": len(TEMPLATE_HEADERS),
        "prefix": "transformed_records_",
        "formats": ["csv"],
        "remove_columns": [],
    },
    "supplier": {
        "prefix": "",
        "apply_prefix": False,
    },
    "tag": {
        "object_number": "1",
        "name": "Generic import batch",
    },
    "padding": {
        "length": 10,
        "char": "0",
        "side": "left",
    },
    "defaults": {
        "submit_for_approval": "No",
        "department_name": "Not Applicable",
        "transmission_method": "do_not_transmit",
        "supplier_aux_part_num": "0",
        "confirm_by_hours": "0",
        "order_confirmation_level": "0",
        "chart_of_account": "0",
        "account_segment": "0",
    },
    "segment_rules": {
        "override_keyword": "",
        "override_segment": "",
        "primary_source_segments": [],
        "primary_target_segment": "",
        "general_source_segments": [],
        "project_source_segments": [],
        "segment_3_source_segments": [],
    },
    "logging": {
        "level": "INFO",
        "console_output": True,
    },
    "lookup_tables": {},
}


def _resolve_config_input_path(config_path: str) -> Path:
    """Resolve a config path from the current directory or project base."""
    path = Path(config_path)
    if path.is_absolute():
        return path

    cwd_candidate = Path.cwd() / path
    if cwd_candidate.exists():
        return cwd_candidate

    return Path(get_base_path()) / path


def _resolve_config_output_path(output_path: str) -> Path:
    """Resolve a generated config path relative to the project base."""
    path = Path(output_path)
    return path if path.is_absolute() else Path(get_base_path()) / path


def load_config_from_file(config_path: str) -> dict[str, Any]:
    """Load a JSON or YAML configuration file."""
    path = _resolve_config_input_path(config_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Configuration file not found: {config_path} (resolved to {path})"
        )

    try:
        if path.suffix.lower() == ".json":
            with path.open("r", encoding="utf-8") as file_handle:
                value = json.load(file_handle)
        elif path.suffix.lower() in {".yaml", ".yml"}:
            yaml = yaml_module
            if yaml is None:
                try:
                    yaml = importlib.import_module("yaml")
                except ImportError as exc:
                    raise ImportError(
                        "PyYAML is not installed. Install it with: pip install pyyaml"
                    ) from exc
            with path.open("r", encoding="utf-8") as file_handle:
                value = yaml.safe_load(file_handle)
        else:
            raise ValueError(f"Unsupported config format: {path.suffix}")
    except Exception as exc:
        raise ValueError(f"Failed to parse configuration file: {exc}") from exc

    if not isinstance(value, dict):
        raise ValueError("Configuration root must be an object")
    return value


def save_config_template(output_path: str = "config.generated.json") -> None:
    """Write safe built-in defaults to a generated config file."""
    path = _resolve_config_output_path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file_handle:
        json.dump(DEFAULT_CONFIG, file_handle, indent=2)
        file_handle.write("\n")
    print(f"Configuration template saved to: {path}")


def merge_configs(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Deep-merge an override configuration into a base configuration."""
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = merge_configs(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result
