# Adding or Updating Schemas

This guide walks PLC engineers through adding new schemas or updating existing ones in the BoothInsight Schema Registry.

## Branching Overview

All changes go through `develop` first for staging/testing, then get promoted to `main` for production.

```
feature branch ──> develop (staging) ──> main (production)
```

| Branch | Database Target | When to Use |
|--------|-----------------|-------------|
| `develop` | Staging DB | All new PRs |
| `main` | Production DB | Promotion from develop |

## Quick Reference

| Task | Branch Name | Target | Example |
|------|-------------|--------|---------|
| New Make/Model | `add-schema/{Make}/{Model}` | develop | `add-schema/Lowbake/Beta_Spraybooth` |
| New Version | `update-schema/{Make}/{Model}/{Version}` | develop | `update-schema/Lowbake/Alpha_Spraybooth/2.0.0` |
| Fix Existing | `fix-schema/{Make}/{Model}/{Version}` | develop | `fix-schema/Lowbake/Alpha_Spraybooth/1.0.1` |

---

## Scenario 1: Adding a New Make/Model

Use this when adding a completely new device type.

### Step 1: Clone and Create Branch from develop

```bash
git clone https://github.com/your-org/boothinsight-schema-registry.git
cd boothinsight-schema-registry
git checkout develop
git pull origin develop
git checkout -b add-schema/Lowbake/Beta_Spraybooth
```

### Step 2: Create Directory and Copy Template

```bash
mkdir -p schemas/Lowbake/Beta_Spraybooth
cp examples/template.json schemas/Lowbake/Beta_Spraybooth/1.0.0.json
```

### Step 3: Edit the Schema

Open `schemas/Lowbake/Beta_Spraybooth/1.0.0.json` and update:

```json
{
  "schema_metadata": {
    "make": "Lowbake",
    "model": "Beta_Spraybooth",
    "schema_version": "1.0.0",
    "release_date": "2025-01-20",
    "author": "application@theboothbusiness.com",
    "description": "Schema for Lowbake Beta Spraybooth controller",
    "schema_hash": ""
  },
  "metrics": [
    {
      "sparkplug_name": "hw/device_id",
      "canonical_name": "device_id",
      "display_name": "Device ID",
      "category": "hardware",
      "data_type": "string",
      "unit": "",
      "value_min": null,
      "value_max": null,
      "aggregation_method": "last",
      "is_cumulative": false,
      "is_event": false,
      "dashboard_priority": 1
    }
  ]
}
```

**Important:** Leave `schema_hash` empty - it will be computed in the next step.

### Step 4: Generate Hash and Validate

```bash
# Install dependencies (first time only)
pip install jsonschema

# Generate the schema_hash
python tools/update_hash.py schemas/Lowbake/Beta_Spraybooth/1.0.0.json

# Validate the schema
python tools/validate_schema.py schemas/Lowbake/Beta_Spraybooth/1.0.0.json
```

Expected output:
```
[UPDATED] schemas/Lowbake/Beta_Spraybooth/1.0.0.json
          (none) -> abc123def456

[PASS] schemas/Lowbake/Beta_Spraybooth/1.0.0.json
Validated 1 file(s)
All validations passed!
```

### Step 5: Commit and Push

```bash
git add schemas/Lowbake/Beta_Spraybooth/1.0.0.json
git commit -m "Add schema for Lowbake Beta_Spraybooth v1.0.0

- Initial schema with X metrics
- Categories: hardware, operations, heating"
git push -u origin add-schema/Lowbake/Beta_Spraybooth
```

### Step 6: Create Pull Request to develop

1. Go to GitHub repository
2. Click "Compare & pull request"
3. **Important:** Set base branch to `develop` (not main)
4. Fill in description and submit

### Step 7: Test in Staging

After PR is merged to `develop`:
1. Schema syncs automatically to **staging database**
2. Test the schema in staging environment
3. Verify metrics appear correctly in staging dashboards

### Step 8: Promote to Production

When staging tests pass:
1. Create new PR: `develop` → `main`
2. Get approval and merge
3. Schema syncs automatically to **production database**

---

## Scenario 2: Adding New Metrics to Existing Model (New Version)

Use this when adding new metrics or making changes to an existing model.

### Step 1: Create Branch from develop

```bash
git checkout develop
git pull origin develop
git checkout -b update-schema/Lowbake/Alpha_Spraybooth/2.0.0
```

### Step 2: Copy Existing Version as Base

```bash
cp schemas/Lowbake/Alpha_Spraybooth/1.0.0.json schemas/Lowbake/Alpha_Spraybooth/2.0.0.json
```

### Step 3: Edit the New Version

Open `schemas/Lowbake/Alpha_Spraybooth/2.0.0.json` and:

1. **Update metadata:**
```json
{
  "schema_metadata": {
    "make": "Lowbake",
    "model": "Alpha_Spraybooth",
    "schema_version": "2.0.0",
    "release_date": "2025-01-20",
    "author": "application@theboothbusiness.com",
    "description": "Schema for Lowbake Alpha Spraybooth - added new fan metrics",
    "schema_hash": ""
  }
}
```

2. **Add new metrics** to the `metrics` array
3. **Leave `schema_hash` empty** - it will be recomputed

### Step 4: Generate Hash and Validate

```bash
# Generate new hash (version changed, so hash changes)
python tools/update_hash.py schemas/Lowbake/Alpha_Spraybooth/2.0.0.json

# Validate
python tools/validate_schema.py schemas/Lowbake/Alpha_Spraybooth/2.0.0.json

# Compare with previous version to review changes
python tools/compare_versions.py schemas/Lowbake/Alpha_Spraybooth/1.0.0.json schemas/Lowbake/Alpha_Spraybooth/2.0.0.json
```

### Step 5: Commit and Push

```bash
git add schemas/Lowbake/Alpha_Spraybooth/2.0.0.json
git commit -m "Add Alpha_Spraybooth v2.0.0

- Added 5 new fan diagnostic metrics
- Added front/rear exhaust monitoring"
git push -u origin update-schema/Lowbake/Alpha_Spraybooth/2.0.0
```

### Step 6: Create PR to develop, Test, then Promote

1. Create PR to `develop`
2. After merge, test in staging
3. Create PR from `develop` to `main` for production

---

## Scenario 3: Fixing Errors in Existing Schema (Patch Version)

Use this for bug fixes, typos, or corrections without adding new metrics.

### Step 1: Create Branch from develop

```bash
git checkout develop
git pull origin develop
git checkout -b fix-schema/Lowbake/Alpha_Spraybooth/1.0.1
```

### Step 2: Copy and Fix

```bash
cp schemas/Lowbake/Alpha_Spraybooth/1.0.0.json schemas/Lowbake/Alpha_Spraybooth/1.0.1.json
```

Edit `1.0.1.json`:
- Update `schema_version` to `1.0.1`
- Update `release_date`
- Clear `schema_hash` (set to `""`)
- Make your fixes

### Step 3: Generate Hash and Validate

```bash
python tools/update_hash.py schemas/Lowbake/Alpha_Spraybooth/1.0.1.json
python tools/validate_schema.py schemas/Lowbake/Alpha_Spraybooth/1.0.1.json
```

### Step 4: Commit and Push

```bash
git add schemas/Lowbake/Alpha_Spraybooth/1.0.1.json
git commit -m "Fix Alpha_Spraybooth v1.0.1

- Fixed typo in cabin_temp display_name
- Corrected unit for gas_pressure metric"
git push -u origin fix-schema/Lowbake/Alpha_Spraybooth/1.0.1
```

### Step 5: PR to develop, Test, Promote

1. Create PR to `develop`
2. Test fix in staging
3. Promote to `main` for production

---

## Valid Values Reference

### Categories
| Category | Description | Examples |
|----------|-------------|----------|
| `hardware` | Device info, PLC info, firmware | device_id, make, model |
| `setpoints` | Write setpoints | cabin_temp_spray, timer_bake |
| `historical` | Runtime hours, counters | hours_spray, hours_bake |
| `energy` | Gas/electricity metering | gas_pulse, elec_power_active |
| `heating` | Burner/heating system | hs_burner_active, hs_flame_detector |
| `operations` | Sensors, outputs, reads | cabin_temp, cabin_pressure |
| `alarms` | Alarm states | alarm_buffer |
| `diagnostics` | Error codes | diagnostic_error_code |

### Data Types
| Type | Use For |
|------|---------|
| `float` | Temperatures, pressures, percentages |
| `int` | Counters, error codes, timers |
| `bool` | On/off states, alarms |
| `string` | IDs, versions, text |

### Aggregation Methods
| Method | Use For |
|--------|---------|
| `avg` | Temperatures, pressures |
| `sum` | Energy consumption |
| `max` | Peak values, alarms |
| `last` | Status, counters |
| `count` | Event frequency |

---

## Versioning Rules

| Change Type | Version Bump | Example |
|-------------|--------------|---------|
| New metrics added | Minor (X.**Y**.0) | 1.0.0 → 1.1.0 |
| Breaking changes, removed metrics | Major (**X**.0.0) | 1.0.0 → 2.0.0 |
| Bug fixes, typos | Patch (X.Y.**Z**) | 1.0.0 → 1.0.1 |

**Important:** Never delete old versions. Keep all versions in the repository.

---

## Common Errors and Fixes

| Error | Cause | Fix |
|-------|-------|-----|
| `Path make 'X' does not match metadata make 'Y'` | Directory doesn't match metadata | Ensure folder name matches `make` in JSON |
| `schema_hash mismatch` | Hash not updated after changes | Run `python tools/update_hash.py <file>` |
| `Invalid canonical_name pattern` | Uppercase or invalid chars | Use lowercase, underscores only, start with letter |
| `Duplicate canonical_name` | Same name used twice | Each metric needs unique canonical_name |

---

## Workflow Summary

```
1. git checkout develop && git pull
         ↓
2. Create feature branch
         ↓
3. Create/copy schema file
         ↓
4. Edit metadata & metrics
         ↓
5. Run: python tools/update_hash.py <file>
         ↓
6. Run: python tools/validate_schema.py <file>
         ↓
7. git add, commit, push
         ↓
8. Create PR to develop
         ↓
9. CI validates → Team reviews → Merge to develop
         ↓
10. Test in STAGING environment
         ↓
11. Create PR: develop → main
         ↓
12. Merge → Syncs to PRODUCTION
```

---

## Need Help?

- Full specification: [SCHEMA_SPEC.md](SCHEMA_SPEC.md)
- Branching details: [BRANCHING_STRATEGY.md](BRANCHING_STRATEGY.md)
- Example schemas: `schemas/Lowbake/` directory
- Contact: application@theboothbusiness.com
