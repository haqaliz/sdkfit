# PRD: Stale-knowledge scanner (T18)

## Problem

SDK Fit today reacts to a machine-readable vendor change. A second, larger class of
breakage never appears in a diff: code written against an idiom the ecosystem already
deprecated, which still compiles until the vendor removes it. The consumer gets no
warning because no spec changed.

## Goal

`sdkfit stale <repo>` flags deprecated-but-still-compiling idioms from a checked-in,
per-ecosystem ruleset, at file/line/column, with a replacement hint. It never patches,
never proves, never opens a PR.

## Scope (v1)

- **Rule contract**: `id`, `ecosystem`, `module`, `chain`, `shape`, optional `labels`,
  `title`, `replacement`, `since`, `severity`, `docs`.
- **Bundled rulesets** (YAML under `src/sdkfit/stale/rulesets/`):
  - Swift/SwiftUI: `NavigationView`, `.foregroundColor(...)`, `.onChange(of:perform:)`.
  - FastAPI/Pydantic v2: `FastAPI.on_event`, `pydantic.validator`,
    `pydantic.root_validator`, `pydantic.BaseSettings` import.
  - Vue 3: `new Vue(...)` and the removed global APIs (`Vue.filter`, `Vue.component`,
    `Vue.directive`, `Vue.mixin`, `Vue.prototype`).
- **Scanners**: Python reuses `locate.scan`; TS/JS reuses `locate.ts_scan`; Swift is a
  new offline lexical scanner rooted by `import <Module>`.
- **Certainty**: only rooted evidence becomes a finding. An unrooted occurrence is an
  `ambiguous` candidate with a reason, never a finding.
- **Custom rules**: `--rules PATH` (file or directory of YAML) appends to the bundled
  set; an id collision or invalid rule is a named error.
- **CLI**: `sdkfit stale <repo> [--rules PATH] [--json]`. Exit 0 no findings, 1
  findings, 2 usage/rule error. Text and byte-stable JSON.

## Non-goals

- Auto-patch, proof level, PR, network, model call.
- Semantic type inference, SwiftUI view-body understanding, executed code.
- Detecting every deprecation in an ecosystem; the ruleset is the maintained unit.

## Acceptance tests

1. Python fixture with `@app.on_event("startup")`, `@validator(...)` and
   `from pydantic import BaseSettings` reports three findings at exact lines.
2. TS fixture with `new Vue(...)` and `Vue.filter(...)` reports two findings; a file
   without a `vue` import reports none.
3. Swift fixture importing `SwiftUI` with `NavigationView`, `.foregroundColor(...)` and
   `.onChange(of:perform:)` reports three findings; the same code without the import
   is not certain.
4. Rule loading rejects duplicate ids, unknown ecosystem/shape and missing fields by
   name.
5. CLI exits 0/1/2 as specified; JSON is byte-stable; `--rules` adds a custom rule.
6. Full existing suite stays green.
