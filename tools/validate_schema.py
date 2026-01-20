#!/usr/bin/env python3
"""
Schema Validator for BoothInsight Schema Registry

Validates JSON schema files against the specification:
- JSON structure validation using jsonschema
- File path matches metadata (make/model/version)
- Required fields are present
- Valid categories and data types

Usage:
    python validate_schema.py <path_to_schema.json>
    python validate_schema.py <directory>  # Validates all .json files recursively

Exit codes:
    0 - All validations passed
    1 - Validation errors found
"""

import json
import sys
import os
import re
import hashlib
from pathlib import Path
from typing import List, Tuple

try:
    from jsonschema import validate, ValidationError, Draft7Validator
except ImportError:
    print("Error: jsonschema package not installed. Run: pip install jsonschema")
    sys.exit(1)

# Valid values for constrained fields
VALID_CATEGORIES = {
    "hardware",      # Device info, PLC info, firmware
    "setpoints",     # Operational write setpoints
    "historical",    # Runtime hours, counters
    "energy",        # Gas and electricity metering
    "heating",       # Burner/heating system
    "operations",    # Sensors, outputs, operational reads
    "alarms",        # Alarm states and buffers
    "diagnostics"    # Error codes, diagnostic info
}
VALID_DATA_TYPES = {"float", "int", "bool", "string"}
VALID_AGGREGATION_METHODS = {"avg", "sum", "min", "max", "last", "count"}

# Semantic version regex
SEMVER_PATTERN = re.compile(r"^\d+\.\d+\.\d+$")

# JSON Schema for schema files
SCHEMA_DEFINITION = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "type": "object",
    "required": ["schema_metadata", "metrics"],
    "properties": {
        "schema_metadata": {
            "type": "object",
            "required": ["make", "model", "schema_version", "release_date", "author", "description", "schema_hash"],
            "properties": {
                "make": {"type": "string", "minLength": 1},
                "model": {"type": "string", "minLength": 1},
                "schema_version": {"type": "string", "pattern": "^\\d+\\.\\d+\\.\\d+$"},
                "release_date": {"type": "string", "pattern": "^\\d{4}-\\d{2}-\\d{2}$"},
                "author": {"type": "string", "minLength": 1},
                "description": {"type": "string"},
                "schema_hash": {"type": "string", "pattern": "^[a-f0-9]{12}$"}
            },
            "additionalProperties": False
        },
        "metrics": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": [
                    "sparkplug_name",
                    "canonical_name",
                    "display_name",
                    "category",
                    "data_type",
                    "unit",
                    "aggregation_method",
                    "is_cumulative",
                    "is_event",
                    "dashboard_priority"
                ],
                "properties": {
                    "sparkplug_name": {"type": "string", "minLength": 1},
                    "canonical_name": {"type": "string", "pattern": "^[a-z][a-z0-9_]*$"},
                    "display_name": {"type": "string", "minLength": 1},
                    "category": {"type": "string", "enum": list(VALID_CATEGORIES)},
                    "data_type": {"type": "string", "enum": list(VALID_DATA_TYPES)},
                    "unit": {"type": "string"},
                    "value_min": {"type": ["number", "null"]},
                    "value_max": {"type": ["number", "null"]},
                    "aggregation_method": {"type": "string", "enum": list(VALID_AGGREGATION_METHODS)},
                    "is_cumulative": {"type": "boolean"},
                    "is_event": {"type": "boolean"},
                    "dashboard_priority": {"type": "integer", "minimum": 1}
                },
                "additionalProperties": False
            }
        }
    },
    "additionalProperties": False
}


def validate_json_structure(data: dict) -> List[str]:
    """Validate JSON structure against the schema definition."""
    errors = []
    validator = Draft7Validator(SCHEMA_DEFINITION)

    for error in validator.iter_errors(data):
        path = " -> ".join(str(p) for p in error.absolute_path) if error.absolute_path else "root"
        errors.append(f"Schema validation error at '{path}': {error.message}")

    return errors


def validate_path_matches_metadata(file_path: str, data: dict) -> List[str]:
    """Validate that file path matches schema metadata."""
    errors = []

    # Normalize path separators
    normalized_path = file_path.replace("\\", "/")

    # Extract expected values from path
    # Expected format: .../schemas/{make}/{model}/{version}.json
    parts = normalized_path.split("/")

    # Find 'schemas' directory in path
    try:
        schemas_idx = parts.index("schemas")
        if len(parts) < schemas_idx + 4:
            errors.append(f"Invalid path structure. Expected: schemas/{{make}}/{{model}}/{{version}}.json")
            return errors

        path_make = parts[schemas_idx + 1]
        path_model = parts[schemas_idx + 2]
        path_version = parts[schemas_idx + 3].replace(".json", "")

    except ValueError:
        # 'schemas' not in path - might be running from different directory
        # Try to extract from last 3 components
        if len(parts) >= 3:
            path_make = parts[-3]
            path_model = parts[-2]
            path_version = parts[-1].replace(".json", "")
        else:
            errors.append("Cannot determine make/model/version from file path")
            return errors

    # Get metadata values
    metadata = data.get("schema_metadata", {})
    meta_make = metadata.get("make", "")
    meta_model = metadata.get("model", "")
    meta_version = metadata.get("schema_version", "")

    # Compare path vs metadata
    if path_make != meta_make:
        errors.append(f"Path make '{path_make}' does not match metadata make '{meta_make}'")

    if path_model != meta_model:
        errors.append(f"Path model '{path_model}' does not match metadata model '{meta_model}'")

    if path_version != meta_version:
        errors.append(f"Path version '{path_version}' does not match metadata schema_version '{meta_version}'")

    return errors


def validate_semantic_version(data: dict) -> List[str]:
    """Validate schema_version follows semantic versioning."""
    errors = []
    version = data.get("schema_metadata", {}).get("schema_version", "")

    if not SEMVER_PATTERN.match(version):
        errors.append(f"schema_version '{version}' must follow semantic versioning (X.Y.Z)")

    return errors


def validate_canonical_names_unique(data: dict) -> List[str]:
    """Validate that canonical names are unique within the schema."""
    errors = []
    metrics = data.get("metrics", [])

    seen_names = {}
    for idx, metric in enumerate(metrics):
        canonical = metric.get("canonical_name", "")
        if canonical in seen_names:
            errors.append(
                f"Duplicate canonical_name '{canonical}' found at metrics[{idx}] "
                f"(first occurrence at metrics[{seen_names[canonical]}])"
            )
        else:
            seen_names[canonical] = idx

    return errors


def validate_sparkplug_names_unique(data: dict) -> List[str]:
    """Validate that sparkplug names are unique within the schema."""
    errors = []
    metrics = data.get("metrics", [])

    seen_names = {}
    for idx, metric in enumerate(metrics):
        sparkplug = metric.get("sparkplug_name", "")
        if sparkplug in seen_names:
            errors.append(
                f"Duplicate sparkplug_name '{sparkplug}' found at metrics[{idx}] "
                f"(first occurrence at metrics[{seen_names[sparkplug]}])"
            )
        else:
            seen_names[sparkplug] = idx

    return errors


def validate_value_ranges(data: dict) -> List[str]:
    """Validate that value_min <= value_max when both are specified."""
    errors = []
    metrics = data.get("metrics", [])

    for idx, metric in enumerate(metrics):
        value_min = metric.get("value_min")
        value_max = metric.get("value_max")

        if value_min is not None and value_max is not None:
            if value_min > value_max:
                errors.append(
                    f"metrics[{idx}] '{metric.get('canonical_name', '')}': "
                    f"value_min ({value_min}) is greater than value_max ({value_max})"
                )

    return errors


def compute_schema_hash(data: dict) -> str:
    """
    Compute SHA-256 hash based on make + model + schema_version.
    This provides a unique, stable identifier for each schema version.
    """
    metadata = data['schema_metadata']

    # Create identifier string: make/model/version
    identifier = f"{metadata['make']}/{metadata['model']}/{metadata['schema_version']}"

    # Compute SHA-256 hash, take first 12 chars for readability
    full_hash = hashlib.sha256(identifier.encode('utf-8')).hexdigest()
    return full_hash[:12]


def validate_schema_hash(data: dict) -> List[str]:
    """Validate that the schema_hash matches the computed hash."""
    errors = []

    stored_hash = data.get('schema_metadata', {}).get('schema_hash', '')
    computed_hash = compute_schema_hash(data)

    if stored_hash != computed_hash:
        errors.append(
            f"schema_hash mismatch: stored '{stored_hash}' != computed '{computed_hash}'. "
            f"Run the hash update script or fix the schema content."
        )

    return errors


def validate_schema_file(file_path: str) -> Tuple[bool, List[str]]:
    """
    Validate a single schema file.

    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    errors = []

    # Check file exists
    if not os.path.isfile(file_path):
        return False, [f"File not found: {file_path}"]

    # Check file extension
    if not file_path.endswith(".json"):
        return False, [f"File must have .json extension: {file_path}"]

    # Load JSON
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        return False, [f"Invalid JSON: {e}"]
    except Exception as e:
        return False, [f"Error reading file: {e}"]

    # Run all validations
    errors.extend(validate_json_structure(data))
    errors.extend(validate_semantic_version(data))
    errors.extend(validate_path_matches_metadata(file_path, data))
    errors.extend(validate_canonical_names_unique(data))
    errors.extend(validate_sparkplug_names_unique(data))
    errors.extend(validate_value_ranges(data))
    errors.extend(validate_schema_hash(data))

    return len(errors) == 0, errors


def find_schema_files(path: str) -> List[str]:
    """Find all JSON files in a directory recursively."""
    schema_files = []

    if os.path.isfile(path):
        if path.endswith(".json"):
            schema_files.append(path)
    elif os.path.isdir(path):
        for root, dirs, files in os.walk(path):
            # Skip hidden directories and common non-schema directories
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ["node_modules", "__pycache__"]]

            for file in files:
                if file.endswith(".json"):
                    file_path = os.path.join(root, file)
                    # Skip files in examples, tools, or other non-schema directories
                    if "schemas" in file_path or "schemas" not in path:
                        schema_files.append(file_path)

    return schema_files


def main():
    if len(sys.argv) < 2:
        print("Usage: python validate_schema.py <path_to_schema.json>")
        print("       python validate_schema.py <directory>")
        sys.exit(1)

    target_path = sys.argv[1]

    # Handle directory path - look for schemas subdirectory
    if os.path.isdir(target_path):
        schemas_dir = os.path.join(target_path, "schemas") if not target_path.endswith("schemas") else target_path
        if os.path.isdir(schemas_dir):
            target_path = schemas_dir

    schema_files = find_schema_files(target_path)

    if not schema_files:
        print(f"No JSON files found in: {target_path}")
        sys.exit(1)

    total_errors = 0
    validated_count = 0

    for file_path in schema_files:
        is_valid, errors = validate_schema_file(file_path)
        validated_count += 1

        if is_valid:
            print(f"[PASS] {file_path}")
        else:
            print(f"[FAIL] {file_path}")
            for error in errors:
                print(f"  - {error}")
            total_errors += len(errors)

    print(f"\nValidated {validated_count} file(s)")

    if total_errors > 0:
        print(f"Found {total_errors} error(s)")
        sys.exit(1)
    else:
        print("All validations passed!")
        sys.exit(0)


if __name__ == "__main__":
    main()
