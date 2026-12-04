# PRD: Mock-assertion forms (T2b)

## Problem

The Python locator attributes `assert_called_with` / `assert_called_once_with` keywords to the
mocked operation, but three common assertion shapes are invisible:

- `mock.call_args.kwargs["field"]`
- `mock.call_args[1]["field"]`
- `assert_has_calls([call(field=...)])`

Those are the shapes most tests use after a call, so a field rename can be missed where the test
suite would catch it.

## Scope

- Read both `call_args` subscript forms as a `DICT_KEY` site with the mocked operation's chain.
- Attribute `call(...)` keywords and dict keys inside `assert_has_calls` to the mocked operation.
- Never report the same site both certain and ambiguous: an inner `call` is consumed once.
- No new dependency, no execution.

## Non-goals

- `call_args.args`, `mock_calls`, `method_calls`, `assert_any_call` and `call_args_list`.
- Dynamic or computed keys; non-literal `call` arguments.
- JavaScript/TypeScript mock frameworks.

## Acceptance

1. Both `call_args` forms produce a rooted `DICT_KEY` with the operation chain.
2. An unrooted receiver's `call_args` stays unrooted.
3. `assert_has_calls` keywords are rooted to the mocked operation and appear once.
4. End-to-end `sdkfit check`/`locate` marks a renamed field at those sites as certain.
5. Existing suite stays green.
