# SimpleBLE agent notes

Keep changes small and evidence-driven. Do not turn an issue report into an
architecture rewrite unless the failure has been reproduced and localized.

## Design context

Maintainer code invariants are available in `../docs/internal/invariants/` beside this checkout (paths mirror this repository's source tree; see `../docs/internal/README.md`).

The notes record context and constraints; the code, tests, and git history remain
the source of truth. If the folder is unavailable, avoid broad lifetime changes
and ask the maintainer when the intended behavior cannot be established locally.

## Releases

The release checklist (`internal/runbooks/release-checklist.md`), binding audit
checklist (`internal/runbooks/binding-audit-checklist.md`), and each binding's
development, packaging, and publishing handbooks (`internal/bindings/`) live in
the sibling `../docs/` repository (`simpleble/docs`). `CHANGELOG.md` in this
repository is the single source of truth; pushing changes to `main`
automatically syncs it to `simpleble/docs` via
`.github/workflows/sync_changelog.yml` (or run `npm run changelog:sync` in
`../docs/` locally). Committed versions always end in `-dev`; only the
release-prep commit removes it. Pushing to `main`, creating a release and
deploying the documentation publish versions that can't be replaced, so do them
only when the maintainer asks.

`docs/public/` intentionally retains only the three logo files referenced by
previously published packages; the documentation site itself lives in
`../docs/`.

## Validation

SimpleDBus and SimpleBluez tests require D-Bus and are primarily exercised on
Linux. On macOS, run the checks that are available, keep Linux-only assumptions
explicit, and do not claim hardware reconnect behavior was verified without a
reproduction.

## Engineering backlog (`simpleble-dev`)

Live engineering bugs, chores, deferred 2.0 fixes, and feature proposals are
tracked in [Fuda](https://fuda.caos) (`space: simpleble-dev`, mounted locally
at `.dev/` via `.kura.toml`, git-ignored). Run `fuda docs` and
`fuda schema tasks` for exact fields and `_template.md` structure.

- **Views:** `fuda view tasks needs-me` (hardware tests / decisions waiting on
  Kevin), `fuda view tasks for-agents` (ready for agent execution),
  `fuda view tasks active`, `fuda view tasks due`, and `fuda view tasks board`.
- **Delete when done or dropped:** Do not keep completed or rejected items in
  `.dev/` — remove them with `fuda rm tasks/<slug>.md` once shipped, and keep
  lasting design invariants in `../docs/internal/invariants/` or git.
- **Keep clean:** Run `fuda check` after edits.
