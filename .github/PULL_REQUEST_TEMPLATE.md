## What this changes

<!-- One paragraph. Link the issue: Closes #123 -->

## Why

<!-- The problem, not the patch. What breaks or hurts today? -->

## How it was tested

- [ ] `python -m compileall -q app.py config.py extensions.py models.py routes ai`
- [ ] App boots: `python -c "from app import create_app; create_app()"`
- [ ] Manual check of the affected screen (attach a screenshot if it's UI)
- [ ] If the AI pipeline changed: one normal photo and one deep-scan retry, before/after

## Risk

<!-- What could regress? Auth, attendance reconciliation, DB migration, uploads? -->

- [ ] No schema change
- [ ] Schema change — existing SQLite databases keep working (`db.create_all()` only adds tables, it does not alter columns)
- [ ] New dependency added to `requirements.txt`
- [ ] Thresholds or model changed (say which, and why)
