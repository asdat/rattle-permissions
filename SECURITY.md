# Security Policy

Rattle Permissions is a reference design for scoped, attenuating delegation of access between
agents. Bugs that let a request be authorized when the delegation rules say it must not are
treated as security issues.

## Supported versions

Only the latest commit on `main` is supported. There are no maintained release branches.

## Reporting a vulnerability

Please report privately through GitHub's private vulnerability reporting:
https://github.com/asdat/rattle-permissions/security/advisories/new

Do not open a public issue for a suspected vulnerability. Include the affected file and line,
the inputs (a fixture for `build/replay` or the `step` arguments) and the observed versus
expected decision. A replay fixture or a Z3 query is the most useful reproducer.

## What to expect

- Acknowledgement within 7 days.
- An assessment (accepted, needs more information, or out of scope) within 14 days.
- For accepted reports, a fix with a regression test on `main` and a published advisory.
  Credit is given unless you ask otherwise.

See [.oss-scanner/threat_model.md](.oss-scanner/threat_model.md) for what is in and out of scope.
