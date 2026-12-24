# Threat model: Rattle Permissions

## What the project is

A pure decision function `step` ([permissions/src/lib.rt](../permissions/src/lib.rt), compiled to
Rust by `compile.sh`) checks one link of a delegation chain (kind 1) or one terminal use (kind 2).
The host replays the whole chain from a trusted root on every request. [replay.rs](../replay.rs)
is the offline reference host: it reads `grant`, `revoke` and `check` commands, stores grants in
memory and replays the path from the root to the requested grant. Proof tooling lives in
[proof/](../proof) and [tests/](../tests).

## In scope

- `permissions/src/lib.rt`: issuer identity, nonzero holder and scope, same scope (tenant) along
  the chain, live bit, `now < expiry`, rights attenuation (read/write each 0 or 1, subset of the
  parent), `now < until <= parent expiry`, strictly decreasing depth, terminal use of exactly one
  permitted action, denial and terminal use clearing all fields.
- `replay.rs`: graph validation (single root with parent and issuer zero, fresh nonzero IDs,
  parents inserted first so no cycles), revocation by grant ID, path reconstruction, feeding each
  child's own live bit into the next step and the leaf's live bit into the terminal use.
- `compile.sh`: the contract-erasure sed must not change executable semantics.
- `proof/` and `tests/mutations.py` insofar as a defect makes the verifier accept a broken rule.

## Adversarial inputs

- Grant records in the fixture are claims, not facts: an attacker may submit grants with any
  issuer, holder, scope, rights, expiry and depth values, including 0 and 2^64-1.
- `check` requests with any grant ID, time, caller, scope and rights (including both or neither
  right, values above 1, a different tenant scope).
- Revocation ordering: revoking an ancestor, a sibling or the leaf, then checking descendants.
- Arguments to `step` itself: any u64 combination, including an empty (all-zero) state fed back in.

## Trusted (out of scope)

- The root grant (first record) and the host's authentication of the root, issuers, parent links
  and caller (README "Trust boundary").
- The clock (`now`) and the freshness of revocation data; storage and concurrency of a real host.
- Binding of scope IDs to tenant/resource pairs.
- The Rust compiler, Z3 and the Rattle/AnTT toolchain.
- Resource exhaustion from huge fixtures supplied by the operator.

## Severity rubric

- **Critical**: `ALLOW` for a caller who is not the holder of the leaf grant, for a different scope
  (tenant switch), after any grant on the path was revoked, or at/after any expiry on the path.
- **High**: privilege amplification: a child gains a right the parent lacks, outlives the parent,
  exceeds the parent's depth, or a non-holder issues a child; a second root or a cycle is accepted;
  the verifier reports UNSAT for a property the compiled code violates.
- **Medium**: a terminal use authorizes both rights or none; a denied or terminal state carries
  non-zero fields that a later step can reuse; replay output differs from `step` semantics.
- **Low**: crashes or panics on malformed fixtures without a wrong decision; mutation suite
  missing a meaningful defect class; misleading documentation of the protocol.

## Useful proof-of-concept types

- A fixture for `build/replay` (like `tests/team.txt`) whose `check` prints `ALLOW` where the
  rules require `DENY`, with the expected output added to a `.expected` file.
- A concrete 16-argument `step` call violating an `ensures` clause.
- A Z3 query or a mutation added to `tests/mutations.py` that the current proof fails to catch.
