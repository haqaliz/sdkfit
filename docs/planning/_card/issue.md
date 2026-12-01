# Card: stale knowledge scanner (T18 / M4.1)

Source: `docs/ROADMAP.md` M4.1, `docs/technical/CAPABILITY_ROADMAP.md` T18.
No GitHub issue reachable at start (offline); this brief is the source.

## Brief

A maintained per-ecosystem ruleset (Swift/SwiftUI deprecations, FastAPI/Pydantic v2,
Vue 3 Composition API) flags code written against a deprecated-but-still-compiling
idiom, before any vendor breaking change forces the issue.

Reuses the locator contract (T2/T6/T11) but needs:

- a new Swift locator, and
- a static ruleset instead of a two-version diff.

Guardrail: proactive, not reactive; never auto-patches, only flags.

## Acceptance (from the milestone)

A repo containing one of the listed deprecated idioms is reported at file/line with a
replacement hint, with no vendor spec involved, offline.
