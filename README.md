<p align="center"><img src="assets/sdkfit.svg" width="110" alt="SDK Fit logo"></p>

# SDK Fit

**Keeps your code fitted to the APIs it depends on.** Detects breaking API changes, patches the
affected calls, and proves the fix against your own checks before it opens a pull request.

[![Status](https://img.shields.io/badge/status-T1%20%2B%20T2%20%2B%20T3%20%2B%20T4%20%2B%20T5%20%2B%20T6%20%2B%20T7%20%2B%20MCP%20%2B%20probe%20%2B%20benchmark%20%2B%20GitHub%20App%20%2B%20provider%20%2B%20fan-out%20%2B%20installed%20fan-out%20%2B%20provider%20service%20%2B%20Rust%20%2B%20Go%20%2B%20C%23%20%2B%20receivers%20%2B%20deploy%20%2B%20resilience%20%2B%20CLI%20shipped-yellow)](docs/ROADMAP.md)
[![Version](https://img.shields.io/badge/version-0.6.0-blue)](CHANGELOG.md)
[![CI](https://github.com/haqaliz/sdkfit/actions/workflows/ci.yml/badge.svg)](https://github.com/haqaliz/sdkfit/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

[Website](https://haqaliz.github.io/sdkfit/) · [Vision](VISION.md) · [Roadmap](docs/ROADMAP.md) · [Architecture](docs/technical/ARCHITECTURE.md) · [Capabilities](docs/technical/CAPABILITY_ROADMAP.md)

---

## Install

```sh
pip install sdkfit
sdkfit --version
```

From source:

```sh
git clone https://github.com/haqaliz/sdkfit.git
cd sdkfit
uv sync
uv run sdkfit --version
```

The launch demo runs offline in about 30 seconds: `bash scripts/launch_demo.sh`.

## Status

**T1 (change detection), T2 (Python call-site location), T3 (patch proposal), T4 (proof runner),
T5 (PR writer), T6 (TypeScript/JavaScript call-site location), T7 (proof ladder), T8 (MCP
tool-schema diffs, Python tool-call location and `sdkfit probe`), T9 (benchmark corpus), T10a (GitHub
App remote), T10b (provider migration bundle), T10c (local provider fan-out), T10d (installed
provider fan-out), T10e (hosted provider service), T10f (webhook-triggered runs), T11a (Rust
call-site location), T11b (Go call-site location), T11c (C# call-site location), T12a (Rust/Go
receiver tracking), T12b (C#/Python/TS receiver tracking), T12c (annotated return-type inference),
T12d (typed-parameter inference), T12e (cross-file signatures and closures), T13a (deployable
service), T13b (service resilience), T14 (CI and release pipeline), T15 (hardened cloud deployment),
T16 (launch readiness), T17 (rename to SDK Fit), T18 (stale-knowledge scanner), T19 (branch
surface-diff reviewer) and the `sdkfit check` / `sdkfit fix` / `sdkfit provider migrate` /
`sdkfit provider serve` / `sdkfit probe` / `sdkfit stale` / `sdkfit review` / `sdkfit corpus` CLI
are shipped.**
`src/sdkfit/detect/` diffs two OpenAPI 3.x documents — and two MCP `tools/list` documents — into typed
`Change` records; `src/sdkfit/locate/` turns one of those records into call sites with file, line and
column, and keeps anything it cannot prove in a separate ambiguity list — Python via `ast`,
TypeScript/JavaScript, Rust, Go and C# via tree-sitter, and MCP `call_tool` sites via `locate_mcp`; no
Node, Rust, Go or .NET analysis runtime; `src/sdkfit/propose/` turns the certain sites into a candidate
diff and never applies it;
`src/sdkfit/prove/` applies that diff to a copy and runs every configured proof stage before and
after, recording the strongest level that actually passed (`TESTS_PASSED`, `CHARACTERIZED`,
`REPLAYED`, `TYPES_BUILD_ONLY`) or `UNVERIFIED` with a reason; `src/sdkfit/pr/` renders a
deterministic PR whose title and body state that level, then clones a clean checkout, commits the
exact diff to a new branch and opens the PR through your own `git` and `gh` or a GitHub App
installation (`--remote app`); `src/sdkfit/provider/` loads a portable migration bundle and
`src/sdkfit/cli/` runs it through the same pipeline; `src/sdkfit/service/` queues one bundle in SQLite,
runs the installed fan-out with a bounded worker pool and serves a bearer-token API; `src/sdkfit/probe/`
connects to an MCP server over stdio, runs tasks through a user-supplied agent and reports what
worked; `src/sdkfit/corpus/` records `(change, patch, proof, outcome)` runs and reports by
level/outcome; `src/sdkfit/stale/` scans a repository against a checked-in per-ecosystem ruleset and
flags deprecated-but-still-compiling idioms (SwiftUI, FastAPI/Pydantic v2, Vue 3), without a vendor
diff and without patching; `src/sdkfit/surface/` reviews two commits of the same repository as an
API-surface diff (exported symbols, OpenAPI schema, dependencies/config) and reuses the shipped
locators to show the in-repo call sites still using a removed or changed shape. The analysis and
proof run fully offline; only the final push and PR call touch a remote. Read `CLAUDE.md` before
writing any code here.

## CLI

```sh
uv run sdkfit check path/to/repo --old v1.yaml --new v2.yaml
uv run sdkfit check path/to/ts-repo --old v1.yaml --new v2.yaml --language ts
uv run sdkfit check path/to/rust-repo --old v1.yaml --new v2.yaml --language rust
uv run sdkfit check path/to/go-repo --old v1.yaml --new v2.yaml --language go \
    --sdk-package github.com/stripe/stripe-go/v76 --package-name stripe
uv run sdkfit check path/to/csharp-repo --old v1.yaml --new v2.yaml \
    --language csharp --sdk-package Stripe
uv run sdkfit check path/to/ts-repo --old v1.yaml --new v2.yaml --language ts \
    --receiver "StripeClient.create=Client"
uv run sdkfit fix path/to/repo --old v1.yaml --new v2.yaml \
    --check "python -m pytest -q"
uv run sdkfit fix path/to/no-test-repo --old v1.yaml --new v2.yaml \
    --build "python -m compileall -q ." --require TYPES_BUILD_ONLY
uv run sdkfit check path/to/mcp-repo --source mcp \
    --old tools-v1.json --new tools-v2.json
uv run sdkfit provider migrate path/to/customer-repo \
    --bundle stripe-v2500-v2596.json --open-pr --remote app
uv run sdkfit provider migrate --repos repos.txt \
    --bundle stripe-v2500-v2596.json --open-pr --remote app
uv run sdkfit provider migrate --installed \
    --bundle stripe-v2500-v2596.json --open-pr --remote app
uv run sdkfit provider serve --bundles ./bundles --db ./sdkfit.db \
    --api-token "$SDKFIT_API_TOKEN" --app-id 123 \
    --app-installation-id 456 --app-private-key app.pem
uv run sdkfit probe \
    --server-cmd "python server.py" --tasks tasks.json --agent "python agent.py"
uv run sdkfit stale path/to/repo
uv run sdkfit stale path/to/repo --rules ./team-rules/ --json
uv run sdkfit review path/to/repo --base origin/main
uv run sdkfit review path/to/repo --base v1.2.0 --head HEAD --json
uv run sdkfit corpus report --corpus docs/benchmark/corpus.jsonl
```

`check` exits 0 when no affected site exists and 1 when one does; `fix` prints the diff and the proof,
and `--open-pr` opens a PR whose title states the level. `--require` chooses the level a run must
reach; `--build`/`--characterize`/`--replay` add the weaker stages; `--source mcp` selects the MCP
loader/differ/locator. `stale` exits 0 when no deprecated idiom is found, 1 when one is, and 2 on a
bad ruleset; it never patches. `review` exits 0 when the branch has no surface change, 1 when it
does, and 2 on a git/config error; it never patches. `provider migrate` runs the same pipeline from a portable JSON bundle and
prints a provider report; `--repos FILE` runs it once per listed checkout, `--installed`
discovers and runs it over the app installation's non-archived repositories, and `provider serve`
queues that installed run over HTTP. `probe` starts a local MCP
server over stdio, runs the task file through your agent command and reports what worked (exit 0 all
tasks, 1 a failed task, 2 usage/connection).
`corpus` records a `fix --json` run, updates a human outcome and reports by level/outcome. `--json`
is byte-stable. Repeated inputs can live in `sdkfit.toml` under `[locate]` (`source`, `language`,
`sdk_package`, `package_name`, mappings) and `[sdkfit]`; probe/corpus use flags only. `language` is
`python`, `ts`, `rust`, `go` or `csharp`; `source = "mcp"` remains Python-only.

`--language rust` scans `.rs` files with tree-sitter and needs no Rust toolchain. In `sdkfit.toml`,
`[locate] sdk_package` is the crate name as written in `use` (for example `stripe`), and the shared
`[locate.operations]`/`[locate.fields]` tables map the spec to Rust chains, e.g.
`"POST /v1/charges" = "Charge.create"` and `"Charge.amount" = "amount_cents"`. Supported shapes are
associated calls (`Charge::create(&params)`), struct literals (`CreateCharge { amount_cents: amount }`),
field access through a tracked binding (`params.amount_cents`), and `use` aliases
(`use stripe::Charge as StripeCharge`). **Receiver tracking** (T12a) roots a client built with
`Client::new(...)`/`Client::default(...)`, a type annotation (`let client: Client = ...`) or a
`[locate.receivers]` entry (`"make_client" = "Client"`), so `client.charges().create(...)` locates as
`Client.charges.create`; `--receiver "make_client=Client"` does the same from the CLI. Limits: a
method chain on an untracked receiver, macros, re-exported crates, and multi-hop struct data flow are
not followed; they report no site rather than a guessed one. A `fields` mapping that changes the
spelling locates the site, but `fix` proposes a rename only when the located spelling equals the
spec's old name (the shipped proposer rule); otherwise it reports `NO_EDITABLE_SITES` and the
customer renames manually.

`--language go` scans `.go` files with tree-sitter and needs no Go toolchain. `sdk_package` is the
Go **import root** (for example `github.com/stripe/stripe-go/v76`): the root import and every
subpackage under it are rooted, and the chain keeps the relative subpackage (`.../v76/charge` ->
`charge.New`). `--package-name` (or `[locate] package_name`) supplies or overrides the root import's
package clause; subpackages infer their name, and an explicit import alias always wins. Supported
shapes are package-qualified calls (`stripe.Charge.New(...)`, `charge.New(...)`), composite literals
(`&stripe.ChargeParams{AmountCents: 100}`), field access through a tracked `var`/`:=` binding
(`params.AmountCents`), and import aliases. **Receiver tracking** (T12a) roots a client built with a
pointer/simple annotation (`var client *stripe.Client`), a composite literal
(`client := &stripe.Client{}`) or a `[locate.receivers]` entry (`"stripe.NewClient" = "Client"`), so
`client.Charges.New(...)` locates as `Client.Charges.New`; `--receiver "stripe.NewClient=Client"`
does the same from the CLI (the key may omit the root package). Limits: method chains on an untracked
value, dot imports, reflection, and multi-hop data flow are not followed; they report no site rather
than a guessed one. `fix` follows the same proposer rule as Rust.

`--language csharp` scans `.cs` files with tree-sitter and needs no .NET toolchain. In `sdkfit.toml`,
`[locate] sdk_package` is the C# **namespace root** (for example `Stripe`): root usings, subnamespace
usings and aliases root the simple type name, and the canonical chain drops the namespace and
subnamespace (`Stripe.Services.ChargeService` -> `ChargeService`). Supported shapes are `using`
aliases (`using Charge = Stripe.Charge;`), static calls (`ChargeService.Create(...)`) and calls on a
tracked `new` binding (`var service = new ChargeService(); service.Create(options)`), object
initializers (`new ChargeCreateOptions { AmountCents = 100 }`) and property access through a tracked
binding (`options.AmountCents`). **Receiver tracking** (T12b) roots a client built with `new`, an
explicit declared type or a `[locate.receivers]` entry (`"StripeClient.Create" = "Client"`), so
`client.Charges.Create(...)` locates as `StripeClient.Charges.Create`; `--receiver` does the same
from the CLI. The shared `[locate.operations]`/`[locate.fields]` tables map the spec to C# chains,
e.g. `"POST /v1/charges" = "ChargeService.Create"` and
`"ChargeCreateOptions.AmountCents" = "AmountCents"`. Limits: method chains on an untracked receiver,
`using static`, `dynamic`, reflection, multi-hop initializer flow and same-name local types are not
followed; they report no site rather than a guessed one. `fix` follows the same proposer rule as
Rust, and MCP stays Python-only.

**Receiver tracking (T12) is uniform across the five languages.** A client built with a visible
construction (`Client::new`, `new Client()`, `Client(...)`), a type annotation, or a
`[locate.receivers]`/`--receiver` factory entry roots its chain as `Type.resource.method`, e.g.
Python `client = stripe.Client(...); client.charges.create(...)` -> `Client.charges.create`, and
TypeScript `const client = new StripeClient(...); client.charges.create(...)` ->
`StripeClient.charges.create`. T12c also reads a same-file function/method's annotated return type
(`def make_client() -> stripe.Client`, `function makeClient(): StripeClient`,
`fn make_client() -> Client`, `func newClient() *stripe.Client`, `StripeClient MakeClient()`) and
roots the assigned receiver. T12d roots an annotated parameter inside its function/method body
(`def create(client: stripe.Client)`, `function create(client: StripeClient)`,
`fn create(client: &Client)`, `func create(client *stripe.Client)`,
`Create(StripeClient client)`). T12e indexes annotated helper signatures across the same
package/module/namespace (Go directory, C# directory, Python/TS/Rust imports) and lets a
function/arrow/closure inherit the enclosing bindings; a duplicate name is ambiguous, and a helper
imported from another package stays unrooted. See each language's limits above.

```python
from sdkfit.detect import diff, load
from sdkfit.locate import LocateConfig, locate
from sdkfit.pr import GitGhRemote, write_pr
from sdkfit.propose import propose
from sdkfit.prove import prove

changes = diff(load("v1.yaml"), load("v2.yaml")).changes
for change in changes:
    located = locate(change, "path/to/repo", LocateConfig(sdk_package="stripe"))
    proposal = propose(change, located, "path/to/repo")
    result = prove(proposal, "path/to/repo", ["python", "-m", "pytest", "-q"])
    result.level      # TESTS_PASSED, or UNVERIFIED with a cause
    proposal.skipped  # what SDK Fit refused to touch, and why
    pr = write_pr(proposal, result, "path/to/repo", remote=GitGhRemote())
    pr.url            # the PR, when OPENED
    pr.refusal        # DIRTY_CHECKOUT, DEFAULT_BRANCH, ... when REFUSED
```

### GitHub App remote

`sdkfit fix ... --open-pr --remote app` opens the PR as a GitHub App instead of through `gh`. The app
needs `contents:write` and `pull_requests:write` permissions and must be installed on the repository.
The inputs are flags or environment variables; a flag wins:

| Flag | Environment |
|---|---|
| `--app-id` | `SDKFIT_GITHUB_APP_ID` |
| `--app-installation-id` | `SDKFIT_GITHUB_APP_INSTALLATION_ID` |
| `--app-private-key PATH` | `SDKFIT_GITHUB_APP_PRIVATE_KEY` (a path) |
| `--api-url URL` | `SDKFIT_GITHUB_API_URL` |

The private key is read from a path; key content is never read from the environment. `--remote`
requires `--open-pr`, and `--remote gh` (the default) keeps the existing `gh` path. The app remote is
self-hosted: the service ships with a Docker Compose + Caddy deployment (`docs/technical/DEPLOYMENT.md`),
while `--installed` uses the same app identity for discovery
and cloning and `sdkfit provider serve` exposes the installed fan-out as a local service. `--api-url`
also targets a self-hosted GitHub Enterprise endpoint.

### Provider migration bundle

A provider can package one migration as a JSON bundle and run it against one local checkout, a list
of checkouts or the app installation with
`sdkfit provider migrate [<repo>|--repos FILE|--installed] --bundle PATH`. The bundle names the
provider and migration, the source and language (`python`, `ts`, `rust`, `go` or `csharp`), the two
spec files (resolved relative to the bundle), the locate config, the required proof level and the
optional stage commands:

```json
{
  "provider": "stripe",
  "migration": "v2500-v2596-payment-method-types",
  "source": "openapi",
  "language": "python",
  "old": "v2500.yaml",
  "new": "v2596.yaml",
  "locate": {
    "sdk_package": "stripe",
    "operations": {"POST /v1/checkout/sessions": "checkout.Session.create"},
    "fields": {"amount": "amount_total"}
  },
  "require": "TESTS_PASSED",
  "check": ["python", "-m", "pytest", "-q", "tests/test_checkout.py"],
  "build": [],
  "characterize": [],
  "replay": [],
  "breaking_only": false
}
```

A Go bundle sets `"language": "go"` and adds `"package_name": "stripe"` inside `locate` next to the
import-root `sdk_package`; other languages ignore `package_name`. A C# bundle sets
`"language": "csharp"` and puts the namespace root in `locate.sdk_package` (for example `Stripe`);
`source = "mcp"` remains Python-only for bundles too.

`sdkfit provider migrate <repo> --bundle PATH [--open-pr] [--remote gh|app] [--app-id ID]
[--app-installation-id ID] [--app-private-key PATH] [--api-url URL] [--check CMD]
[--require LEVEL] [--allow-below-required] [--allow-unverified] [--json]` builds the same
`CliConfig` as `fix`, applies `--check`/`--require` over the bundle and runs the same detect →
locate → propose → prove pipeline. The text report is a `provider`/`migration` header followed by
the fix report; `--json` wraps the fix results and summary in a provider envelope (`command`,
`provider`, `migration`, `repo`, `results`, `summary`). The exit code is `fix_exit`, and `--open-pr`
uses the same T5 guardrails and gh/app remote. A bundle never upgrades the proof level: `require`
is the bar and `fix_exit` decides whether it was met.

`<repo>`, `--repos FILE` and `--installed` are mutually exclusive and exactly one is required. The
repos file is UTF-8 text with one local path per line; blank lines and lines whose stripped form
starts with `#` are ignored, `~` is expanded and relative paths resolve against the file's parent. A
missing or unreadable file, a non-file, or an empty list exits 2.

`sdkfit provider migrate --repos FILE --bundle PATH` runs the bundle once per listed checkout. The
bundle and its `CliConfig` are loaded once, so `--check`/`--require` apply to every repo; when
`--open-pr` is set the selected gh/app remote is constructed once and reused for one PR per repo.
Repos run sequentially in file order. A listed path that is not a directory is a per-repo
`error: not a directory` and the remaining repos still run. The text report is the
`provider`/`migration` header, one `repo:` block per repo (the fix report, or `error: ...`) and a
`repos: N, passed: X, failed: Y` summary; `--json` is a fan-out envelope (`command`, `provider`,
`migration`, `repos: [{repo, results, summary, exit, error}]`, `summary`). The exit code is 0 only
when every repo meets the requirement and every requested PR opened, 1 when any repo failed, and 2
on usage/bundle/repos-file/global spec/config errors (a shared spec refusal aborts the whole run).

`sdkfit provider migrate --installed --bundle PATH` discovers the app installation's non-archived
repositories through `GET /installation/repositories` (paginated, API order) and runs the bundle
over them. It uses the app identity above from flags or `SDKFIT_GITHUB_APP_*`/`SDKFIT_GITHUB_API_URL`;
missing inputs or an unreadable key exit 2. `--remote gh` is rejected (`--installed requires
--remote app`), and `--remote` is otherwise only meaningful with `--open-pr`. The installation token
is minted once and shared by discovery, every clone and, under `--open-pr`, one `GitHubAppRemote`
built from that same token; without `--open-pr` the run is a dry run with no PR call. Each repo is
cloned with the app credential helper into a temp checkout (the token is in the git child's
environment, never argv or the URL) and the temp dir is removed even when the clone fails; the
pipeline runs in that checkout, so no local path is written. A repo whose clone fails is a per-repo
`error: ...` and the remaining repos still run; a token or discovery failure aborts with exit 2. The
report, summary and exits are the `--repos` fan-out's, with `repo` = `owner/name`.

The fan-out has no rollback: earlier repos may already have branches or PRs when a later repo fails,
and the report names every repo. It is sequential and mints one app token per run; parallelism,
retries, repo filtering and a provider note in the PR body are deferred. `sdkfit provider serve`
wraps the installed fan-out in a local service; its own limits are below.
The bundle and repos file are trusted operator input, not a sandbox: their stage commands run as
given.

### Provider service

`sdkfit provider serve --bundles DIR (--db PATH | --database-url URL) --api-token TOKEN
[--webhook-secret SECRET] [--trigger EVENT[.ACTION]=BUNDLE ...] [--host 127.0.0.1] [--port 8080]
[--run-timeout 3600] [--poll 1.0] [--workers N] [--retries N] [--dry-run] [--app-id ID]
[--app-installation-id ID] [--app-private-key PATH] [--api-url URL]` starts a self-hosted HTTP
service and N background workers (default 1, max 16).
`--api-token`/`SDKFIT_API_TOKEN` is required and non-empty, `--bundles` must be an existing directory,
and exactly one of `--db` (the SQLite store, created and migrated on open) or
`--database-url`/`SDKFIT_DATABASE_URL` (the Postgres store; install `sdkfit[postgres]`) is required;
a bad value or an out-of-bounds `--workers` (1..16) or `--retries` (0..10) is a named usage error
(exit 2). The Postgres queue claims rows with `FOR UPDATE SKIP LOCKED`, so several replicas can share
it. For a Kubernetes deployment (TLS, rate limits, HPA, Postgres) see
`docs/technical/CLOUD.md`.
`--webhook-secret`/`SDKFIT_WEBHOOK_SECRET` is optional. `--dry-run` runs the installed fan-out with no
PR call. The app identity is the T10a one; the child receives the private key path, never its
contents.

`POST /runs` with `Authorization: Bearer TOKEN` and `{"bundle": "stripe-v2500-v2596.json"}` queues a
run and returns 201 `{"id","status":"queued","bundle"}`; an `Idempotency-Key` header returns the
existing run with 200. The bundle name is relative, must end in `.json` and must resolve inside
`--bundles`; absolute paths, `..`, symlink escapes, missing files and non-JSON names are 400, and a
body over 64 KiB is 413. `GET /runs/{id}` returns the durable record including the `report` and
`exit` once finished, `GET /runs?limit=N` (1..200, default 50) returns `{"runs":[...]}` newest-first,
and `GET /health` returns `{"status":"ok"}` without auth. Unknown paths are 404, wrong methods 405,
and auth failures are 401 with `WWW-Authenticate: Bearer`.

`POST /runs/{id}/cancel` (bearer) answers 202 `{"id","status":"cancelled"}` for a queued run and 202
`{"id","status":"cancelling"}` for a running one; the runner polls the request and stops the CLI's
process group (SIGTERM, then SIGKILL after five seconds), so its git children die with it. An unknown
id is 404; a run that is already succeeded, failed or cancelled is 409 `{"error":"run is
<status>","status":...}`. `GET /metrics` (bearer) returns Prometheus text with
`sdkfit_runs{status="queued|running|succeeded|failed|cancelled"} N` for every status and
`sdkfit_workers N`, as `text/plain; version=0.0.4; charset=utf-8`.

`POST /webhooks/github` is exempt from the bearer token but requires `--webhook-secret`; without one
the route is 404. It verifies `X-Hub-Signature-256: sha256=<hex>` with HMAC-SHA256 in constant time
(401 on a bad signature), parses a JSON object (400 otherwise), and records
`X-GitHub-Delivery`/`X-GitHub-Event`/`action`/`installation`/`payload` as 202
`{"status":"recorded"}`. A duplicate delivery is 202 and leaves one row.

A verified delivery can also queue a run via `--trigger EVENT[.ACTION]=BUNDLE` (repeatable; requires
`--webhook-secret`). The event is `X-GitHub-Event`, the action is the payload `action`; an exact
`event.action` trigger wins over an actionless `event` trigger. On a match the service creates a
normal installed-fan-out run with `webhook:<delivery>` as its idempotency key and answers 202
`{"status":"recorded","run":{"id","status","bundle"}}`; a non-match records only, and a duplicate
delivery returns the same run. The bundle must be a `.json` file confined to `--bundles`; a bundle
deleted after startup queues a run that fails with the normal missing-bundle error, not a webhook
error. The mapping is operator config, never bundle content, so a bundle cannot auto-run itself.

Each worker claims the oldest queued run, invokes the shipped `provider migrate --installed --bundle
PATH --json` child (`--open-pr --remote app` unless `--dry-run`) once, and stores the fan-out
report/exit. A report-bearing finish (exit 0/1) is terminal and never retried, so an already-opened
PR is not duplicated; a timeout, exit 2, exception or invalid report has no report and is re-queued up
to `--retries` times, with `attempts` visible on the run. A cancelled run is terminal too. On startup
the service reclaims stranded `running` rows: a run whose cancel was requested finishes `cancelled`,
and the rest are re-queued. All responses are canonical JSON (sorted keys, compact separators, one
newline). The token and webhook secret are compared with `hmac.compare_digest`, never stored or
logged, and the child gets only the app private key path.

The service is a single process with N worker threads: SQLite is the queue and history, claims are
atomic, and a run can outlive the HTTP request. There is no rate limiting, CORS, authentication
beyond the bearer token or web UI; expose it behind a TLS-terminating reverse proxy with a real token,
never directly on the internet. A restart keeps the run history and recovers stranded runs,
`--run-timeout` kills a stuck child, and `--retries` only covers report-free infrastructure failures.
The container + Caddy stack and the operator guide are in
[`docs/technical/DEPLOYMENT.md`](docs/technical/DEPLOYMENT.md).

`uv run pytest` — no network, no model calls.

MCP `tools/list` documents use the same records:

```python
from sdkfit.detect import diff_mcp, load_mcp
from sdkfit.locate import McpLocateConfig, locate_mcp

changes = diff_mcp(
    load_mcp("tools-v1.json"),
    load_mcp("tools-v2.json"),
).changes
changes[0].kind     # endpoint_removed, property_required_added, enum_narrowed, ...
changes[0].location # method="tool", path=<tool name>, pointer="#/tools/<tool>/..."
site = locate_mcp(changes[0], "path/to/repo", McpLocateConfig(client_package="mcp"))
site.certain        # call_tool("name", {"amount": ...}) keys, rooted in ClientSession
```

`sdkfit check --source mcp` and `sdkfit fix --source mcp` use the same MCP diff and locator. The
Python locator covers the high-level `ClientSession.call_tool` pattern; TypeScript and low-level
`send_request` calls are follow-ups.

## Benchmark

`docs/benchmark/corpus.jsonl` records `(change, patch, proof, outcome)` runs. The two public M0.3
cases are `local_only`/`TESTS_PASSED`; no merge outcome exists yet, so the report shows no merge
rate.

```sh
uv run sdkfit corpus report --corpus docs/benchmark/corpus.jsonl
```

A run enters with `sdkfit corpus record --from fix.json ...`; a human outcome is added with
`sdkfit corpus outcome <id> merged --outcome-url <pr>`. The corpus is local and opt-in; nothing is
uploaded.

## What SDK Fit is

Two modes sharing one run-and-verify core:

- **Upgrade (lead):** a vendor changes an API. SDK Fit reads the change from a machine-readable
  source (OpenAPI diff first), finds the affected calls in your repo, proposes a patch, and runs
  your checks. The PR says which proof level it reached.
- **Probe (second):** point SDK Fit at an MCP server (`sdkfit probe`), run tasks through your own agent
  command, and see which tools an agent could actually use. No model ships; the report is an
  observation, not a proof level.

## Proof levels

| Level | Meaning |
|---|---|
| `TESTS_PASSED` | Your tests pass after the patch |
| `CHARACTERIZED` | Your characterization command passes before and after (SDK Fit does not generate it) |
| `REPLAYED` | Your recorded-call replay passes before and after (you supply the recording) |
| `TYPES_BUILD_ONLY` | Your build/type-check passes before and after, nothing more (weak, labelled) |
| `UNVERIFIED` | No acceptable proof ran |

You choose the level you require. A model may propose the patch; running the checks decides the label.
Every configured stage runs; any red stage is `UNVERIFIED`, and the strongest green stage is the
label.

## Scope

Languages: Python, TypeScript/JavaScript, Rust, Go and C# shipped. Change sources: OpenAPI
and MCP tools/list diffs, with the Python MCP tool-call locator; SDK metadata later. Consumer side
first; the provider bundle (T10b) packages that run for one repo, local fan-out over a repos file
(T10c) and installed fan-out through the app (T10d) run it across checkouts, and the local
`sdkfit provider serve` (T10e) queues the installed run; webhook-triggered runs (T10f), a Docker
Compose + Caddy deployment (T13a), bounded retries/cancel/metrics/recovery (T13b) and a Postgres +
Kubernetes deployment (T15) are shipped.

## Docs

- [`VISION.md`](VISION.md)
- [`CLAUDE.md`](CLAUDE.md)
- [`CHANGELOG.md`](CHANGELOG.md)
- [`examples/README.md`](examples/README.md)
- [`docs/ROADMAP.md`](docs/ROADMAP.md)
- [`docs/RELEASE.md`](docs/RELEASE.md)
- [`docs/technical/CAPABILITY_ROADMAP.md`](docs/technical/CAPABILITY_ROADMAP.md)
- [`docs/technical/ARCHITECTURE.md`](docs/technical/ARCHITECTURE.md)

## Support the project

If SDK Fit is useful to you, you can chip in with a crypto donation:

<a href="https://nowpayments.io/donation?api_key=52f38854-167a-4828-a00f-0424ab7dcc1e" target="_blank" rel="noreferrer noopener">
    <img src="https://nowpayments.io/images/embeds/donation-button-black.svg" alt="Crypto donation button by NOWPayments">
</a>

## Lineage

One of three siblings scaffolded on 2026-10-22 with [Assay](../assay) and [Pry](../pry), sharing
house DNA with [Belay](../belay) and [Plumb](../plumb). Standalone by design.
