#!/usr/bin/env python3
"""
Schema Version Comparison Tool for BoothInsight Schema Registry

Compares two schema versions and shows differences in metrics.
Useful for reviewing changes between schema versions during PR reviews.

Usage:
    python compare_versions.py <old_schema.json> <new_schema.json>

Example:
    python compare_versions.py schemas/BoothCorp/Alpha/1.0.0.json schemas/BoothCorp/Alpha/2.0.0.json

Exit codes:
    0 - Comparison completed successfully
    1 - Error during execution
"""

import json
import sys
import os
from typing import Dict, List, Set, Tuple, Any


def load_schema(file_path: str) -> Tuple[dict, str]:
    """Load a schema file with error handling."""
    if not os.path.isfile(file_path):
        return None, f"File not found: {file_path}"

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f), None
    except json.JSONDecodeError as e:
        return None, f"Invalid JSON: {e}"
    except Exception as e:
        return None, f"Error reading file: {e}"


def get_metrics_by_canonical(data: dict) -> Dict[str, dict]:
    """Create a dictionary of metrics keyed by canonical_name."""
    metrics = data.get("metrics", [])
    return {m.get("canonical_name"): m for m in metrics}


def compare_metric(old_metric: dict, new_metric: dict) -> List[str]:
    """Compare two metrics and return list of differences."""
    differences = []
    all_keys = set(old_metric.keys()) | set(new_metric.keys())

    for key in sorted(all_keys):
        old_val = old_metric.get(key)
        new_val = new_metric.get(key)

        if old_val != new_val:
            differences.append(f"  {key}: {old_val} → {new_val}")

    return differences


def format_metric_summary(metric: dict) -> str:
    """Format a metric as a short summary string."""
    return (
        f"{metric.get('canonical_name')} "
        f"({metric.get('data_type')}, {metric.get('category')})"
    )


def compare_schemas(old_data: dict, new_data: dict) -> dict:
    """
    Compare two schema versions.

    Returns a dictionary with:
        - added: metrics in new but not in old
        - removed: metrics in old but not in new
        - modified: metrics that changed
        - unchanged: metrics that stayed the same
        - metadata_changes: changes to schema_metadata
    """
    old_metrics = get_metrics_by_canonical(old_data)
    new_metrics = get_metrics_by_canonical(new_data)

    old_names = set(old_metrics.keys())
    new_names = set(new_metrics.keys())

    added = new_names - old_names
    removed = old_names - new_names
    common = old_names & new_names

    modified = {}
    unchanged = set()

    for name in common:
        differences = compare_metric(old_metrics[name], new_metrics[name])
        if differences:
            modified[name] = differences
        else:
            unchanged.add(name)

    # Compare metadata
    old_meta = old_data.get("schema_metadata", {})
    new_meta = new_data.get("schema_metadata", {})
    metadata_changes = []

    for key in set(old_meta.keys()) | set(new_meta.keys()):
        old_val = old_meta.get(key)
        new_val = new_meta.get(key)
        if old_val != new_val:
            metadata_changes.append(f"{key}: {old_val} → {new_val}")

    return {
        "added": added,
        "removed": removed,
        "modified": modified,
        "unchanged": unchanged,
        "metadata_changes": metadata_changes,
        "old_metrics": old_metrics,
        "new_metrics": new_metrics
    }


def print_comparison(old_path: str, new_path: str, comparison: dict):
    """Print a formatted comparison report."""
    print("=" * 70)
    print("SCHEMA VERSION COMPARISON")
    print("=" * 70)
    print(f"\nOld: {old_path}")
    print(f"New: {new_path}")
    print()

    # Metadata changes
    if comparison["metadata_changes"]:
        print("-" * 40)
        print("METADATA CHANGES")
        print("-" * 40)
        for change in comparison["metadata_changes"]:
            print(f"  {change}")
        print()

    # Summary statistics
    print("-" * 40)
    print("SUMMARY")
    print("-" * 40)
    print(f"  Added metrics:     {len(comparison['added'])}")
    print(f"  Removed metrics:   {len(comparison['removed'])}")
    print(f"  Modified metrics:  {len(comparison['modified'])}")
    print(f"  Unchanged metrics: {len(comparison['unchanged'])}")
    print()

    # Added metrics
    if comparison["added"]:
        print("-" * 40)
        print("ADDED METRICS")
        print("-" * 40)
        for name in sorted(comparison["added"]):
            metric = comparison["new_metrics"][name]
            print(f"  + {format_metric_summary(metric)}")
            print(f"      sparkplug: {metric.get('sparkplug_name')}")
        print()

    # Removed metrics
    if comparison["removed"]:
        print("-" * 40)
        print("REMOVED METRICS")
        print("-" * 40)
        for name in sorted(comparison["removed"]):
            metric = comparison["old_metrics"][name]
            print(f"  - {format_metric_summary(metric)}")
            print(f"      sparkplug: {metric.get('sparkplug_name')}")
        print()

    # Modified metrics
    if comparison["modified"]:
        print("-" * 40)
        print("MODIFIED METRICS")
        print("-" * 40)
        for name in sorted(comparison["modified"].keys()):
            print(f"  ~ {name}")
            for diff in comparison["modified"][name]:
                print(f"    {diff}")
        print()

    # No changes
    if not comparison["added"] and not comparison["removed"] and not comparison["modified"]:
        if not comparison["metadata_changes"]:
            print("No differences found between schemas.")
        else:
            print("No metric differences found (only metadata changed).")

    print("=" * 70)


def main():
    if len(sys.argv) != 3:
        print("Usage: python compare_versions.py <old_schema.json> <new_schema.json>")
        print()
        print("Example:")
        print("  python compare_versions.py schemas/BoothCorp/Alpha/1.0.0.json schemas/BoothCorp/Alpha/2.0.0.json")
        sys.exit(1)

    old_path = sys.argv[1]
    new_path = sys.argv[2]

    # Load schemas
    old_data, old_error = load_schema(old_path)
    if old_error:
        print(f"Error loading old schema: {old_error}")
        sys.exit(1)

    new_data, new_error = load_schema(new_path)
    if new_error:
        print(f"Error loading new schema: {new_error}")
        sys.exit(1)

    # Compare
    comparison = compare_schemas(old_data, new_data)

    # Print report
    print_comparison(old_path, new_path, comparison)

    sys.exit(0)


if __name__ == "__main__":
    main()
