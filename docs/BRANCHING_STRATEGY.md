# Branching Strategy

This document describes the Git branching strategy for the BoothInsight Schema Registry.

## Overview

The repository uses a two-branch model to ensure safe, tested deployments to production.

```
feature/* ──┐
            ├──> develop (staging) ──> main (production)
fix/*    ───┘
hotfix/* ────────────────────────────> main (emergency only)
```

## Branch Purposes

| Branch | Purpose | Protection | Auto-Deploy Target |
|--------|---------|------------|-------------------|
| `main` | Production-ready schemas | Protected | Production DB |
| `develop` | Integration & staging | Protected | Staging DB |
| `feature/*` | New schemas/versions | None | None |
| `fix/*` | Bug fixes | None | None |
| `hotfix/*` | Emergency prod fixes | None | None |

## Workflow Diagram

```
                                    ┌─────────────┐
                                    │   GitHub    │
                                    │ Repository  │
                                    └──────┬──────┘
                                           │
              ┌────────────────────────────┼────────────────────────────┐
              │                            │                            │
              ▼                            ▼                            ▼
     ┌─────────────────┐         ┌─────────────────┐         ┌─────────────────┐
     │  feature/fix/*  │         │    develop      │         │      main       │
     │    branches     │────────>│   (staging)     │────────>│  (production)   │
     └─────────────────┘   PR    └─────────────────┘   PR    └─────────────────┘
                                         │                           │
                                         │ webhook                   │ webhook
                                         ▼                           ▼
                                ┌─────────────────┐         ┌─────────────────┐
                                │   Staging DB    │         │  Production DB  │
                                │  (testing)      │         │  (live)         │
                                └─────────────────┘         └─────────────────┘
```

## Standard Workflow

### 1. Create Feature Branch

Always branch from `develop`:

```bash
git checkout develop
git pull origin develop
git checkout -b add-schema/Lowbake/NewModel
```

### 2. Make Changes

- Add/modify schema files
- Run local validation
- Commit changes

### 3. Create PR to develop

```bash
git push -u origin add-schema/Lowbake/NewModel
```

Then create PR on GitHub with base branch = `develop`

### 4. CI Validation

GitHub Actions automatically:
- Validates schema structure
- Checks for duplicate canonical names
- Verifies schema_hash integrity

### 5. Code Review & Merge to develop

After approval, merge to `develop`. This triggers:
- Webhook to Lambda
- Schema sync to **staging database**

### 6. Test in Staging

Verify the schema works correctly:
- Check staging dashboards
- Verify metric mappings
- Test with sample device data

### 7. Promote to Production

When staging tests pass:

```bash
# Option A: GitHub UI
# Create PR: develop → main

# Option B: Command line (if you have permissions)
git checkout main
git pull origin main
git merge develop
git push origin main
```

This triggers:
- Webhook to Lambda
- Schema sync to **production database**

## Branch Naming Conventions

| Type | Pattern | Example |
|------|---------|---------|
| New schema | `add-schema/{Make}/{Model}` | `add-schema/Lowbake/Beta_Spraybooth` |
| New version | `update-schema/{Make}/{Model}/{Version}` | `update-schema/Lowbake/Alpha/2.0.0` |
| Bug fix | `fix-schema/{Make}/{Model}/{Version}` | `fix-schema/Lowbake/Alpha/1.0.1` |
| Hotfix | `hotfix/{description}` | `hotfix/critical-cabin-temp-fix` |

## Hotfix Workflow (Emergency Only)

For critical production issues that can't wait for staging:

```bash
# 1. Branch from main
git checkout main
git pull origin main
git checkout -b hotfix/critical-fix

# 2. Make fix, validate, commit
# ...

# 3. PR directly to main (requires approval)
git push -u origin hotfix/critical-fix

# 4. After merge to main, backport to develop
git checkout develop
git pull origin develop
git merge main
git push origin develop
```

**Note:** Use hotfixes sparingly. Prefer the standard workflow through `develop`.

## Branch Protection Rules

### main branch
- Require pull request reviews (1+ approvals)
- Require status checks to pass (CI validation)
- Require branches to be up to date
- No direct pushes
- No force pushes

### develop branch
- Require pull request reviews (1+ approvals)
- Require status checks to pass (CI validation)
- No force pushes

## GitHub Repository Setup

### 1. Create develop branch

```bash
git checkout main
git checkout -b develop
git push -u origin develop
```

### 2. Set develop as default branch

GitHub Settings → Branches → Default branch → `develop`

### 3. Configure branch protection

GitHub Settings → Branches → Add rule:

**For `main`:**
- Branch name pattern: `main`
- Require a pull request before merging: Yes
- Require approvals: 1
- Require status checks to pass before merging: Yes
- Required checks: `validate` (from CI workflow)

**For `develop`:**
- Branch name pattern: `develop`
- Require a pull request before merging: Yes
- Require approvals: 1
- Require status checks to pass before merging: Yes
- Required checks: `validate` (from CI workflow)

### 4. Configure webhook secrets

GitHub Settings → Secrets and variables → Actions:

| Secret | Description |
|--------|-------------|
| `STAGING_WEBHOOK_URL` | Lambda endpoint for staging |
| `STAGING_WEBHOOK_SECRET` | Auth secret for staging |
| `PROD_WEBHOOK_URL` | Lambda endpoint for production |
| `PROD_WEBHOOK_SECRET` | Auth secret for production |

## CI/CD Workflows

### validate-schema.yml
- **Trigger:** PRs to `develop` or `main`
- **Actions:** Schema validation, duplicate check
- **Purpose:** Block invalid schemas from merging

### sync-schema.yml
- **Trigger:** Push to `develop` or `main`
- **Actions:** Send webhook to appropriate Lambda
- **Purpose:** Sync schemas to database after merge

## Environment Mapping

| Git Event | Environment | Database |
|-----------|-------------|----------|
| PR merged to `develop` | Staging | staging_schema_registry |
| PR merged to `main` | Production | prod_schema_registry |

## Quick Reference

```bash
# Start new feature
git checkout develop && git pull && git checkout -b add-schema/Make/Model

# After making changes
python tools/update_hash.py schemas/Make/Model/1.0.0.json
python tools/validate_schema.py schemas/Make/Model/1.0.0.json
git add . && git commit -m "Add schema for Make Model v1.0.0"
git push -u origin add-schema/Make/Model

# Create PR to develop on GitHub
# After merge, test in staging
# Create PR from develop to main for production
```

## FAQ

**Q: Can I push directly to main or develop?**
A: No, both branches are protected. All changes must go through PRs.

**Q: What if staging tests fail?**
A: Fix the issue on your feature branch, push again, and the PR will update.

**Q: How often should we promote to production?**
A: After each schema change is verified in staging, or batch multiple changes if preferred.

**Q: What if I need to roll back a production change?**
A: Revert the commit on `main` via PR, which will trigger a sync with the reverted state.
