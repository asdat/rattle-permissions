# Patch guidelines

- Keep fixes narrow. Change only what the finding needs; do not refactor or rename.
- Do not change the `step` signature or the fixture command format unless the fix requires it.
- If you change `permissions/src/lib.rt`, keep every `ensures` clause provable and update
  `VERIFICATION.txt` only when the set of checked properties really changes.
- Add a regression test: a fixture plus `.expected` file under `tests/` (wired into `check.sh`)
  for host bugs, or a mutation in `tests/mutations.py` / an obligation in `proof/verify.py` for
  decision-function bugs.
- Run the full check (Rust 1.92.0, Python 3.12, z3-solver 4.15.4.0):

  ```sh
  mkdir -p build && ./check.sh > build/results.txt && diff -u VERIFICATION.txt build/results.txt
  ```

  or offline in Docker: `docker run --rm --network none oss-rattle-permissions`.
- Format Rust with `rustfmt`; Python follows the existing style of `proof/` and `tests/`.
