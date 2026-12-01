# Card: branch surface-diff reviewer (T19 / M4.2)

Source: `docs/ROADMAP.md` M4.2, `docs/technical/CAPABILITY_ROADMAP.md` T19.
No GitHub issue reachable at start (offline); this brief is the source.

## Brief

Summarizes what an agent-authored branch actually changed at the API-surface/schema/config
level (not a line diff), for any repo, not only a vendor-triggered change.

Reuses T1's diff rendering and T2/T6/T11/T12's locator + receiver-tracking engine
against two commits of the *same* repo instead of two vendor spec versions.

Guardrail: review surface only; no patch, no PR.

## Acceptance (from the milestone)

`git checkout` a branch, run one command against its base, and read what changed at the
surface level: exported symbols, OpenAPI schema, dependencies/config, and the in-repo call
sites still using a removed or changed shape.
