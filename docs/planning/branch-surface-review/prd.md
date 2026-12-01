# PRD: Branch surface-diff reviewer (T19)

## Problem

A branch review is still a line diff. An agent can rename an exported function, drop a
parameter, change an OpenAPI field or bump a dependency, and the reviewer has to reconstruct
the API surface delta by reading the diff. The existing engine already has typed change
records and per-language locators; they are only wired to a vendor's two spec versions.

## Goal

`sdkfit review <repo> --base <rev> [--head <rev>]` reports what changed at the surface level
between two commits of the same repo: exported symbols removed/added/signature-changed,
OpenAPI schema changes, dependency/config changes, and the in-repo call sites still using a
removed or changed shape. It never patches, proves or opens a PR.

## Scope (v1)

- **Trigger**: two revisions of the same repository. `--head` defaults to `HEAD`. Changed
  files come from `git diff --name-status`; blob text from `git show`.
- **Surface extractors** (text in, declarations out):
  - Python: top-level public functions/classes and public class methods.
  - TypeScript/JavaScript: exported declarations and public class members.
  - Go: exported top-level funcs/types and exported methods.
  - Rust: `pub` top-level items and `pub` methods inside `impl` blocks.
  - C#: public types and public methods/properties.
- **Schema**: a changed YAML/JSON file that is a valid OpenAPI 3.x document on both sides is
  diffed with the shipped T1 `detect.parse` + `detect.diff`, so the output carries the same
  typed `Change` records as `sdkfit check`.
- **Config**: added/removed dependencies and values in `pyproject.toml`, `package.json` and
  `sdkfit.toml`.
- **Call sites**: for a removed or signature-changed symbol, synthesize the shipped component
  query and run the shipped locator (`locate`, `locate_ts`, `locate_go`, `locate_rust`,
  `locate_csharp`) with the repo's own package name. Certain sites and ambiguity groups are
  reported. Receiver tracking is the shipped scanner behavior, unchanged.
- **CLI**: `sdkfit review <repo> --base REV [--head REV] [--json]`. Exit 0 no surface change,
  1 any change, 2 usage/git/config error. Text and byte-stable JSON.
- **No writes**: the repo is read-only; no branch, commit, patch or PR.

## Non-goals

- Patch proposal, proof, PR.
- Semantic type inference beyond written annotations.
- Every member of every language: v1 covers the exported/top-level surface and public
  members listed above; nested/internal shapes are the next slice.
- Renaming across files (a removed name and an added name are reported separately; the
  locator still finds call sites of the removed name).

## Acceptance tests

1. A branch removing a Python public function reports `symbol_removed` and the in-repo call
   sites that still call it; a relative-import-only site is not claimed as a call site.
2. A TS exported function whose parameter changed reports `signature_changed` with before/after.
3. An OpenAPI document changed on the branch reports the shipped typed T1 changes.
4. A dependency added to `pyproject.toml` and one removed from `package.json` are reported.
5. Go, Rust and C# public top-level changes are reported.
6. Exit 0/1/2, text/JSON deterministic, and the repo is untouched.
