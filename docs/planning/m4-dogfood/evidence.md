# Dogfood: T18 and T19 on real repositories (2026-12-03)

Offline pass, no clones. The goal was to see the new triggers on real code rather than
fixtures and to record what held and what did not.

## T18 `sdkfit stale`

| Repo | Ecosystem | Result | Verdict |
|---|---|---|---|
| `/Users/aliz/dev/at/vocca` | SwiftUI (19 files import SwiftUI) | 0 findings | Correct negative. The only `NavigationView`/`foregroundColor` matches are in `.build` checkouts (skipped) or the new two-parameter `.onChange(of:)` form; no false positives. |
| `/Users/aliz/dev/at/contig` | FastAPI/Pydantic 2.6 | 0 findings | Correct negative. No `on_event`, `validator`, `root_validator` or `BaseSettings` usage. |

Gap: no local repository exercises a positive stale idiom. The positive path is still
fixture-only; a clone of one old SwiftUI or FastAPI repo is the next evidence step when
network is available.

## T19 `sdkfit review`

| Repo | Range | Files | Symbols | Specs | Config | Notes |
|---|---|---|---|---|---|---|
| `sdkfit` | `master..feat/branch-surface-review/aliz` | 34 | 104 before the fix, 39 after | 0 | 0 | Found a real defect: top-level test and helper functions were counted as public API. After the path filter, only `src/sdkfit` symbols remain. |
| `contig` | `HEAD~10..HEAD` | 23 | 0 | 0 | 1 | Version bump `1.1.0` to `1.2.0`; no API change in the window; plausible. |

## Finding fixed

`surface.review` now skips `tests/`, `test/`, `testing/`, `examples/`, `docs/`, `scripts/`
and `benchmarks/`. Regression test:
`tests/surface/test_surface_review.py::test_test_helpers_are_not_the_public_surface`.

## Next

- A positive T18 case on a real repository with a known deprecation.
- T20 repo-wide cross-package receiver indexes, the last named engine gap.
