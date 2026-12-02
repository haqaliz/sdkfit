# Plan: Cross-ecosystem receiver indexes (T20b)

Completes T20 for the two remaining languages. TDD, offline.

## Rust (`locate/rust_scan.py`)

- `_CrateIndex`: crate source directory, public free-function return chains, and per-file
  public returns.
- `_crate_indexes(root, modules, sdk_package)`: read every checked-in `Cargo.toml`, normalize the
  package name to the crate identifier, keep only top-level `pub fn` chains; a name with more
  than one chain in the crate is dropped.
- `_imports` resolves `use other_crate::helper` (and `other_crate::module::helper` through the
  file path) before the existing same-crate rules.
- `scan_rust` builds the crate index once and passes it to `_local_modules`.

## C# (`locate/csharp_scan.py`)

- `_namespace_returns(modules)`: public `Type.Method` -> SDK return chain across the repo, only
  when the key has one chain.
- `_Visitor` takes an `imported` mapping; `_evidence` for a two-segment helper call
  (`Factory.Make`) falls back to it.
- `scan_csharp` builds the index once and passes it.

## Tests

`tests/locate/test_cross_ecosystem_receivers.py`: Rust crate positive and same-crate duplicate
negative; C# namespace positive and duplicate negative. Existing C# cross-directory and
type-qualified duplicate tests are updated from "not evidence" to rooted evidence, which is the
contract change T20b makes.

## Docs

Capability T20b section and limits, T20 row/status, README/CLAUDE/ARCHITECTURE/ROADMAP/CHANGELOG.
