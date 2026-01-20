# BoothInsight Schema Registry

Canonical schema definitions for IoT device telemetry - single source of truth for the BoothInsight platform.

## Purpose

This repository serves as a **GitOps single source of truth** for IoT device schema definitions. It maps vendor-specific Sparkplug B metric names to canonical names, enabling multi-model analytics across different device types and manufacturers.

## Current Schemas

### Device Schemas (Vendor-Specific)

| Make | Model | Version | Metrics | Description |
|------|-------|---------|---------|-------------|
| Lowbake | Generic_Spraybooth | 1.0.0 | 44 | Base spraybooth controller |
| Lowbake | Alpha_Spraybooth | 1.0.0 | 112 | Standard spraybooth with VFD fans |
| Lowbake | Alpha_Elite_Spraybooth | 1.0.0 | 129 | Advanced multi-zone spraybooth |

### Common Schemas (Vendor-Agnostic)

| Make | Model | Version | Metrics | Description |
|------|-------|---------|---------|-------------|
| _common | Node | 1.0.0 | 22 | IoT gateway nodes (Siemens IOT2050, etc.) |

## Branching Strategy

This repository uses a two-branch strategy for safe deployments:

```
feature/* ──┐
            ├──> develop (staging) ──> main (production)
fix/*    ───┘
```

| Branch | Purpose | Webhook Target | Protected |
|--------|---------|----------------|-----------|
| `develop` | Integration & testing | Staging DB | Yes |
| `main` | Production releases | Production DB | Yes |

### Workflow

1. Create feature branch from `develop`
2. Submit PR to `develop` → CI validates → Team reviews → Merge
3. Test in staging environment
4. When ready, create PR from `develop` to `main`
5. Merge to `main` → Syncs to production database

See [docs/BRANCHING_STRATEGY.md](docs/BRANCHING_STRATEGY.md) for details.

## Directory Structure

```
boothinsight-schema-registry/
├── .github/workflows/
│   ├── validate-schema.yml       # CI validation on PRs
│   └── sync-schema.yml           # Webhook trigger on merge
├── schemas/
│   ├── _common/                    # Vendor-agnostic schemas
│   │   └── Node/                   # IoT gateway nodes
│   │       └── 1.0.0.json
│   └── {Make}/                     # Vendor name (e.g., Lowbake)
│       └── {Model}/                # Device model (e.g., Alpha_Elite_Spraybooth)
│           └── {Version}.json      # Semantic version (e.g., 1.0.0.json)
├── tools/
│   ├── validate_schema.py         # JSON schema validator
│   ├── check_duplicates.py        # Check for duplicate canonical names
│   ├── compare_versions.py        # Diff tool between versions
│   └── update_hash.py             # Compute schema_hash
├── docs/
│   ├── SCHEMA_SPEC.md             # Schema file specification
│   ├── ADDING_NEW_SCHEMA.md       # Guide for PLC engineers
│   └── BRANCHING_STRATEGY.md      # Git workflow documentation
├── examples/
│   └── template.json              # Template for new schemas
└── README.md
```

## How It Works

```
┌─────────────────┐     ┌─────────────┐     ┌─────────────┐     ┌──────────────────┐
│  PLC Engineer   │────>│  GitHub PR  │────>│   Lambda    │────>│ Aurora PostgreSQL│
│  submits schema │     │  + CI Check │     │   Webhook   │     │  schema_registry │
└─────────────────┘     └─────────────┘     └─────────────┘     └──────────────────┘
                              │                    │
                              ▼                    ▼
                        ┌───────────┐        ┌───────────┐
                        │  develop  │        │  Staging  │
                        │  branch   │───────>│    DB     │
                        └───────────┘        └───────────┘
                              │
                              ▼
                        ┌───────────┐        ┌───────────┐
                        │   main    │        │Production │
                        │  branch   │───────>│    DB     │
                        └───────────┘        └───────────┘
```

1. **Submit**: PLC engineers create a PR with new/updated schema files
2. **Validate**: GitHub Actions runs validation checks automatically
3. **Review**: Team reviews and approves the PR
4. **Merge to develop**: Webhook syncs to staging database
5. **Test**: Verify schemas work correctly in staging
6. **Promote**: Create PR from `develop` to `main`
7. **Merge to main**: Webhook syncs to production database

**Result**: Safe, staged deployments with zero manual database updates.

## Adding a New Schema

### Quick Start

1. Create branch from `develop`:
   ```bash
   git checkout develop
   git pull origin develop
   git checkout -b add-schema/Lowbake/NewModel
   ```

2. Copy the template:
   ```bash
   mkdir -p schemas/Lowbake/NewModel
   cp examples/template.json schemas/Lowbake/NewModel/1.0.0.json
   ```

3. Fill in the schema metadata and metrics

4. Generate hash and validate locally:
   ```bash
   python tools/update_hash.py schemas/Lowbake/NewModel/1.0.0.json
   python tools/validate_schema.py schemas/Lowbake/NewModel/1.0.0.json
   ```

5. Create a Pull Request to `develop`

See [docs/ADDING_NEW_SCHEMA.md](docs/ADDING_NEW_SCHEMA.md) for detailed instructions.

## Schema File Format

Each schema JSON file contains:

```json
{
  "schema_metadata": {
    "make": "Lowbake",
    "model": "Alpha_Elite_Spraybooth",
    "schema_version": "1.0.0",
    "release_date": "2025-01-20",
    "author": "application@theboothbusiness.com",
    "description": "Canonical schema for Lowbake Alpha Elite Spraybooth",
    "schema_hash": "b68c0843bd41"
  },
  "metrics": [
    {
      "sparkplug_name": "op_i/cabin_temp",
      "canonical_name": "cabin_temp",
      "display_name": "Cabin Temperature",
      "category": "operations",
      "data_type": "float",
      "unit": "",
      "value_min": null,
      "value_max": null,
      "aggregation_method": "avg",
      "is_cumulative": false,
      "is_event": false,
      "dashboard_priority": 1
    }
  ]
}
```

See [docs/SCHEMA_SPEC.md](docs/SCHEMA_SPEC.md) for the complete specification.

## Validation Rules

- `schema_version` must follow semantic versioning (X.Y.Z)
- File path must match: `schemas/{make}/{model}/{version}.json`
- Metadata `make`/`model`/`version` must match directory structure
- `schema_hash` must match computed hash (run `update_hash.py` after changes)
- Valid categories: `hardware`, `setpoints`, `historical`, `energy`, `heating`, `operations`, `alarms`, `diagnostics`
- Valid data types: `float`, `int`, `bool`, `string`

## Metric Categories

| Category | Description | Examples |
|----------|-------------|----------|
| `hardware` | Device info, PLC info, firmware | device_id, make, model, plc_sw_ver |
| `setpoints` | Operational write setpoints | cabin_temp_spray, timer_bake, gas_type |
| `historical` | Runtime hours, cumulative counters | hours_spray, hours_bake, hours_burner |
| `energy` | Gas and electricity metering | gas_pulse, elec_power_active, elec_energy_active |
| `heating` | Burner/heating system | hs_burner_active, hs_flame_detector, hs_fault_code |
| `operations` | Sensors, outputs, operational reads | cabin_temp, cabin_pressure, fan speeds |
| `alarms` | Alarm states and buffers | alarm_buffer |
| `diagnostics` | Error codes, diagnostic info | diagnostic_error_code |

## Cross-Device Analytics

The canonical naming system enables analytics across different device models:

```
┌─────────────────────┐     ┌────────────────────┐     ┌─────────────────────────┐
│ Generic_Spraybooth  │     │  Alpha_Spraybooth  │     │ Alpha_Elite_Spraybooth  │
│ op_i/cabin_temp     │     │  op_i/cabin_temp   │     │ op_i/cabin_temp         │
└─────────┬───────────┘     └──────────┬─────────┘     └────────────┬────────────┘
          │                            │                            │
          └────────────────────────────┼────────────────────────────┘
                                       ▼
                            ┌──────────────────┐
                            │  canonical_name  │
                            │   "cabin_temp"   │
                            └──────────────────┘
```

97 canonical names are shared across the 3 Lowbake models, enabling unified dashboards and fleet-wide analytics.

## Tools

| Tool | Description |
|------|-------------|
| `validate_schema.py` | Validates JSON structure, path conventions, and schema_hash integrity |
| `check_duplicates.py` | Checks for duplicate canonical names across schemas |
| `compare_versions.py` | Shows differences between schema versions |
| `update_hash.py` | Computes and updates schema_hash in schema files |

### Usage Examples

```bash
# Validate a single schema
python tools/validate_schema.py schemas/Lowbake/Alpha_Spraybooth/1.0.0.json

# Validate all schemas
python tools/validate_schema.py schemas/

# Check for duplicate canonical names
python tools/check_duplicates.py schemas/

# Compare two schema versions
python tools/compare_versions.py schemas/Lowbake/Alpha_Spraybooth/1.0.0.json schemas/Lowbake/Alpha_Spraybooth/2.0.0.json

# Update schema_hash after modifying a schema
python tools/update_hash.py schemas/Lowbake/Alpha_Spraybooth/1.0.0.json
```

## Contributing

1. Clone/fork this repository
2. Create a feature branch from `develop`
3. Add/modify schema files following the specification
4. Run validation locally
5. Submit a Pull Request to `develop`
6. Wait for CI checks and code review
7. After testing in staging, promote to `main`

## License

Proprietary - The Booth Business
