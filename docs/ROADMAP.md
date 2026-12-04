# SDK Fit: Roadmap

Goal: **reputation and moat** in about 3 months, in parallel with Assay and Pry, so each project
moves at a fraction of full speed. Form: OSS CLI first, GitHub App and hosted later. Stack:
Python via `uv` first; TypeScript analysis decided when planned.

Milestone order is my proposal; reorder freely.

---

## Phase 0: Prove the wedge (weeks 1-3)

**Gate: one real API change, one real repo, one patch that passes a real check.**

| # | Milestone | Done when | State |
|---|---|---|---|
| M0.1 | OpenAPI differ (T1) | Two spec versions diff into typed change records (removed, renamed, required-added, type-changed); unparseable input is a named refusal | **Shipped 2026-10-26** (`src/sdkfit/detect/`, 136 tests) |
| M0.2 | Python call-site locator (T2) | Given a change, finds usages in a Python repo with file and line; ambiguity is reported, never guessed | **Shipped 2026-10-29** (`src/sdkfit/locate/`, 207 tests; T2b mock-assertion forms 2026-12-04) |
| M0.3 | One end-to-end case | A real public SDK change applied to a real repo, with the repo's tests as proof | **Shipped 2026-11-05:** two real cases: `fighthealthinsurance/fighthealthinsurance` @ `56e69cf` (3 certain sites, 3-edit diff, `TESTS_PASSED` on `tests/sync/test_pwyw_checkout.py`) and `yezz123/stripe-template` @ `9d9178c` (mock-assertion site, `TESTS_PASSED` on the offline subset); see `docs/planning/m0-3-first-real-case/evidence.md` and `docs/planning/m0-3-real-case/evidence.md` |

## Phase 1: OSS core (weeks 4-8)

| # | Milestone | Done when | State |
|---|---|---|---|
| M1.1 | Patch proposer seam (T3) | Pluggable proposer (rule-based first, BYOK model optional); output is a diff, never applied unverified | **Shipped 2026-10-29** (`src/sdkfit/propose/`, 114 tests) |
| M1.2 | Proof runner (T4) | Runs tests in an isolated working copy; records `TESTS_PASSED` or `UNVERIFIED` with a cause | **Shipped 2026-10-29** (`src/sdkfit/prove/`, 105 tests) |
| M1.3 | PR writer (T5) | Opens a branch and PR stating the proof level; never touches `master` | **Shipped 2026-11-05** (`src/sdkfit/pr/`, 745 tests; local bare-remote end-to-end, no live GitHub call) |
| M1.4 | `sdkfit check` / `sdkfit fix` CLI | Exit codes reflect proof; JSON output byte-stable | **Shipped 2026-11-05** (`src/sdkfit/cli/`, 870 tests; text + byte-stable JSON) |

## Phase 2: Breadth and proof depth (weeks 8-12)

| # | Milestone | Done when | State |
|---|---|---|---|
| M2.1 | TypeScript/JavaScript locator (T6) | Same contract as the Python locator | **Shipped 2026-11-05** (`src/sdkfit/locate/ts_*.py`, 1,006 tests) |
| M2.2 | Weaker and stronger proofs (T7) | Types/build-only, characterization tests, recorded-call replay, each labelled | **Shipped 2026-11-06** (`src/sdkfit/prove/`, CLI/PR integration, 1,178 tests) |
| M2.3 | MCP schema diffs and `sdkfit probe` (T8) | Agent run against an MCP server or API; reports what worked | **Shipped 2026-11-07** (MCP tool-schema diffs + tool-call locator + `sdkfit probe`, `src/sdkfit/detect/mcp_*.py`, `src/sdkfit/locate/mcp_*.py`, `src/sdkfit/probe/`, 1,436 tests) |
| M2.4 | Benchmark of (change, patch, proof, outcome) | Public set of real changes with how often each proof level held | **Shipped 2026-11-07** (`src/sdkfit/corpus/`, `docs/benchmark/corpus.jsonl`, 1,571 tests; two public local-only seeds, no merge rate yet) |

## Phase 4: Beyond vendor diffs — internal surface intelligence (proposed 2026-11-28)

Two gaps found while checking fresh startup ideas against the existing codebase: both are
"understand what changed in a code surface" problems SDK Fit already half-owns, just with a
different trigger than a vendor's OpenAPI diff.

| # | Milestone | Done when | State |
|---|---|---|---|
| M4.1 | Stale-knowledge scanner (T18) | A maintained per-ecosystem ruleset (Swift/SwiftUI deprecations, FastAPI/Pydantic v2, Vue 3 Composition API) flags code written against a deprecated-but-still-compiling idiom, before any vendor breaking change forces the issue; reuses the locator contract (T2/T6/T11) but needs a new Swift locator and a static ruleset instead of a two-version diff | **Shipped 2026-12-02** (`src/sdkfit/stale/`, `sdkfit stale`, 13 bundled rules, Swift lexical scanner, 34 tests; flag only, no patch) |
| M4.2 | Branch surface-diff reviewer (T19) | Summarizes what an agent-authored branch actually changed at the API-surface/schema/config level (not a line diff), for any repo, not only a vendor-triggered change; reuses T1's diff rendering and T2/T6/T11/T12's locator + receiver-tracking engine against two commits of the *same* repo instead of two vendor spec versions | **Shipped 2026-12-02** (`src/sdkfit/surface/`, `sdkfit review`; five-language surface, T1 spec diff, config diff, call-site reuse; 26 tests, review only) |

Neither replaces T1-T17 (vendor-change detection → patch → proof → PR); both reuse that engine's
locator/diff core for a second trigger: proactive linting (M4.1) and same-repo branch review
(M4.2) instead of reactive vendor-version comparison.

## Phase 3: Provider layer (after the window)

GitHub App, provider-facing migration PRs, hosted. Go, Rust and C# locators on demand.

**T10a (GitHub App remote), T10b (provider migration bundle), T10c (local provider fan-out),
T10d (installed provider fan-out) and T10e (hosted service MVP) shipped 2026-11-11; T11a (Rust
locator), T11b (Go locator) and T11c (C# locator) shipped 2026-11-11; T12a (Rust/Go receiver
tracking) and T12b (C#/Python/TS receiver tracking) shipped 2026-11-12; T12c (annotated return-type
inference) and T12d (typed-parameter inference) shipped 2026-11-14; T12e (cross-file signatures and
closures) shipped 2026-11-15**
(`src/sdkfit/pr/{app,api,github_app,installed}.py`, `src/sdkfit/provider/`, `src/sdkfit/service/`,
`src/sdkfit/locate/`, `Dockerfile`/`docker-compose.yml`/`Caddyfile`, CLI; 2,558 tests). T13a (a
deployable service behind Caddy) and T13b (workers/retries/cancel/metrics/SQLite hardening) shipped
2026-11-12; T10f (webhook-triggered runs) shipped 2026-11-14; T14 (CI and release pipeline) shipped
2026-11-14; T15 (Postgres store, `--database-url` and Kubernetes manifests) shipped 2026-11-16. The
service is containerized, resilient, event-triggerable and horizontally scalable; repo-wide
cross-package receiver indexes shipped as T20 for all five languages (Python, TS/JS, Go, Rust
crates and C# namespaces). T16 (launch readiness) and T17 (rename to SDK Fit) are
ready: PyPI trusted publishing, a GHCR image job, the offline demo, the launch kit and a resolved
`SDK Fit`/`sdkfit` name.

**v0.1.0 released 2026-11-13 (the first tag); v0.2.0 released 2026-11-14; v0.3.0 released 2026-11-15; v0.4.0 released 2026-11-16; v0.5.0 released 2026-11-16**
— see `CHANGELOG.md` and `docs/RELEASE.md`.

---

## Risk register

| ID | Risk | L/I | Mitigation |
|---|---|---|---|
| R1 | Many repos lack tests, so proof is weak | High/High | Proof levels are explicit; `UNVERIFIED` is a first-class output; offer characterization tests |
| R2 | A verified PR still breaks production | Med/High | Say what was proven, no more; never auto-merge |
| R3 | Machine-readable changes are rare for many vendors | High/Med | Start with vendors that publish OpenAPI; changelog text is a hint only |
| R4 | Call-site location is wrong in dynamic code | Med/Med | Report ambiguity; refuse to guess |
| R5 | Coding agents and bots crowd the space | High/Med | Differentiate on the stated proof level and benchmark |
| R6 | Customer code egress concerns | Med/High | Local analysis; BYOK or local models; opt-in |
| R7 | Vendors will not pay until the consumer side has users | High/Med | Consumer first; probe mode as the vendor-facing hook |
| R8 | Language sprawl | High/Med | Python first; each language behind its own fixtures |
