from __future__ import annotations

import argparse
import logging
import os
import sys
from datetime import datetime

from purchase_transformer import (
    ConfigValidator,
    DEFAULT_CONFIG,
    find_csv_files,
    load_config_from_file,
    merge_configs,
    print_processing_report,
    process_csv_file,
    save_config_template,
    setup_logging,
)
from purchase_transformer.runtime import log_step


def create_argument_parser() -> argparse.ArgumentParser:
    """Create the command-line interface."""
    parser = argparse.ArgumentParser(
        description="Configurable Purchase Record Transformer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python main.py
    python main.py --config config.json
    python main.py --config config.json --dry-run --verbose
    python main.py --pattern "*.csv" --dry-run
    python main.py --validate-config config.json
    python main.py --save-config-template
        """,
    )
    parser.add_argument("--config", "-c", help="Path to a JSON or YAML configuration file")
    parser.add_argument(
        "--pattern", "-p",
        help="CSV glob pattern; overrides config and disables filename keywords",
    )
    parser.add_argument("--output-folder", "-o", help="Output folder override")
    parser.add_argument("--dry-run", action="store_true", help="Build records without writing CSV")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable DEBUG logging")
    parser.add_argument(
        "--save-config-template",
        action="store_true",
        help="Write safe built-in defaults to config.generated.json and exit",
    )
    parser.add_argument(
        "--validate-config",
        help="Validate a complete configuration file and exit",
    )
    return parser


def main() -> int:
    """Run the configured transformation workflow."""
    args = create_argument_parser().parse_args()

    if args.save_config_template:
        save_config_template()
        return 0

    if args.validate_config:
        try:
            loaded = load_config_from_file(args.validate_config)
            is_valid, errors = ConfigValidator.validate(loaded)
        except Exception as exc:
            print(f"Configuration validation error: {exc}")
            return 1
        if is_valid:
            print(f"Configuration is valid: {args.validate_config}")
            return 0
        print("Configuration validation failed:")
        for error in errors:
            print(f"  - {error}")
        return 1

    config = merge_configs(DEFAULT_CONFIG, {})
    if args.config:
        try:
            loaded = load_config_from_file(args.config)
            config = merge_configs(config, loaded)
            print(f"Loaded configuration from: {args.config}")
        except Exception as exc:
            print(f"Failed to load configuration: {exc}")
            return 1

    if args.pattern:
        config["file_paths"]["source_csv_pattern"] = args.pattern
        config["file_paths"]["source_csv_keywords"] = []
    if args.output_folder:
        config["file_paths"]["output_folder"] = args.output_folder

    is_valid, errors = ConfigValidator.validate(config)
    if not is_valid:
        print("Configuration validation failed:")
        for error in errors:
            print(f"  - {error}")
        return 1

    log_level = "DEBUG" if args.verbose else config["logging"]["level"]
    log_file = setup_logging(
        config["file_paths"]["log_folder"],
        log_level,
        config["logging"].get("console_output", True),
    )
    logging.info("=" * 60)
    logging.info("Configurable Purchase Record Transformer - Processing Started")
    logging.info("Configuration: %s", args.config or "Built-in defaults")
    logging.info("Input folder: %s", config["file_paths"]["input_folder"])
    logging.info("Search pattern: %s", config["file_paths"].get("source_csv_pattern", ""))
    logging.info("Dry run: %s", "Yes" if args.dry_run else "No")
    logging.info("Log file: %s", log_file)

    log_step("Finding input CSV files")
    csv_files = find_csv_files(config)
    if not csv_files:
        logging.error(
            "No CSV files found under %s matching pattern=%s keywords=%s",
            config["file_paths"]["input_folder"],
            config["file_paths"].get("source_csv_pattern", ""),
            config["file_paths"].get("source_csv_keywords", []),
        )
        return 1

    latest_file = max(csv_files, key=os.path.getmtime)
    logging.info(
        "Found %s matching file(s); processing latest: %s",
        len(csv_files),
        os.path.basename(latest_file),
    )
    logging.info("Latest file modified: %s", datetime.fromtimestamp(os.path.getmtime(latest_file)))

    output_file, stats = process_csv_file(latest_file, config, args.dry_run)
    print_processing_report(stats, output_file)
    return 1 if stats.errors else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("Process interrupted by user")
        sys.exit(1)
    except Exception as exc:
        logging.error("Fatal error: %s", exc, exc_info=True)
        sys.exit(1)
