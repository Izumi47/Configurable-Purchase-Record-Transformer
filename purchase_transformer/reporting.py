from __future__ import annotations

import logging
from typing import Optional

from .models import ProcessingStats


def print_processing_report(
    stats: ProcessingStats,
    output_file: Optional[str] = None,
) -> None:
    """Print and log a noninteractive processing summary."""
    messages = [
        "=" * 60,
        "PROCESSING REPORT",
        "=" * 60,
        f"Processing Time: {stats.processing_time:.2f} seconds",
        "Groups Found:",
        f"  - Default Billing: {stats.default_billing_groups}",
        f"  - Split Billing:   {stats.split_billing_groups}",
        f"  - Total Groups:    {stats.total_groups}",
        "Records Generated:",
        f"  - Default Billing Lines: {stats.default_billing_lines}",
        f"  - Split Billing Records: {stats.split_billing_records}",
        f"  - Total Output Records:  {stats.total_output_records}",
    ]
    if output_file:
        messages.append(f"Output File: {output_file}")
    if stats.warnings:
        messages.append(f"Warnings ({len(stats.warnings)}):")
        messages.extend(f"  - {warning}" for warning in stats.warnings)
    if stats.errors:
        messages.append(f"Errors ({len(stats.errors)}):")
        messages.extend(f"  - {error}" for error in stats.errors)
    messages.append("=" * 60)

    for message in messages:
        print(message)
        if stats.errors and message.startswith("  - "):
            logging.error(message)
        else:
            logging.info(message)
