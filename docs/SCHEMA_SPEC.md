# Schema File Specification

This document defines the complete specification for schema files in the BoothInsight Schema Registry.

## File Location and Naming

Schema files must be placed in the correct directory structure:

```
schemas/{Make}/{Model}/{Version}.json
```

- **Make**: Vendor/manufacturer name (e.g., `Lowbake`)
- **Model**: Device model name (e.g., `Alpha_Elite_Spraybooth`)
- **Version**: Semantic version number (e.g., `1.0.0`)

### Naming Conventions

| Field | Convention | Examples |
|-------|------------|----------|
| Make | PascalCase | `Lowbake`, `AcmeDevices` |
| Model | PascalCase with underscores | `Generic_Spraybooth`, `Alpha_Spraybooth`, `Alpha_Elite_Spraybooth` |
| Version | Semantic versioning X.Y.Z | `1.0.0`, `2.4.0`, `10.0.1` |

## Schema Structure

Each schema file is a JSON object with two required top-level fields:

```json
{
  "schema_metadata": { ... },
  "metrics": [ ... ]
}
```

## schema_metadata Object

Contains metadata about the schema itself.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `make` | string | Yes | Vendor/manufacturer name. Must match directory. |
| `model` | string | Yes | Device model name. Must match directory. |
| `schema_version` | string | Yes | Semantic version (X.Y.Z). Must match filename. |
| `release_date` | string | Yes | Release date in YYYY-MM-DD format. |
| `author` | string | Yes | Author email or name. |
| `description` | string | Yes | Human-readable description of the schema. |
| `schema_hash` | string | Yes | 12-character SHA-256 hash identifier for the schema. |

### schema_hash

The `schema_hash` is a 12-character hexadecimal string computed from `make/model/schema_version`.

**Example:** `Lowbake/Alpha_Elite_Spraybooth/1.0.0` -> `b68c0843bd41`

**Purpose:**
- Unique, stable identifier for each schema version
- Quick lookup key for database references
- Easy identification without parsing full schema path

**Generation:**
```bash
python tools/update_hash.py schemas/Lowbake/Alpha_Spraybooth/1.0.0.json
```

### Example

```json
{
  "schema_metadata": {
    "make": "Lowbake",
    "model": "Alpha_Elite_Spraybooth",
    "schema_version": "1.0.0",
    "release_date": "2025-01-20",
    "author": "application@theboothbusiness.com",
    "description": "Canonical schema for Lowbake Alpha Elite Spraybooth with Sparkplug B metric mappings",
    "schema_hash": "b68c0843bd41"
  }
}
```

## metrics Array

An array of metric definition objects. Must contain at least one metric.

### Metric Object Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `sparkplug_name` | string | Yes | Vendor-specific Sparkplug B metric path |
| `canonical_name` | string | Yes | Standardized name for cross-device analytics |
| `display_name` | string | Yes | Human-readable name for UI display |
| `category` | string | Yes | Metric category (see valid values below) |
| `data_type` | string | Yes | Data type (see valid values below) |
| `unit` | string | Yes | Unit of measurement (can be empty string) |
| `value_min` | number/null | No | Minimum expected value |
| `value_max` | number/null | No | Maximum expected value |
| `aggregation_method` | string | Yes | How to aggregate values (see valid values) |
| `is_cumulative` | boolean | Yes | Whether value accumulates over time |
| `is_event` | boolean | Yes | Whether this is an event/alarm metric |
| `dashboard_priority` | integer | Yes | Display priority (1 = highest) |

### Valid Categories

| Category | Description |
|----------|-------------|
| `hardware` | Device info, PLC info, firmware versions, MAC addresses |
| `setpoints` | Operational write setpoints (temperatures, timers, modes) |
| `historical` | Runtime hours, cycle counts, cumulative counters |
| `energy` | Gas metering, electricity metering (current, power, energy) |
| `heating` | Burner/heating system (valves, flame detector, modulation) |
| `operations` | Sensors, outputs, operational reads (cabin temp, pressure, fans) |
| `alarms` | Alarm states, warnings, alarm buffers |
| `diagnostics` | Error codes, fault codes, diagnostic information |

### Valid Data Types

| Type | Description | Examples |
|------|-------------|----------|
| `float` | Floating point numbers | Temperature, voltage |
| `int` | Integer values | Counters, error codes |
| `bool` | Boolean values | Online status, alarm states |
| `string` | Text values | Firmware version, status messages |

### Valid Aggregation Methods

| Method | Description | Use Case |
|--------|-------------|----------|
| `avg` | Average over time period | Temperature, voltage |
| `sum` | Sum of values | Energy consumed |
| `min` | Minimum value | Lowest temperature |
| `max` | Maximum value | Peak current, alarm states |
| `last` | Most recent value | Status, counters |
| `count` | Count of occurrences | Event frequency |

### Metric Example

```json
{
  "sparkplug_name": "AlphaElite/Zones/Z1/Temperature",
  "canonical_name": "temperature_zone_1",
  "display_name": "Zone 1 Temperature",
  "category": "environment",
  "data_type": "float",
  "unit": "°C",
  "value_min": -40,
  "value_max": 150,
  "aggregation_method": "avg",
  "is_cumulative": false,
  "is_event": false,
  "dashboard_priority": 1
}
```

## canonical_name Conventions

The `canonical_name` field is critical for cross-device analytics. Follow these conventions:

### Format Rules

- Use lowercase letters, numbers, and underscores only
- Must start with a letter
- Pattern: `^[a-z][a-z0-9_]*$`

### Naming Guidelines

1. **Be descriptive**: `temperature_zone_1` not `temp1`
2. **Use consistent prefixes**:
   - `alarm_` for alarm metrics
   - `diagnostic_` for diagnostic metrics
3. **Include zone/phase where applicable**: `voltage_phase_1`, `temperature_zone_2`
4. **Use standard suffixes**:
   - `_count` for counters
   - `_seconds` for time durations
   - `_timestamp` for timestamps

### Cross-Device Canonical Names

These canonical names should be consistent across device models to enable cross-device analytics:

| Canonical Name | Description |
|----------------|-------------|
| `device_online` | Device online/connected status |
| `uptime_seconds` | Total uptime in seconds |
| `temperature_zone_1` | Primary temperature reading |
| `humidity` | Humidity reading |
| `supply_voltage` | Main supply voltage |
| `power_consumption` | Total power consumption |
| `alarm_high_temperature` | High temperature alarm |
| `alarm_low_voltage` | Low voltage alarm |
| `diagnostic_error_code` | Current error/fault code |

## Validation Rules

The validation script enforces these rules:

1. **Structure**: JSON must match the schema definition
2. **Path Matching**: File path must match metadata (make/model/version)
3. **Semantic Version**: `schema_version` must be X.Y.Z format
4. **Valid Enums**: Category, data_type must be from allowed values
5. **Unique Names**: `canonical_name` must be unique within a schema
6. **Unique Sparkplug**: `sparkplug_name` must be unique within a schema
7. **Value Ranges**: If both specified, `value_min` must be ≤ `value_max`

## Versioning Guidelines

### When to Increment Version

- **Major (X.0.0)**: Breaking changes, removed metrics, changed canonical names
- **Minor (X.Y.0)**: New metrics added, non-breaking enhancements
- **Patch (X.Y.Z)**: Documentation fixes, metadata updates, unit corrections

### Version History

Keep all versions in the repository. Never delete old versions as they may be referenced by existing data.

## Complete Example

```json
{
  "schema_metadata": {
    "make": "BoothCorp",
    "model": "Alpha_Elite",
    "schema_version": "2.0.0",
    "release_date": "2025-01-15",
    "author": "engineering@boothcorp.com",
    "description": "Schema for Alpha Elite booth controller with advanced monitoring"
  },
  "metrics": [
    {
      "sparkplug_name": "AlphaElite/System/Online",
      "canonical_name": "device_online",
      "display_name": "System Online",
      "category": "hardware",
      "data_type": "bool",
      "unit": "",
      "value_min": null,
      "value_max": null,
      "aggregation_method": "last",
      "is_cumulative": false,
      "is_event": false,
      "dashboard_priority": 1
    },
    {
      "sparkplug_name": "AlphaElite/Zones/Z1/Temperature",
      "canonical_name": "temperature_zone_1",
      "display_name": "Zone 1 Temperature",
      "category": "environment",
      "data_type": "float",
      "unit": "°C",
      "value_min": -40,
      "value_max": 150,
      "aggregation_method": "avg",
      "is_cumulative": false,
      "is_event": false,
      "dashboard_priority": 1
    },
    {
      "sparkplug_name": "AlphaElite/Alarms/OverTemp",
      "canonical_name": "alarm_high_temperature",
      "display_name": "Over Temperature Alarm",
      "category": "alarms",
      "data_type": "bool",
      "unit": "",
      "value_min": null,
      "value_max": null,
      "aggregation_method": "max",
      "is_cumulative": false,
      "is_event": true,
      "dashboard_priority": 1
    }
  ]
}
```
