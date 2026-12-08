## What this changes

<!-- One or two sentences. Link the issue if there is one. -->

## Why

<!-- The behaviour that motivated it, not the diff. -->

## Checks

- [ ] `cd backend && python -m pytest` passes
- [ ] `cd frontend && npm test && npm run build` passes
- [ ] Engine changes: scoring remains deterministic and existing tests still assert it
- [ ] No `.env`, database file, credential or real user measurement is included
- [ ] Docs updated if behaviour or an endpoint changed

## Notes for the reviewer

<!-- Trade-offs, things you deliberately did not do, screenshots for UI changes. -->
