#!/usr/bin/env python3
"""
Duplicate Canonical Name Checker for BoothInsight Schema Registry

Checks for duplicate canonical_name values across all schema files.
This helps ensure that canonical names remain unique identifiers across
the entire schema registry, enabling proper metric aggregation.

Note: Some canonical names ARE expected to be duplicated across different
device models (e.g., 'device_online' exists in multiple devices). This tool
reports these for awareness but this is valid behavior for cross-device
analytics.

Usage:
    python check_duplicates.py <schemas_directory>

Exit codes:
    0 - Check completed (duplicates may exist but are informational)
    1 - Error during execution
"""

import json
import sys
import os
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple


def load_schema(file_path: str) -> Tuple[dict, str]:
    """Load a schema file and return its data with error handling."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f), None
    except json.JSONDecodeError as e:
        return None, f"Invalid JSON: {e}"
    except Exception as e:
        return None, f"Error reading file: {e}"


def find_schema_files(directory: str) -> List[str]:
    """Find all JSON schema files in the schemas directory."""
    schema_files = []
    schemas_dir = directory

    # If directory doesn't end with 'schemas', look for it
    if not directory.endswith("schemas"):
        potential_schemas = os.path.join(directory, "schemas")
        if os.path.isdir(potential_schemas):
            schemas_dir = potential_schemas

    if not os.path.isdir(schemas_dir):
        return []

    for root, dirs, files in os.walk(schemas_dir):
        # Skip hidden directories
        dirs[:] = [d for d in dirs if not d.startswith(".")]

        for file in files:
            if file.endswith(".json"):
                schema_files.append(os.path.join(root, file))

    return schema_files


def extract_canonical_names(file_path: str, data: dict) -> List[Tuple[str, str, str]]:
    """
    Extract canonical names from a schema file.

    Returns:
        List of tuples: (canonical_name, sparkplug_name, file_path)
    """
    names = []
    metrics = data.get("metrics", [])
    metadata = data.get("schema_metadata", {})

    device_id = f"{metadata.get('make', 'Unknown')}/{metadata.get('model', 'Unknown')}"

    for metric in metrics:
        canonical = metric.get("canonical_name", "")
        sparkplug = metric.get("sparkplug_name", "")
        if canonical:
            names.append((canonical, sparkplug, device_id, file_path))

    return names


def check_duplicates(directory: str) -> Dict[str, List[Tuple[str, str, str]]]:
    """
    Check for duplicate canonical names across all schemas.

    Returns:
        Dictionary mapping canonical_name to list of (sparkplug_name, device_id, file_path)
    """
    canonical_map = defaultdict(list)
    schema_files = find_schema_files(directory)

    if not schema_files:
        print(f"No schema files found in: {directory}")
        return {}

    for file_path in schema_files:
        data, error = load_schema(file_path)
        if error:
            print(f"Warning: Skipping {file_path}: {error}")
            continue

        names = extract_canonical_names(file_path, data)
        for canonical, sparkplug, device_id, fpath in names:
            canonical_map[canonical].append((sparkplug, device_id, fpath))

    return canonical_map


def main():
    if len(sys.argv) < 2:
        print("Usage: python check_duplicates.py <schemas_directory>")
        sys.exit(1)

    directory = sys.argv[1]

    if not os.path.isdir(directory):
        print(f"Error: Directory not found: {directory}")
        sys.exit(1)

    print(f"Checking for duplicate canonical names in: {directory}\n")

    canonical_map = check_duplicates(directory)

    if not canonical_map:
        sys.exit(1)

    # Separate into duplicates and unique
    duplicates = {k: v for k, v in canonical_map.items() if len(v) > 1}
    unique_count = len([k for k, v in canonical_map.items() if len(v) == 1])

    # Report summary
    print(f"Total canonical names found: {len(canonical_map)}")
    print(f"Unique canonical names: {unique_count}")
    print(f"Shared canonical names: {len(duplicates)}")
    print()

    if duplicates:
        print("=" * 60)
        print("SHARED CANONICAL NAMES (used by multiple devices)")
        print("=" * 60)
        print()
        print("Note: Shared canonical names across devices enable cross-device")
        print("analytics. This is expected and valid behavior.")
        print()

        for canonical_name, occurrences in sorted(duplicates.items()):
            print(f"'{canonical_name}' ({len(occurrences)} occurrences):")
            for sparkplug, device_id, file_path in occurrences:
                # Get relative path for cleaner output
                rel_path = file_path
                if "schemas" in file_path:
                    rel_path = file_path[file_path.index("schemas"):]
                print(f"  - {device_id}")
                print(f"    Sparkplug: {sparkplug}")
            print()

        # Check for potential issues - same device with duplicate canonical names
        print("=" * 60)
        print("CHECKING FOR ISSUES (same device with duplicate names)")
        print("=" * 60)
        print()

        issues_found = False
        for canonical_name, occurrences in duplicates.items():
            # Group by file path (same schema file)
            by_file = defaultdict(list)
            for sparkplug, device_id, file_path in occurrences:
                by_file[file_path].append((sparkplug, canonical_name))

            for file_path, entries in by_file.items():
                if len(entries) > 1:
                    issues_found = True
                    print(f"ERROR: Duplicate canonical_name '{canonical_name}' in same file:")
                    print(f"  File: {file_path}")
                    for sparkplug, _ in entries:
                        print(f"    - {sparkplug}")
                    print()

        if not issues_found:
            print("No issues found. All duplicates are cross-device (expected behavior).")

    print("\nCheck completed.")
    sys.exit(0)


if __name__ == "__main__":
    main()
