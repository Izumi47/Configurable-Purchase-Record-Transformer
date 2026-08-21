# Mappings

This folder is reserved for user-provided lookup CSV or Excel files. No mapping files are included, and all files added here are ignored by Git.

## Neutral lookup names

The transformation code recognizes these optional lookup names:

| Lookup name | Key/value purpose |
| --- | --- |
| `chart_of_account` | source chart-of-account key to target name |
| `supplier` | source supplier key to target supplier value |
| `segment_2_primary` | primary Segment 2 translation for a configured source group |
| `segment_2_fallback` | optional blank-value fallback for that primary group |
| `segment_2_general` | Segment 2 translation for another configured source group |
| `segment_2_project` | Segment 2 translation for a project-style source group |
| `segment_3` | Segment 3 translation |
| `product` | product or commodity translation |
| `account` | account translation before padding |

Each definition must identify either one exact `file` or `file_keywords` plus `search_folder`. Paths are resolved relative to the project base path. Excel definitions may specify `sheet`; CSV definitions use the file itself. Column indexes are zero-based.

## File contract

Every lookup file should contain at least two usable columns:

1. source key
2. target value

Set `has_header` or `header_rows` to match the file. Use `normalize_keys` only when leading zeros are not significant. Use `match_normalized_keys` for an explicit punctuation-insensitive fallback. Use `preserve_blank_values` only when a blank target value has meaning.

Configured lookup failures are fatal so the application cannot silently produce a partially translated file. Keep real mapping files outside source control and review them before each operational run.
