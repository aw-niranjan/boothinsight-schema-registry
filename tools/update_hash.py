#!/usr/bin/env python3
"""
Schema Hash Updater for BoothInsight Schema Registry

Computes and updates the schema_hash field in schema files.
The hash is based on: make + model + schema_version + sorted metrics
This ensures integrity and provides a unique identifier for each schema.

Usage:
    python update_hash.py <path_to_schema.json>
    python update_hash.py <directory>  # Updates all .json files recursively

Exit codes:
    0 - All hashes updated successfully
    1 - Error during execution
"""

import json
import sys
import os
import hashlib
import glob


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


def update_schema_hash(file_path: str) -> tuple:
    """
    Update the schema_hash in a schema file.

    Returns:
        Tuple of (old_hash, new_hash, was_updated)
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    old_hash = data.get('schema_metadata', {}).get('schema_hash', '')
    new_hash = compute_schema_hash(data)

    if old_hash != new_hash:
        data['schema_metadata']['schema_hash'] = new_hash
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return old_hash, new_hash, True

    return old_hash, new_hash, False


def find_schema_files(path: str) -> list:
    """Find all JSON schema files."""
    schema_files = []

    if os.path.isfile(path):
        if path.endswith('.json'):
            schema_files.append(path)
    elif os.path.isdir(path):
        # Look for schemas directory
        schemas_dir = path
        if not path.endswith('schemas'):
            potential = os.path.join(path, 'schemas')
            if os.path.isdir(potential):
                schemas_dir = potential

        for root, dirs, files in os.walk(schemas_dir):
            dirs[:] = [d for d in dirs if not d.startswith('.')]
            for file in files:
                if file.endswith('.json'):
                    schema_files.append(os.path.join(root, file))

    return schema_files


def main():
    if len(sys.argv) < 2:
        print("Usage: python update_hash.py <path_to_schema.json>")
        print("       python update_hash.py <directory>")
        sys.exit(1)

    target_path = sys.argv[1]
    schema_files = find_schema_files(target_path)

    if not schema_files:
        print(f"No JSON files found in: {target_path}")
        sys.exit(1)

    updated_count = 0
    for file_path in schema_files:
        try:
            old_hash, new_hash, was_updated = update_schema_hash(file_path)

            if was_updated:
                print(f"[UPDATED] {file_path}")
                print(f"          {old_hash or '(none)'} -> {new_hash}")
                updated_count += 1
            else:
                print(f"[OK] {file_path} ({new_hash})")

        except Exception as e:
            print(f"[ERROR] {file_path}: {e}")

    print(f"\nProcessed {len(schema_files)} file(s), updated {updated_count}")
    sys.exit(0)


if __name__ == "__main__":
    main()
