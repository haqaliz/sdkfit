# PRD: Repo-wide receiver indexes (T20)

## Problem

T12e resolves annotated helper return types only within one package, module or namespace.
A monorepo that imports a client factory from another package (`@scope/lib`, a Go subpackage,
or a sibling Python package) leaves the receiver unrooted, so its call sites are missed even
though the evidence is written in the repo.

## Goal

A repo-wide index of annotated helper returns, resolved across package boundaries, so a
receiver built by a cross-package factory is rooted and its call sites are certain. The shared
certainty policy and the "no guess" rule are unchanged.

## Scope (v1)

- **TypeScript/JavaScript**: discover workspace packages from every checked-in `package.json`
  `name`; follow package-name imports for reachability; resolve named imports through a
  repo-wide exported-helper index, only when the exported name resolves to one return chain.
- **Go**: read the `go.mod` module path; map imports under it to package directories; follow
  those imports for reachability; resolve `pkg.NewClient()` through the target package's
  annotated returns.
- **Python**: cross-package absolute and relative imports are already resolved by T12e; lock
  the behavior with a fixture.
- **No new dependency, no execution, no network.** Read-only text analysis.

## Non-goals

- Rust cross-crate and C# cross-namespace indexes; the next slice.
- `tsconfig` `paths`, npm `exports` maps, `import * as` from a workspace package, default
  imports from a workspace package.
- Go multi-module `replace` graphs.
- Semantic inference beyond written annotations.

## Acceptance tests

1. A TS workspace app imports `makeClient` from `@scope/lib`; `client.amount` is a certain site.
2. The same exported helper name in two packages with different return chains is not evidence.
3. A Go app imports `example.com/app/lib`; `lib.NewClient()` roots the receiver and
   `client.Charges.New` is a certain call site.
4. A Python app imports `make_client` from a sibling package; the receiver roots.
5. The full locate suite and the full repo suite stay green.
