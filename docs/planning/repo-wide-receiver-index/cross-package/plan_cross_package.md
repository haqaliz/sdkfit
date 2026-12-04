# Tech plan: Repo-wide receiver indexes (T20)

Aspect: `cross-package`. Offline, no new dependency.

## 1. TypeScript (`locate/ts_scan.py`)

- `_workspace_packages(root)`: every non-`node_modules` `package.json` with a `name` maps to
  its directory.
- `_package_dir(specifier, packages)`: longest-name match, including subpaths.
- `_reachable(modules, sdk_package, packages)`: package imports add edges from every file in
  the target package to the importer, so a module that imports a reachable workspace package
  is scanned.
- `_exported_names(tree)`: top-level export declarations, re-export clauses and `default`.
- `_global_functions(modules, sdk_package)`: exported helper name -> set of SDK return chains
  across the repo.
- `_imported(...)`: a workspace-package named import binds only when the exported name has one
  unique chain; relative imports keep the shipped resolution.

## 2. Go (`locate/go_scan.py`)

- `_module_path(root)`: the `go.mod` module path.
- `_local_imports(tree, module_path)`: alias -> directory for imports under the module path.
- `_reachable_directories(parsed, local)`: directories that import the SDK, or a package that
  does, through local imports.
- `scan_go` visits reachable directories; `_Visitor` gains `imported` (alias -> function ->
  chain) and `_call_evidence` resolves `pkg.NewClient()` through it. `ScanResult.modules` keeps
  the shipped meaning (files that directly import the SDK).

## 3. Python

No code change; a cross-package fixture guards the existing T12e behavior.

## 4. Tests

`tests/locate/test_cross_package.py`: TS workspace positive, TS duplicate negative, Go module
positive, Python cross-package positive.

## 5. Docs

Capability T20 and its known limits; README/CLAUDE/ARCHITECTURE/ROADMAP/CHANGELOG state; this
PRD and plan.

## Task order (TDD)

1. Fixtures first (red), then the TS index, green.
2. Go index, green.
3. Python guard, full suite.
4. Docs and commit.
