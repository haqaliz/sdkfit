# Tech plan: Branch surface-diff reviewer (T19)

Aspect: `review`. Offline except local `git`; no new dependency.

## 1. Model (`surface/model.py`)

- `SymbolKind` = `symbol_added | symbol_removed | signature_changed`.
- `SymbolChange(language, path, symbol, kind, before, after, call_sites, ambiguous)`.
- `SpecDiff(path, changes, unanalyzed)` where `changes` are the shipped `Change` records.
- `ConfigChange(path, key, before, after)`.
- `ReviewReport(base, head, files, symbols, specs, config)` with `to_dict`/`to_json`.
  Byte-stable JSON, canonical ordering.

## 2. Extractors (`surface/extract.py`)

`surface(text, language) -> dict[name, signature]`; one read-only text pass.

- Python: `ast`; top-level public `def`/`async def`/`class`, public class methods;
  signature from `ast.unparse(args)` + returns.
- TypeScript/JavaScript: tree-sitter; top-level `export_statement` declarations
  (function/class/interface/type/const) and public class methods/fields.
- Go: exported top-level funcs/types and exported methods (`Type.Method`).
- Rust: `pub` top-level items and `pub` methods inside `impl` blocks (`Type.method`).
- C#: `public` types and public methods/properties inside namespaces/classes.
- Signature = whitespace-collapsed header (to the body) for functions/methods;
  full declaration for types/interfaces.

## 3. Git (`surface/git.py`)

- `changed_files(root, base, head)` from `git diff --name-status --no-renames`.
- `blob(root, rev, path)` from `git show rev:path` (UTF-8, replace errors).
- `check_rev` validates both revisions; `GitError` carries stderr.
- No checkout, no write, no temp directory.

## 4. Config (`surface/config.py`)

- `diff_config(path, old, new)`: flatten TOML/JSON to dotted keys; report
  add/remove/value change. `pyproject.toml`, `package.json`, `sdkfit.toml`.
- Invalid syntax is unanalyzed, never a crash.

## 5. Review (`surface/review.py`)

- Iterate changed files. Language by suffix; config by name; otherwise try the OpenAPI
  `detect.parse` on both sides and `detect.diff`. An added/deleted spec diffs against a
  minimal document, so T1 reports the whole surface.
- Symbol diff: removed/added/signature-changed.
- Call sites for removed/signature-changed: synthesize the shipped endpoint query
  (`Location("#/_sdkfit", method="get", path="/_sdkfit")` + `operations={"GET /_sdkfit": chain}`)
  and run the shipped `locate*` with the repo's own package/crate/module name. Candidates:
  the leaf, `Type.leaf`, and the file-derived module + leaf; merge certain sites and
  ambiguity groups. Package identity: `pyproject.toml`, `package.json`, `go.mod`,
  `Cargo.toml`, C# root namespace (`.csproj` or the file's namespace).
- No patch, proof or PR.

## 6. CLI (`cli/main.py`, `cli/report.py`)

- `review` subcommand: `repo`, `--base` required, `--head` default `HEAD`, `--json`.
- Text: one section per symbol/spec/config change plus a summary.
- Exit 0 clean, 1 changes, 2 usage/git/config error.

## 7. Tests

- `tests/surface/test_extract.py`: per-language table.
- `tests/surface/test_config.py`: dependency add/remove, invalid syntax.
- `tests/surface/test_review.py`: real temp git repos for Python removal + call sites,
  TS signature change, OpenAPI typed diff, Go/Rust/C# surface, JSON stability.
- `tests/cli/test_review.py`: exits, text/JSON, bad rev.

## Task order

1. Model + extractors, tests.
2. Config + git, tests.
3. Review orchestration + locator call sites, tests.
4. CLI + docs, full suite.
