# Tech plan: Stale-knowledge scanner (T18)

Aspect: `scan`. All offline, no new dependency.

## 1. Rule contract + loader (`src/sdkfit/stale/rule.py`)

- `Ecosystem` = `python | ts | vue | swift`; `RuleShape` = `call | type | import | new`.
- `StaleRule` frozen dataclass with `id`, `ecosystem`, `module`, `chain`, `shape`,
  `labels`, `title`, `replacement`, `since`, `severity`, `docs`.
  - `chain` defaults to the symbol (last dotted segment). `module` is the import root
    that roots a site (`fastapi`, `pydantic`, `vue`, `SwiftUI`).
- `load_rules(paths)` reads YAML files (one ruleset per file), validates:
  unknown ecosystem/shape, duplicate id, empty required field, non-string label.
- `bundled_rules()` loads `importlib.resources` YAML files; `--rules` appends.
- Errors: `RuleError(message)` with the file and rule id.

## 2. Swift scanner (`src/sdkfit/stale/swift_scan.py`)

Lexical, read-only:

- skip comments (`//`, `/* */`) and string literals while preserving offsets;
- collect `import Module` declarations per file;
- emit `Hit(path, line, column, shape, symbol, chain, rooted, line_text)`:
  - `type`: bare identifier equal to the rule symbol, not preceded by `.`;
  - `call`: identifier followed by `(` (member or free call), required `labels`
    checked against the call's top-level `label:` tokens;
  - `new`: identifier preceded by `new`.
- `rooted` is `module in imports`; chain is `(symbol,)`.
- A file is skipped when unreadable; no failure.

## 3. Orchestration (`src/sdkfit/stale/scan.py`)

- `StaleFinding(rule, sites, ambiguous)`; `StaleReport(findings, rules_checked)`.
- Python rules: one `scan(root, module)` per module, filter hits by `chain`/shape;
  `import` shape reads `ast` imports separately.
- TS/Vue rules: one `scan_ts(root, module)` per module, filter by chain/shape; `new`
  requires `new` immediately before the hit on the line.
- Swift rules: `scan_swift(root, module)`; filter.
- Only `rooted` hits are findings; unrooted hits go to `ambiguous` (`UNROOTED_RECEIVER`).
- Canonical ordering: rule id, path, line, column; no duplicates.

## 4. CLI (`cli/main.py`, `cli/report.py`)

- `stale` subcommand: `repo`, repeatable `--rules`, `--json`.
- Text: one block per finding (id, title, module, severity, sites, replacement);
  a summary line.
- JSON: `{"command":"stale","rules":[{"id",...,"sites":[...],"ambiguous":[...]}],
  "summary":{"rules":N,"findings":N,"sites":N}}`, sorted keys.
- Exit: 0 no findings, 1 findings, 2 config/rule/usage.

## 5. Tests (`tests/stale/`)

- `test_rule.py`: bundled rules load and validate; duplicate/unknown/missing errors.
- `test_swift_scan.py`: imports, type/call/new hits, labels, comments/strings ignored,
  no-import unrooted.
- `test_scan.py`: the three acceptance fixtures; no-import negatives; ordering.
- `tests/cli/test_stale.py`: text/JSON, exit codes, custom rules, bad rules.

## 6. Docs

`README.md` CLI list, `docs/technical/ARCHITECTURE.md` layout, capability/roadmap
state, `CHANGELOG.md`.

## Task order (TDD, one commit each)

1. Rule contract + loader + bundled YAML, with tests.
2. Swift scanner, with tests.
3. Orchestration + Python/TS reuse, with tests.
4. CLI + reports, with tests.
5. Docs and full-suite run.
