from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ProcessingStats:
    """Statistics collected during one processing run."""

    total_groups: int = 0
    default_billing_groups: int = 0
    split_billing_groups: int = 0
    default_billing_lines: int = 0
    split_billing_records: int = 0
    total_output_records: int = 0
    processing_time: float = 0.0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
