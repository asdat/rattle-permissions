# Rattle Permissions

[![Native Rattle](https://github.com/asdat/rattle-permissions/actions/workflows/native.yml/badge.svg)](https://github.com/asdat/rattle-permissions/actions/workflows/native.yml)
[![Symbolic checks](https://github.com/asdat/rattle-permissions/actions/workflows/check.yml/badge.svg)](https://github.com/asdat/rattle-permissions/actions/workflows/check.yml)

An editor gives an analyst read access to a report. Can the analyst write to it, switch tenants or keep reading after the editor loses access? This [Rattle function](permissions/src/lib.rt) checks every link from the trusted root to the caller on each request.

## Try revoking one branch

The [team fixture](tests/team.txt) uses resource 42. Each grant belongs to one holder. Expiry is exclusive and depth counts how many more delegations are possible.

```text
10   read + write    expires 1000    depth 2
├── 20   read        expires  900    depth 1    ← revoke grant 2
│   └── 30   read    expires  800    depth 0
└── 40   write       expires  900    depth 0
```

| Request | Time 700 | Time 701 after revocation |
| --- | --- | --- |
| 30 reads | Allow | Deny |
| 40 writes | Allow | Allow |

Agent 40 cannot read. Read and write are independent. At time 900 the write also fails. See the [complete trace](tests/team.expected).

Run the offline demo with Rust 1.92.0 and a POSIX shell.

```sh
./compile.sh
rustc --edition 2024 -C overflow-checks=yes replay.rs -o build/replay
build/replay < tests/team.txt
```

The [CLI](replay.rs) reads unsigned integers after each command. A grant record is a claim checked at request time. The fixture supplies both trusted and untrusted data.

```text
grant  id parent_id issuer holder scope read write expiry depth
revoke id
check  id now caller scope read write
```

Only the root has parent and issuer zero. Use fresh positive IDs and insert parents first. Revoke by grant ID. A separate valid grant to the same person remains independent.

## Decision protocol

Replay the full path with one timestamp and a consistent view of revocations. Start with the trusted root's six fields. Supply the live bit of the **current** grant on every call, including the final one.

```text
step(holder, scope, rd, wr, expiry, depth,
     live, now, actor, target, kind, subject, r, w, until, hops)
 -> (next_holder, next_scope, next_rd, next_wr, next_expiry, next_depth, status)
```

- **Delegate (kind 1).** The issuer must be the current holder. The recipient must be nonzero. Request a nonempty subset of the current rights for the same nonzero scope. Require now < until ≤ expiry and hops < depth. Only status 1 continues the chain. Pass the returned fields along and load the child's own live bit.
- **Use (kind 2).** The authenticated caller must hold the grant. Request exactly one permitted action on the same scope with subject, until and hops all zero. Only status 2 authorizes that request. Depth zero still permits use.
- **Deny (status 0).** Stop immediately. Both denial and terminal use clear all six output fields. Feeding that empty state to another step always denies.

## Formal verification

[Native Rattle](.github/workflows/native.yml) checks the total function and 13 postconditions with AnTT. These include issuer identity, scope, live status, expiry, rights attenuation and decreasing depth. Run `RATTLE_HOME=/path/to/bootstrapped/rattle ./native.sh` on Linux with Bazelisk available as bazel.

[Z3](proof/verify.py) checks 21 negated properties over all u64 inputs. A separate specification enumerates the three nonempty rights sets. Exact equivalence for delegation and terminal use requires all valid requests to succeed. The checker compares a restricted source interpreter with symbolic execution of checked Rust MIR after contract removal.

For the chain proof, choose any ancestor. At distance zero its fields bound themselves. Each accepted delegation keeps the scope, preserves both rights bounds and the expiry bound, and decreases remaining depth by at least one. After n links, remaining depth + n cannot exceed the ancestor's depth. Terminal use therefore respects every ancestor. A revoked grant returns denial, and the empty state cannot regain authority in subsequent steps.

[GitHub Actions](.github/workflows/check.yml) uploads the SMT-LIB queries and MIR, checks [the transcript](VERIFICATION.txt), runs two fixtures and rejects malformed graphs. Each of [16 deliberate defects](tests/mutations.py) must yield a counterexample. Reproduce with Python 3.12 and Rust 1.92.0.

```sh
python3 -m venv build/venv
. build/venv/bin/activate
python3 -m pip install z3-solver==4.15.4.0
./check.sh > build/results.txt
diff -u VERIFICATION.txt build/results.txt
```

## Trust boundary

The proofs cover the decision function and its composition under the protocol. The host authenticates the root, issuer, parent links and caller. It binds scope IDs to immutable tenant and resource pairs, supplies trustworthy time and current revocation data, and prevents stale decisions from authorizing later calls. Never accept a child as a new root. Revocation affects the next fresh check and cannot undo completed actions.

The demo, storage, clock, concurrency and tool execution are outside the proof. Symbolic checks rely on the two interpreters, compiler and solver. No network service is required for the replay.

[More Rattle projects](https://github.com/asdat/awesome-rattle) · [Apache License 2.0](LICENSE)
